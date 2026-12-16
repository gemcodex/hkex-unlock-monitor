from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from backend.database import (
    get_all_stocks,
    get_announcements,
    get_borrow_venues,
    get_connection,
    get_latest_ccass_snapshots,
    get_settings,
    insert_borrow_pool_snapshot,
    insert_trigger_log,
    update_settings,
    update_stock_fields,
    upsert_announcements,
    upsert_borrow_venue,
    upsert_ccass_snapshot,
)
from backend.scrapers import (
    fetch_ccass_sdw_snapshots,
    fetch_hkex_daily_short_turnover,
    fetch_hkex_designated_short_list,
    fetch_hkexnews_announcements,
    fetch_ibkr_hk_borrow_pool,
    fetch_listed_bear_derivatives_and_local_sbl,
    fetch_sfc_short_positions,
    fetch_yahoo_quotes,
)
from backend.seed_data import build_default_borrow_venues, seed_database
from backend.triggers import evaluate_stock_triggers, get_hkt_today

HKT = ZoneInfo("Asia/Hong_Kong")


def _compute_routing_advice(stock: dict[str, Any]) -> str:
    code = stock["stock_code"]
    ibkr_sh = int(stock.get("ibkr_available_shares") or 0)
    ibkr_fee = stock.get("ibkr_fee_rate_pct")
    short_hkd = float(stock.get("hkex_daily_short_hkd") or 0.0)
    short_ratio = float(stock.get("hkex_daily_short_ratio_pct") or 0.0)
    short_10k = short_hkd / 10_000.0
    derivs = json.loads(stock.get("listed_puts_json") or "[]")
    puts = [d for d in derivs if d.get("kind") == "認沽輪"]
    put_sample = "／".join(p["code"] for p in puts[:3])

    if code == "06082.HK":
        fc = int(stock.get("full_circulation_approved") or 0) == 1
        fc_note = "全流通已獲批，可按計劃部署。" if fc else "惟 8.68 億股全流通批文未落地，切忌在批文前重倉追空。"
        fee_txt = f"（年息 {ibkr_fee:.2f}%）" if ibkr_fee is not None else ""
        return (
            f"公開池貨源充裕：IBKR 實時可借 {ibkr_sh:,} 股{fee_txt}，"
            f"港交所單日賣空 {short_10k:,.0f} 萬港元（佔比 {short_ratio:.2f}%）。{fc_note}"
        )

    if code == "02513.HK":
        fee_txt = f"，年息 {ibkr_fee:.2f}%" if ibkr_fee is not None else ""
        put_txt = f"場內認沽輪（{put_sample} 等 {len(puts)} 隻）" if puts else "場內衍生替代"
        return (
            f"雙軌並行：IBKR 實時有 {ibkr_sh:,} 股{fee_txt}，"
            f"PB 機構池單日賣空達 {short_10k / 10000:.2f} 億港元（佔 {short_ratio:.2f}%）；"
            f"若嫌借券息貴或避開 01-06 至 01-08 迫倉，可用{put_txt}免借貨。"
        )

    if code == "00100.HK":
        put_txt = f"場內認沽輪（{put_sample} 等 {len(puts)} 隻）" if puts else "場內認沽輪"
        ibkr_txt = f"IBKR 可借 {ibkr_sh:,} 股" if ibkr_sh > 0 else "IBKR 零售自助池 0 股"
        return (
            f"{ibkr_txt}，但港交所單日機構賣空達 {short_10k / 10000:.2f} 億港元（佔 {short_ratio:.2f}%），"
            f"貨源集中於高盛／摩通／瑞銀 PB 大宗池；免借貨操作可選{put_txt}。"
        )

    if code == "03317.HK":
        csdc = stock.get("csdc_pct") or 67.37
        ibkr_txt = (
            f"IBKR 自助池僅 {ibkr_sh:,} 股（年息 {ibkr_fee:.2f}%）"
            if ibkr_sh > 0 and ibkr_fee is not None
            else "IBKR 自助池暫缺貨"
        )
        return (
            f"{ibkr_txt}；中登 A00005 鎖定 {csdc:.2f}% 不外借，單日賣空 {short_10k:,.1f} 萬港元，"
            "建議經大型 PB 櫃檯詢價或待滙豐 C00019 等商行轉倉放券。"
        )

    if code == "06651.HK":
        br = float(stock.get("borrow_rate_pct") or 100.0)
        return (
            f"IBKR 公開池 {ibkr_sh:,} 股，單日賣空僅 {short_10k:,.1f} 萬港元（佔 {short_ratio:.2f}%），"
            f"目前市場借券參考年息約 {br:.1f}%；建議暫緩建倉，等待解禁後新貨入倉降息。"
        )

    csdc = stock.get("csdc_pct") or 78.23
    return (
        f"IBKR 與本地零售券商均缺貨（{ibkr_sh:,} 股），{csdc:.2f}% 籌碼鎖於港股通中登 A00005（不可離岸借券），"
        f"單日賣空僅 {short_10k:,.1f} 萬港元（{short_ratio:.2f}%），維持觀望。"
    )


def run_daily_refresh(
    db_path: Path | str | None = None,
    offline: bool = False,
) -> dict[str, Any]:
    seed_database(db_path=db_path, force=False)
    conn = get_connection(db_path)
    try:
        settings = get_settings(conn)
        stocks = get_all_stocks(conn)

        source_statuses: dict[str, str] = {}
        if not offline:
            yahoo_res = fetch_yahoo_quotes(stocks)
            source_statuses["yahoo_source_status"] = yahoo_res["status"]
            for code, fields in yahoo_res["updates"].items():
                update_stock_fields(conn, code, fields)

            sfc_res = fetch_sfc_short_positions(stocks)
            source_statuses["sfc_source_status"] = sfc_res["status"]
            for code, fields in sfc_res["updates"].items():
                update_stock_fields(conn, code, fields)

            hkex_res = fetch_hkexnews_announcements(stocks)
            source_statuses["hkexnews_source_status"] = hkex_res["status"]
            if hkex_res["announcements"]:
                upsert_announcements(conn, hkex_res["announcements"])
            for code, flag_fields in hkex_res["flag_updates"].items():
                update_stock_fields(conn, code, flag_fields)

            ccass_res = fetch_ccass_sdw_snapshots(stocks)
            source_statuses["ccass_source_status"] = ccass_res["status"]
            for snap in ccass_res["snapshots"]:
                upsert_ccass_snapshot(conn, snap)
                code = snap["stock_code"]
                prior_snaps = get_latest_ccass_snapshots(conn, code, limit=2)
                stock_obj = next((s for s in stocks if s["stock_code"] == code), None)
                ccass_fields: dict[str, Any] = {}
                if snap.get("ccass_total_pct") is not None:
                    ccass_fields["ccass_total_pct"] = snap["ccass_total_pct"]
                if snap.get("ccass_total_shares"):
                    ccass_fields["ccass_total_shares_100m"] = round(
                        snap["ccass_total_shares"] / 1e8, 4
                    )
                if snap.get("csdc_pct") is not None:
                    ccass_fields["csdc_pct"] = snap["csdc_pct"]
                if len(prior_snaps) >= 2:
                    prev = prior_snaps[1]
                    if snap.get("top_foreign_pct") is not None and prev.get("top_foreign_pct") is not None:
                        delta = snap["top_foreign_pct"] - prev["top_foreign_pct"]
                        ccass_fields["ccass_daily_broker_inflow_pct"] = round(max(0.0, delta), 2)
                    if snap.get("ccass_total_shares") and prev.get("ccass_total_shares"):
                        surge = ((snap["ccass_total_shares"] - prev["ccass_total_shares"]) / prev["ccass_total_shares"]) * 100.0
                        ccass_fields["ccass_total_surge_pct"] = round(max(0.0, surge), 2)
                if stock_obj and ccass_fields:
                    update_stock_fields(conn, code, ccass_fields)

            # Live Borrow Pool & Short-Selling Eligibility Monitors
            ibkr_res = fetch_ibkr_hk_borrow_pool(stocks)
            for code, fields in ibkr_res["updates"].items():
                update_stock_fields(conn, code, fields)

            ds_res = fetch_hkex_designated_short_list(stocks)
            for code, fields in ds_res["updates"].items():
                update_stock_fields(conn, code, fields)

            dayquot_res = fetch_hkex_daily_short_turnover(stocks)
            for code, fields in dayquot_res["updates"].items():
                update_stock_fields(conn, code, fields)

            deriv_res = fetch_listed_bear_derivatives_and_local_sbl(stocks)
            for code, fields in deriv_res["updates"].items():
                update_stock_fields(conn, code, fields)

            source_statuses["borrow_pool_source_status"] = (
                f"{ibkr_res['status']} ｜ {dayquot_res['status']} ｜ {deriv_res['status']}"
            )
        else:
            source_statuses["yahoo_source_status"] = settings.get("yahoo_source_status", "離線模式")
            source_statuses["sfc_source_status"] = settings.get("sfc_source_status", "離線模式")
            source_statuses["hkexnews_source_status"] = settings.get("hkexnews_source_status", "離線模式")
            source_statuses["ccass_source_status"] = settings.get("ccass_source_status", "離線模式")
            source_statuses["borrow_pool_source_status"] = settings.get(
                "borrow_pool_source_status", "離線模式"
            )

        now_str = datetime.now(HKT).strftime("%Y-%m-%d %H:%M HKT")
        settings_updates = {**source_statuses, "last_refresh_at": now_str}
        update_settings(conn, settings_updates)

        refreshed_settings = get_settings(conn)
        as_of_date = get_hkt_today(refreshed_settings.get("simulated_date"))
        refreshed_stocks = get_all_stocks(conn)

        evaluations: list[dict[str, Any]] = []
        for stock in refreshed_stocks:
            code = stock["stock_code"]
            if not offline:
                advice = _compute_routing_advice(stock)
                update_stock_fields(conn, code, {"borrow_routing_advice": advice})
                stock["borrow_routing_advice"] = advice

                existing_venues = {v["venue_key"]: v for v in get_borrow_venues(conn, code)}
                for v in build_default_borrow_venues(stock):
                    if v["is_auto"] == 1:
                        # Preserve manual locate rate on PRIME_BROKER if previously entered
                        if v["venue_key"] == "PRIME_BROKER" and "PRIME_BROKER" in existing_venues:
                            prev_rate = existing_venues["PRIME_BROKER"].get("indicative_rate_pct")
                            if prev_rate is not None:
                                v["indicative_rate_pct"] = prev_rate
                        upsert_borrow_venue(conn, v)

                insert_borrow_pool_snapshot(
                    conn,
                    {
                        "captured_at": now_str,
                        "stock_code": code,
                        "ibkr_available_shares": stock.get("ibkr_available_shares") or 0,
                        "ibkr_fee_rate_pct": stock.get("ibkr_fee_rate_pct"),
                        "hkex_daily_short_hkd": stock.get("hkex_daily_short_hkd"),
                        "hkex_daily_short_ratio_pct": stock.get("hkex_daily_short_ratio_pct"),
                    },
                )

            anns = get_announcements(conn, code, limit=20)
            ev = evaluate_stock_triggers(stock, anns, as_of_date)
            insert_trigger_log(
                conn,
                checked_at=now_str,
                stock_code=code,
                trigger_status=ev["primary_badge"],
                severity=ev["severity"],
                detail=ev["alerts"][0]["message"] if ev["alerts"] else ev["primary_badge"],
            )
            evaluations.append(
                {
                    "stock_code": code,
                    "name_zh": stock["name_zh"],
                    "latest_price_hkd": stock["latest_price_hkd"],
                    "ibkr_available_shares": stock.get("ibkr_available_shares") or 0,
                    "ibkr_fee_rate_pct": stock.get("ibkr_fee_rate_pct"),
                    "hkex_daily_short_hkd": stock.get("hkex_daily_short_hkd") or 0.0,
                    "primary_badge": ev["primary_badge"],
                    "severity": ev["severity"],
                }
            )

        return {
            "checked_at": now_str,
            "as_of_date": as_of_date.isoformat(),
            "sources": source_statuses,
            "evaluations": evaluations,
        }
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="港股六大解禁半新股每日自動監察腳本")
    parser.add_argument("--offline", action="store_true", help="只重算本地觸發規則而不發出網絡請求")
    args = parser.parse_args()

    result = run_daily_refresh(offline=args.offline)
    print(f"=== 港股六大解禁監察刷新報告（{result['checked_at']}｜參考日：{result['as_of_date']}）===")
    for k, v in result["sources"].items():
        print(f"數據源 [{k}]: {v}")
    for item in result["evaluations"]:
        ibkr_sh = item["ibkr_available_shares"]
        ibkr_fee = item["ibkr_fee_rate_pct"]
        fee_txt = f"{ibkr_fee:.2f}%" if ibkr_fee is not None else "-"
        short_10k = (item["hkex_daily_short_hkd"] or 0.0) / 10_000.0
        print(
            f"{item['stock_code']} {item['name_zh']} | 現價 {item['latest_price_hkd']:.2f} 港元 | "
            f"IBKR池 {ibkr_sh:,} 股({fee_txt}) | 港交所單日沽空 {short_10k:,.1f} 萬港元 | "
            f"[{item['severity']}] {item['primary_badge']}"
        )


if __name__ == "__main__":
    main()
