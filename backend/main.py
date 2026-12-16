from __future__ import annotations

import json
import os
from contextlib import asynccontextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from daily_monitor import run_daily_refresh

from .calculators import (
    calc_carry_cost,
    calc_pre_ipo_metrics,
    calc_sfc_reporting_threshold,
    summarize_paper_gain_range,
)
from .database import (
    get_all_stocks,
    get_announcements,
    get_borrow_venues,
    get_connection,
    get_pre_ipo_rounds,
    get_recent_trigger_logs,
    get_settings,
    get_stock,
    replace_pre_ipo_rounds,
    update_borrow_venue_fields,
    update_settings,
    update_stock_fields,
)
from .excel_exporter import build_excel_report
from .seed_data import seed_database
from .triggers import evaluate_stock_triggers, get_hkt_today

HKT = ZoneInfo("Asia/Hong_Kong")

FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"


class SettingsPatch(BaseModel):
    fx_usd_hkd: float | None = Field(default=None, gt=0)
    fx_rmb_hkd: float | None = Field(default=None, gt=0)
    simulated_date: str | None = None


class StockInputsPatch(BaseModel):
    borrow_rate_pct: float | None = Field(default=None, ge=0, le=500)
    default_position_hkd: float | None = Field(default=None, ge=0)
    default_holding_days: int | None = Field(default=None, ge=1, le=3650)
    full_circulation_approved: int | None = Field(default=None, ge=0, le=1)
    ccass_daily_broker_inflow_pct: float | None = Field(default=None, ge=0, le=100)
    ccass_free_float_expansion_pct: float | None = Field(default=None, ge=0, le=500)
    ccass_total_surge_pct: float | None = Field(default=None, ge=0, le=500)
    csdc_pct: float | None = Field(default=None, ge=0, le=100)
    adt_5d_100m_hkd: float | None = Field(default=None, ge=0)
    buyback_exec_detected: int | None = Field(default=None, ge=0, le=1)
    placing_or_cb_detected: int | None = Field(default=None, ge=0, le=1)
    wvr_or_placing_detected: int | None = Field(default=None, ge=0, le=1)


class RoundItem(BaseModel):
    round_order: int = 1
    round_name: str
    currency: str = "RMB"
    cost_orig: float | None = None
    is_estimated: int = 0


class RoundsPut(BaseModel):
    rounds: list[RoundItem]


class BorrowVenuePatch(BaseModel):
    availability_status: str | None = None
    available_shares: int | None = Field(default=None, ge=0)
    indicative_rate_pct: float | None = Field(default=None, ge=0, le=500)
    notes: str | None = None
    sync_to_calculator: bool = False


def build_dashboard_payload(db_path: Path | str | None = None) -> dict[str, Any]:
    seed_database(db_path=db_path, force=False)
    conn = get_connection(db_path)
    try:
        settings = get_settings(conn)
        usd_hkd = float(settings.get("fx_usd_hkd", "7.78"))
        rmb_hkd = float(settings.get("fx_rmb_hkd", "1.09"))
        as_of_date = get_hkt_today(settings.get("simulated_date"))
        stocks_raw = get_all_stocks(conn)

        enriched_stocks: list[dict[str, Any]] = []
        global_banners: list[dict[str, Any]] = []

        ibkr_stocked_count = 0
        ibkr_total_val_10k_hkd = 0.0
        hkex_daily_total_short_hkd = 0.0
        hkex_eligible_count = 0
        put_warrant_stock_count = 0
        ibkr_ts_sample = ""
        hkex_ds_date = ""
        hkex_short_date = ""

        for st in stocks_raw:
            code = st["stock_code"]
            unlock_dt = date.fromisoformat(st["unlock_date"])
            days_remaining = (unlock_dt - as_of_date).days

            latest_price = float(st["latest_price_hkd"])
            baseline_price = float(st["baseline_price_hkd"])
            ipo_price = float(st["ipo_price_hkd"])
            price_ratio = (latest_price / baseline_price) if baseline_price > 0 else 1.0

            pct_vs_ipo = round((latest_price / ipo_price - 1.0) * 100.0, 2) if ipo_price > 0 else 0.0
            implied_unlock_mcap = round(float(st["unlock_shares_100m"]) * latest_price, 2)
            live_mcap = round(float(st["total_shares_100m"]) * latest_price, 2)
            live_val_multiple = round(float(st["baseline_val_multiple"]) * price_ratio, 1)

            raw_rounds = get_pre_ipo_rounds(conn, code)
            rounds_enriched: list[dict[str, Any]] = []
            for rnd in raw_rounds:
                m = calc_pre_ipo_metrics(
                    cost_orig=rnd["cost_orig"],
                    currency=rnd["currency"],
                    ipo_price_hkd=ipo_price,
                    latest_price_hkd=latest_price,
                    usd_hkd=usd_hkd,
                    rmb_hkd=rmb_hkd,
                )
                rounds_enriched.append({**rnd, **m})

            paper_gain_range = summarize_paper_gain_range(rounds_enriched)
            carry_preview = calc_carry_cost(
                position_hkd=float(st["default_position_hkd"]),
                borrow_rate_pct=float(st["borrow_rate_pct"] or 0.0),
                holding_days=int(st["default_holding_days"]),
                latest_price_hkd=latest_price,
            )
            sfc_threshold = calc_sfc_reporting_threshold(
                total_shares_100m=float(st["total_shares_100m"]),
                latest_price_hkd=latest_price,
                position_hkd=float(st["default_position_hkd"]),
            )
            announcements = get_announcements(conn, code, limit=20)
            trigger = evaluate_stock_triggers(st, announcements, as_of_date)

            if trigger["calendar_guardrail_active"]:
                global_banners.append(
                    {
                        "stock_code": code,
                        "name_zh": st["name_zh"],
                        "severity": "danger",
                        "message": "【日曆護欄警報｜02513.HK 智譜】嚴禁解禁當日追空（2026-07-09 半年解禁曾單日急升逾 20%）",
                    }
                )

            ibkr_sh = int(st.get("ibkr_available_shares") or 0)
            ibkr_val_10k = round((ibkr_sh * latest_price) / 10_000.0, 2)
            daily_short_hkd = float(st.get("hkex_daily_short_hkd") or 0.0)
            daily_short_sh = int(st.get("hkex_daily_short_shares") or 0)

            if ibkr_sh > 0:
                ibkr_stocked_count += 1
            ibkr_total_val_10k_hkd += ibkr_val_10k
            hkex_daily_total_short_hkd += daily_short_hkd
            if int(st.get("hkex_short_eligible") or 0) == 1:
                hkex_eligible_count += 1
            if not ibkr_ts_sample and st.get("ibkr_updated_at"):
                ibkr_ts_sample = str(st["ibkr_updated_at"])
            if not hkex_ds_date and st.get("hkex_ds_effective_date"):
                hkex_ds_date = str(st["hkex_ds_effective_date"])
            if not hkex_short_date and st.get("hkex_daily_short_date"):
                hkex_short_date = str(st["hkex_daily_short_date"])

            try:
                listed_puts = json.loads(st.get("listed_puts_json") or "[]")
            except json.JSONDecodeError:
                listed_puts = []
            put_warrant_count = sum(1 for d in listed_puts if d.get("kind") == "認沽輪")
            bear_cbbc_count = sum(1 for d in listed_puts if d.get("kind") == "熊證")
            if put_warrant_count > 0:
                put_warrant_stock_count += 1

            borrow_venues = get_borrow_venues(conn, code)

            if ibkr_val_10k >= 300.0:
                borrow_pool_tier = "公開池充裕"
            elif daily_short_hkd >= 50_000_000.0:
                borrow_pool_tier = "機構PB池活躍"
            elif ibkr_sh > 0 or daily_short_hkd >= 3_000_000.0:
                borrow_pool_tier = "貨源緊絀（碎股／少量）"
            else:
                borrow_pool_tier = "全市場缺貨"

            enriched_stocks.append(
                {
                    **st,
                    "days_remaining": days_remaining,
                    "pct_vs_ipo": pct_vs_ipo,
                    "implied_unlock_mcap_100m_hkd": implied_unlock_mcap,
                    "live_market_cap_100m_hkd": live_mcap,
                    "live_val_multiple": live_val_multiple,
                    "rounds": rounds_enriched,
                    "paper_gain_range": paper_gain_range,
                    "carry_preview": carry_preview,
                    "sfc_threshold": sfc_threshold,
                    "announcements": announcements,
                    "trigger": trigger,
                    "ibkr_available_val_10k_hkd": ibkr_val_10k,
                    "hkex_daily_short_100m_hkd": round(daily_short_hkd / 1e8, 4),
                    "hkex_daily_short_10k_hkd": round(daily_short_hkd / 10_000.0, 2),
                    "hkex_daily_short_shares_10k": round(daily_short_sh / 10_000.0, 2),
                    "listed_puts": listed_puts,
                    "put_warrant_count": put_warrant_count,
                    "bear_cbbc_count": bear_cbbc_count,
                    "borrow_venues": borrow_venues,
                    "borrow_pool_tier": borrow_pool_tier,
                }
            )

        trigger_logs = get_recent_trigger_logs(conn, limit=18)

        return {
            "as_of_date": as_of_date.isoformat(),
            "settings": {
                "fx_usd_hkd": usd_hkd,
                "fx_rmb_hkd": rmb_hkd,
                "simulated_date": settings.get("simulated_date", ""),
                "last_refresh_at": settings.get("last_refresh_at", ""),
                "yahoo_source_status": settings.get("yahoo_source_status", ""),
                "sfc_source_status": settings.get("sfc_source_status", ""),
                "hkexnews_source_status": settings.get("hkexnews_source_status", ""),
                "ccass_source_status": settings.get("ccass_source_status", ""),
                "borrow_pool_source_status": settings.get("borrow_pool_source_status", ""),
            },
            "borrow_summary": {
                "ibkr_stocked_count": ibkr_stocked_count,
                "ibkr_total_val_10k_hkd": round(ibkr_total_val_10k_hkd, 2),
                "ibkr_updated_at": ibkr_ts_sample,
                "hkex_ds_effective_date": hkex_ds_date,
                "hkex_eligible_count": hkex_eligible_count,
                "hkex_daily_short_date": hkex_short_date,
                "hkex_daily_total_short_100m_hkd": round(hkex_daily_total_short_hkd / 1e8, 2),
                "put_warrant_stock_count": put_warrant_stock_count,
            },
            "global_banners": global_banners,
            "stocks": enriched_stocks,
            "trigger_logs": trigger_logs,
        }
    finally:
        conn.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    seed_database(force=False)
    yield


app = FastAPI(
    title="港股六大解禁半新股深度監控系統",
    version="1.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/dashboard")
def get_dashboard() -> dict[str, Any]:
    return build_dashboard_payload()


@app.post("/api/refresh")
def trigger_refresh(offline: bool = False) -> dict[str, Any]:
    refresh_summary = run_daily_refresh(offline=offline)
    payload = build_dashboard_payload()
    payload["refresh_summary"] = refresh_summary
    return payload


@app.patch("/api/settings")
def patch_settings(body: SettingsPatch) -> dict[str, Any]:
    conn = get_connection()
    try:
        updates: dict[str, str] = {}
        if body.fx_usd_hkd is not None:
            updates["fx_usd_hkd"] = f"{body.fx_usd_hkd:.4f}"
        if body.fx_rmb_hkd is not None:
            updates["fx_rmb_hkd"] = f"{body.fx_rmb_hkd:.4f}"
        if body.simulated_date is not None:
            if body.simulated_date.strip():
                try:
                    date.fromisoformat(body.simulated_date.strip())
                except ValueError as exc:
                    raise HTTPException(status_code=400, detail="日期格式須為 YYYY-MM-DD") from exc
            updates["simulated_date"] = body.simulated_date.strip()
        if updates:
            update_settings(conn, updates)
    finally:
        conn.close()
    return build_dashboard_payload()


@app.patch("/api/stocks/{stock_code}/inputs")
def patch_stock_inputs(stock_code: str, body: StockInputsPatch) -> dict[str, Any]:
    conn = get_connection()
    try:
        existing = get_stock(conn, stock_code)
        if not existing:
            raise HTTPException(status_code=404, detail=f"找不到股份 {stock_code}")
        updates = body.model_dump(exclude_none=True)
        update_stock_fields(conn, stock_code, updates)
    finally:
        conn.close()
    return build_dashboard_payload()


@app.put("/api/stocks/{stock_code}/rounds")
def put_stock_rounds(stock_code: str, body: RoundsPut) -> dict[str, Any]:
    conn = get_connection()
    try:
        existing = get_stock(conn, stock_code)
        if not existing:
            raise HTTPException(status_code=404, detail=f"找不到股份 {stock_code}")
        replace_pre_ipo_rounds(
            conn,
            stock_code,
            [r.model_dump() for r in body.rounds],
        )
    finally:
        conn.close()
    return build_dashboard_payload()


@app.patch("/api/stocks/{stock_code}/venues/{venue_key}")
def patch_borrow_venue(
    stock_code: str, venue_key: str, body: BorrowVenuePatch
) -> dict[str, Any]:
    conn = get_connection()
    try:
        existing = get_stock(conn, stock_code)
        if not existing:
            raise HTTPException(status_code=404, detail=f"找不到股份 {stock_code}")
        venues = get_borrow_venues(conn, stock_code)
        if not any(v["venue_key"] == venue_key for v in venues):
            raise HTTPException(status_code=404, detail=f"找不到借貨渠道 {venue_key}")
        updates = body.model_dump(exclude_none=True, exclude={"sync_to_calculator"})
        updates["updated_at"] = datetime.now(HKT).strftime("%Y-%m-%d %H:%M HKT（手動詢價）")
        update_borrow_venue_fields(conn, stock_code, venue_key, updates)
        if body.sync_to_calculator and body.indicative_rate_pct is not None:
            update_stock_fields(
                conn, stock_code, {"borrow_rate_pct": float(body.indicative_rate_pct)}
            )
    finally:
        conn.close()
    return build_dashboard_payload()


@app.get("/api/export/excel")
def export_excel() -> Response:
    payload = build_dashboard_payload()
    xlsx_bytes = build_excel_report(payload)
    filename = f"hkex_6stock_unlock_monitor_{payload['as_of_date']}.xlsx"
    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str) -> FileResponse:
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST / "index.html"))
