from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any
from zoneinfo import ZoneInfo

HKT = ZoneInfo("Asia/Hong_Kong")


def get_hkt_today(simulated_date: str | None = None) -> date:
    if simulated_date and simulated_date.strip():
        return date.fromisoformat(simulated_date.strip())
    return datetime.now(HKT).date()


def detect_buyback_execution(announcements: list[dict[str, Any]]) -> list[dict[str, Any]]:
    matched: list[dict[str, Any]] = []
    for ann in announcements:
        title = ann.get("title", "")
        if any(skip in title for skip in ("意向", "一般授權")):
            continue
        if ("翌日披露報表" in title and ("購回" in title or "回購" in title)) or re.search(
            r"(執行|完成).*(購回|回購)|股份購回報告|購回股份", title
        ):
            matched.append(ann)
    return matched


def detect_full_circulation_approval(announcements: list[dict[str, Any]]) -> list[dict[str, Any]]:
    matched: list[dict[str, Any]] = []
    for ann in announcements:
        title = ann.get("title", "")
        if ("全流通" in title or "未上市股份轉為H股" in title) and any(
            kw in title
            for kw in ("上市批准", "授出上市批准", "獲批", "完成轉換", "開始買賣", "批准")
        ):
            matched.append(ann)
    return matched


def detect_placing_or_cb(announcements: list[dict[str, Any]]) -> list[dict[str, Any]]:
    matched: list[dict[str, Any]] = []
    for ann in announcements:
        title = ann.get("title", "")
        if re.search(
            r"配售|先舊後新|可換股債券|可轉換債券|根據一般性授權發行新H股|發行新H股",
            title,
        ):
            matched.append(ann)
    return matched


def detect_wvr_conversion_or_placing(announcements: list[dict[str, Any]]) -> list[dict[str, Any]]:
    matched: list[dict[str, Any]] = []
    for ann in announcements:
        title = ann.get("title", "")
        if re.search(
            r"不同投票權.*轉換|B類.*轉換.*A類|轉換.*A類|配售|先舊後新",
            title,
        ):
            matched.append(ann)
    return matched


def evaluate_stock_triggers(
    stock: dict[str, Any],
    announcements: list[dict[str, Any]],
    as_of_date: date,
) -> dict[str, Any]:
    code = stock["stock_code"]
    alerts: list[dict[str, str]] = []
    calendar_guardrail_active = False

    if code == "03317.HK":
        csdc_pct = stock.get("csdc_pct")
        baseline_csdc = stock.get("baseline_csdc_pct") or 67.37
        inflow_pct = float(stock.get("ccass_daily_broker_inflow_pct") or 0.0)
        csdc_outflow = csdc_pct is not None and csdc_pct < baseline_csdc

        if csdc_outflow and inflow_pct >= 1.0:
            primary_badge = "做空觸發：中登流出＋大行單日流入逾 1%"
            severity = "critical"
            alerts.append(
                {
                    "rule_type": "short_trigger",
                    "severity": "critical",
                    "title": "做空觸發條件達成",
                    "message": (
                        f"中登 A00005 降至 {csdc_pct:.2f}%（低於基線 {baseline_csdc:.2f}%），"
                        f"且主要券商單日淨流入達 H 股 {inflow_pct:.2f}%（門檻 >= 1.00%）。"
                    ),
                }
            )
        else:
            primary_badge = "監控中登(67.37%)流出及大行異動"
            severity = "watch"
            alerts.append(
                {
                    "rule_type": "short_watch",
                    "severity": "watch",
                    "title": "追蹤中登轉倉及滙豐 C00019 動向",
                    "message": (
                        f"中登 A00005 現為 {csdc_pct if csdc_pct is not None else 67.37:.2f}%（基線 67.37%）；"
                        "滙豐 C00019 於 2026-12-08 曾錄得 +1,999 萬股流入。待單日券商再流入 >= 1.0% 觸發。"
                    ),
                }
            )

        buyback_hits = detect_buyback_execution(announcements)
        if int(stock.get("buyback_exec_detected") or 0) == 1 or len(buyback_hits) > 0:
            severity = "danger"
            hit_titles = "；".join(h["title"] for h in buyback_hits[:2]) or "手動標記回購執行"
            primary_badge = "止損風險警報：5 億港元回購執行中"
            alerts.insert(
                0,
                {
                    "rule_type": "stop_loss",
                    "severity": "danger",
                    "title": "止損／風險警報：偵測到股份回購執行公告",
                    "message": f"偵測到 5 億港元回購計劃執行相關披露（{hit_titles}），注意托價與軋空風險。",
                },
            )

    elif code == "06651.HK":
        borrow_rate = float(stock.get("borrow_rate_pct") or 100.0)
        float_exp = float(stock.get("ccass_free_float_expansion_pct") or 0.0)
        post_unlock_expanded = as_of_date >= date(2026, 12, 30) and float_exp >= 5.0

        if borrow_rate <= 20.0 or post_unlock_expanded:
            primary_badge = "可分批介入"
            severity = "ready"
            reason = (
                f"借券年息已降至 {borrow_rate:.1f}%（<= 20%）"
                if borrow_rate <= 20.0
                else f"解禁後 CCASS 自由流通盤擴張 {float_exp:.1f}%"
            )
            alerts.append(
                {
                    "rule_type": "gate_open",
                    "severity": "ready",
                    "title": "高息閘門已解除：可分批介入",
                    "message": f"{reason}，符合分批部署條件。",
                }
            )
        else:
            primary_badge = "暫緩建倉（高息軋空風險）"
            severity = "danger"
            alerts.append(
                {
                    "rule_type": "borrow_gate",
                    "severity": "danger",
                    "title": "高息軋空風險閘門鎖定",
                    "message": (
                        f"目前借券年息為 {borrow_rate:.1f}%（高於 20.0% 安全上限）。"
                        "年息降至 20% 或以下，或 12 月 30 日解禁後流通盤大增前，暫緩建倉。"
                    ),
                }
            )

    elif code == "06600.HK":
        adt_100m = float(stock.get("adt_5d_100m_hkd") or 0.0)
        csdc_pct = stock.get("csdc_pct")
        baseline_csdc = stock.get("baseline_csdc_pct") or 78.23
        csdc_transfer_pct = (
            baseline_csdc - float(csdc_pct) if csdc_pct is not None else 0.0
        )

        if adt_100m >= 0.50 and csdc_transfer_pct >= 2.0:
            primary_badge = "流動性達標（可伺機部署）"
            severity = "ready"
            alerts.append(
                {
                    "rule_type": "liquidity_open",
                    "severity": "ready",
                    "title": "雙重流動性門檻同時達成",
                    "message": (
                        f"5 日均成交額達 {adt_100m * 10000:.0f} 萬港元（>= 5,000 萬港元），"
                        f"且中登 A00005 轉出 {csdc_transfer_pct:.2f}% 至商業券商（>= 2.0%）。"
                    ),
                }
            )
        else:
            primary_badge = "流動性不足（放棄重倉）"
            severity = "locked"
            alerts.append(
                {
                    "rule_type": "liquidity_gate",
                    "severity": "locked",
                    "title": "流動性閘門鎖定：放棄重倉",
                    "message": (
                        f"現時 5 日均成交額 {adt_100m * 10000:.0f} 萬港元（需 >= 5,000 萬港元），"
                        f"中登 A00005 轉出商業券商幅度 {csdc_transfer_pct:.2f}%（需 >= 2.0%），兩者未同時達標。"
                    ),
                }
            )

    elif code == "06082.HK":
        fc_hits = detect_full_circulation_approval(announcements)
        approved = int(stock.get("full_circulation_approved") or 0) == 1 or len(fc_hits) > 0

        if approved:
            primary_badge = "全流通就緒"
            severity = "ready"
            alerts.append(
                {
                    "rule_type": "hard_switch_open",
                    "severity": "ready",
                    "title": "硬開關已切換：全流通批文落地",
                    "message": "偵測到 8.68 億股 H 股全流通上市批准／轉換完成，可沽售籌碼正式就緒。",
                }
            )
        else:
            primary_badge = "批文未落地：慎防 15 億港元擁擠淡倉逼空"
            severity = "danger"
            short_val = float(stock.get("sfc_short_val_100m_hkd") or 15.18)
            alerts.append(
                {
                    "rule_type": "hard_switch_locked",
                    "severity": "danger",
                    "title": "全流通硬開關未開啟：紅色逼空警告",
                    "message": (
                        f"8.68 億股 H 股全流通上市批文尚未落地（截至 2026-11-30 仍未完成轉換），"
                        f"SFC 淡倉金額高達 {short_val:.2f} 億港元，慎防擁擠淡倉逼空。"
                    ),
                }
            )

    elif code == "02513.HK":
        inflow_pct = float(stock.get("ccass_daily_broker_inflow_pct") or 0.0)
        placing_hits = detect_placing_or_cb(announcements)
        short_triggered = (
            inflow_pct >= 1.0
            or int(stock.get("placing_or_cb_detected") or 0) == 1
            or len(placing_hits) > 0
        )

        if short_triggered:
            primary_badge = "做空觸發：外資大行轉倉／配售可轉債訊號"
            severity = "critical"
            alerts.append(
                {
                    "rule_type": "short_trigger",
                    "severity": "critical",
                    "title": "智譜機構派發觸發訊號",
                    "message": (
                        f"偵測到滙豐／花旗／摩通／大摩轉倉（單日流入 {inflow_pct:.2f}%）"
                        "或配售／可轉債公告訊號。"
                    ),
                }
            )
        else:
            primary_badge = "全流通就緒（監控四大外資行轉倉與配售）"
            severity = "watch"
            alerts.append(
                {
                    "rule_type": "short_watch",
                    "severity": "watch",
                    "title": "1.7828 億股全流通已獲批（CCASS 98.12%）",
                    "message": "密切追蹤滙豐／花旗／摩通／大摩突發大額轉倉，及港交所配售或可換股債券公告。",
                }
            )

        if date(2027, 1, 6) <= as_of_date <= date(2027, 1, 8):
            calendar_guardrail_active = True
            severity = "danger"
            alerts.insert(
                0,
                {
                    "rule_type": "calendar_guardrail",
                    "severity": "danger",
                    "title": "【日曆護欄警報】2027-01-06 至 2027-01-08 禁忌窗口",
                    "message": "嚴禁解禁當日追空（2026-07-09 半年解禁曾單日急升逾 20%）",
                },
            )

    elif code == "00100.HK":
        surge_pct = float(stock.get("ccass_total_surge_pct") or 0.0)
        wvr_hits = detect_wvr_conversion_or_placing(announcements)
        triggered = (
            surge_pct >= 5.0
            or int(stock.get("wvr_or_placing_detected") or 0) == 1
            or len(wvr_hits) > 0
        )

        if triggered:
            primary_badge = "做空觸發：CCASS 實物存入激增／B 轉 A 配售"
            severity = "critical"
            alerts.append(
                {
                    "rule_type": "short_trigger",
                    "severity": "critical",
                    "title": "MiniMax-W 實物存倉／轉換觸發",
                    "message": (
                        f"偵測到 CCASS 總股數突增 {surge_pct:.2f}%（參考 2026 年 7 月解禁前曾現約 40% 存入潮）"
                        "或不同投票權 B 類轉 A 類／配售公告。"
                    ),
                }
            )
        else:
            primary_badge = "監控 CCASS 實物存入激增及 B 轉 A／配售公告"
            severity = "watch"
            alerts.append(
                {
                    "rule_type": "short_watch",
                    "severity": "watch",
                    "title": "先導指標：實物存倉與同股不同權轉換",
                    "message": "參考 2026 年 7 月解禁前約 40% CCASS 存倉先例，監控總持倉突增及 B 轉 A／配售披露。",
                }
            )
    else:
        primary_badge = "監控中"
        severity = "watch"

    return {
        "primary_badge": primary_badge,
        "severity": severity,
        "alerts": alerts,
        "calendar_guardrail_active": calendar_guardrail_active,
    }
