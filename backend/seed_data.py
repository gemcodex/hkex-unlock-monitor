from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .database import get_connection, init_db

DEFAULT_SETTINGS: dict[str, str] = {
    "fx_usd_hkd": "7.78",
    "fx_rmb_hkd": "1.09",
    "simulated_date": "",
    "last_refresh_at": "2026-12-16 09:02 HKT（初始核實基線）",
    "yahoo_source_status": "已核實基線（2026-12-16）",
    "sfc_source_status": "已核實 SFC 淡倉報告（2026-12-04）",
    "hkexnews_source_status": "已核實基線（待首輪掃描）",
    "ccass_source_status": "已核實 CCASS 基線（2026-12-16）",
    "borrow_pool_source_status": "已核實 IBKR 融券池＋港交所賣空日報（2026-12-16）",
}

ZHIPU_DERIVATIVES = [
    {"code": "15980.HK", "name": "智譜信證七三沽A", "kind": "認沽輪"},
    {"code": "16133.HK", "name": "智譜中銀七三沽A", "kind": "認沽輪"},
    {"code": "16202.HK", "name": "智譜信證七二沽A", "kind": "認沽輪"},
    {"code": "17418.HK", "name": "智譜中銀七三沽B", "kind": "認沽輪"},
    {"code": "17531.HK", "name": "智譜匯豐七三沽A", "kind": "認沽輪"},
    {"code": "17568.HK", "name": "智譜摩通七三沽A", "kind": "認沽輪"},
    {"code": "18607.HK", "name": "智譜信證七五沽A", "kind": "認沽輪"},
    {"code": "55700.HK", "name": "智譜中銀七二熊A", "kind": "熊證"},
    {"code": "59701.HK", "name": "智譜瑞銀七三熊A", "kind": "熊證"},
    {"code": "64090.HK", "name": "智譜瑞銀七二熊A", "kind": "熊證"},
    {"code": "67761.HK", "name": "智譜匯豐七三熊A", "kind": "熊證"},
    {"code": "68926.HK", "name": "智譜瑞銀七三熊B", "kind": "熊證"},
]

MINIMAX_DERIVATIVES = [
    {"code": "16132.HK", "name": "稀宇中銀七三沽A", "kind": "認沽輪"},
    {"code": "16960.HK", "name": "稀宇摩通七三沽A", "kind": "認沽輪"},
    {"code": "17645.HK", "name": "稀宇麥銀七四沽A", "kind": "認沽輪"},
]

SEED_STOCKS: list[dict[str, Any]] = [
    {
        "stock_code": "03317.HK",
        "yf_ticker": "3317.HK",
        "hkex_stock_id": 1000285670,
        "sfc_code": "3317",
        "name_zh": "迅策",
        "tier_badge": "一線首選",
        "ipo_date": "2025-12-30",
        "ipo_price_hkd": 48.00,
        "unlock_date": "2026-12-30",
        "unlock_shares_100m": 2.44,
        "total_shares_100m": 3.308289,
        "unlock_pct_total": 73.90,
        "float_or_h_shares_100m": 0.8618,
        "float_basis_label": "解禁前流通盤",
        "unlock_pct_float": 283.14,
        "baseline_price_hkd": 48.98,
        "latest_price_hkd": 48.98,
        "price_source": "已核實基線（2026-12-16）",
        "baseline_mcap_100m_hkd": 162.04,
        "fin_period_label": "1H26",
        "fin_rev_text": "9.67 億元人民幣",
        "fin_profit_text": "淨利潤 0.73 億元人民幣",
        "val_metric_type": "市盈率 P/E",
        "baseline_val_multiple": 103.0,
        "pre_ipo_note": "Pre-IPO 輪次成本（人民幣）：A 1.82、A+ 4.83、B 7.02、C/C+ 10.44、D 16.58、Crossover 20.73",
        "ccass_total_pct": 85.00,
        "ccass_total_shares_100m": 2.8120,
        "csdc_pct": 67.37,
        "baseline_csdc_pct": 67.37,
        "ccass_broker_note": "滙豐 C00019 於 2026-12-08 單日流入 +1,999 萬股；持續監控 5 億港元回購計劃執行公告",
        "ccass_daily_broker_inflow_pct": 0.0,
        "ccass_free_float_expansion_pct": 0.0,
        "ccass_total_surge_pct": 0.0,
        "sfc_short_date": "2026-12-04",
        "sfc_short_shares_10k": 148.52,
        "sfc_short_val_100m_hkd": 0.76,
        "sfc_short_wow_pct": 28.6,
        "adt_5d_100m_hkd": 1.28,
        "borrow_rate_pct": 49.8,
        "full_circulation_approved": 1,
        "buyback_exec_detected": 0,
        "placing_or_cb_detected": 0,
        "wvr_or_placing_detected": 0,
        "default_position_hkd": 10000000.0,
        "default_holding_days": 20,
        "hkex_short_eligible": 1,
        "hkex_ds_effective_date": "2026-12-11",
        "tick_rule_exempt": 0,
        "ibkr_available_shares": 50,
        "ibkr_fee_rate_pct": 49.80,
        "ibkr_rebate_rate_pct": -46.77,
        "ibkr_updated_at": "2026-12-16 09:02 HKT",
        "hkex_daily_short_date": "2026-12-15",
        "hkex_daily_short_shares": 97000,
        "hkex_daily_short_hkd": 4574934.0,
        "hkex_daily_total_hkd": 116088125.0,
        "hkex_daily_short_ratio_pct": 3.94,
        "phillip_sbl_available": 0,
        "warrant_kw": "迅策",
        "listed_puts_json": "[]",
        "borrow_routing_advice": "IBKR 自助池僅剩 50 股碎股（年息 49.80%）；中登 A00005 鎖定 67.37% 不外借，建議經大型 PB 櫃檯詢價或待滙豐 C00019 等商行轉倉放券。",
    },
    {
        "stock_code": "06651.HK",
        "yf_ticker": "6651.HK",
        "hkex_stock_id": 1000285672,
        "sfc_code": "6651",
        "name_zh": "五一視界",
        "tier_badge": "次級觀察",
        "ipo_date": "2025-12-30",
        "ipo_price_hkd": 30.50,
        "unlock_date": "2026-12-30",
        "unlock_shares_100m": 2.55,
        "total_shares_100m": 4.306866,
        "unlock_pct_total": 60.90,
        "float_or_h_shares_100m": 1.6373,
        "float_basis_label": "解禁前流通盤",
        "unlock_pct_float": 155.75,
        "baseline_price_hkd": 38.16,
        "latest_price_hkd": 38.16,
        "price_source": "已核實基線（2026-12-16）",
        "baseline_mcap_100m_hkd": 164.35,
        "fin_period_label": "1H26／FY25",
        "fin_rev_text": "1H26 1.24 億元人民幣（FY25 3.48 億元）",
        "fin_profit_text": "1H26 虧損 0.70 億元人民幣（FY25 虧損 1.86 億元）",
        "val_metric_type": "市銷率 P/S",
        "baseline_val_multiple": 43.5,
        "pre_ipo_note": "Pre-IPO 輪次成本（人民幣）：A 0.44、A+ 1.09、B 3.26、B1 3.49、Mid 5.17、Late 1 10.16、Late 2 11.22、Final 11.51",
        "ccass_total_pct": None,
        "ccass_total_shares_100m": None,
        "csdc_pct": None,
        "baseline_csdc_pct": None,
        "ccass_broker_note": "實時借券年息基線約 100%，屬高息軋空風險閘門；待年息降至 20% 或以下或解禁後自由流通盤大增方分批介入",
        "ccass_daily_broker_inflow_pct": 0.0,
        "ccass_free_float_expansion_pct": 0.0,
        "ccass_total_surge_pct": 0.0,
        "sfc_short_date": "2026-12-04",
        "sfc_short_shares_10k": 71.50,
        "sfc_short_val_100m_hkd": 0.30,
        "sfc_short_wow_pct": 38.9,
        "adt_5d_100m_hkd": 1.11,
        "borrow_rate_pct": 100.0,
        "full_circulation_approved": 1,
        "buyback_exec_detected": 0,
        "placing_or_cb_detected": 0,
        "wvr_or_placing_detected": 0,
        "default_position_hkd": 5000000.0,
        "default_holding_days": 14,
        "hkex_short_eligible": 1,
        "hkex_ds_effective_date": "2026-12-11",
        "tick_rule_exempt": 0,
        "ibkr_available_shares": 0,
        "ibkr_fee_rate_pct": None,
        "ibkr_rebate_rate_pct": None,
        "ibkr_updated_at": "2026-12-16 09:02 HKT",
        "hkex_daily_short_date": "2026-12-15",
        "hkex_daily_short_shares": 28000,
        "hkex_daily_short_hkd": 1102552.0,
        "hkex_daily_total_hkd": 147281991.0,
        "hkex_daily_short_ratio_pct": 0.75,
        "phillip_sbl_available": 0,
        "warrant_kw": "五一",
        "listed_puts_json": "[]",
        "borrow_routing_advice": "IBKR 公開池 0 股缺貨且市場借券年息高達 ~100%，全市場單日沽空僅 110 萬港元（0.75%）。暫緩建倉，等待 12 月 30 日解禁後外資券商新貨入倉降息。",
    },
    {
        "stock_code": "06600.HK",
        "yf_ticker": "6600.HK",
        "hkex_stock_id": 1000286045,
        "sfc_code": "6600",
        "name_zh": "臥安機器人",
        "tier_badge": "次級觀察",
        "ipo_date": "2025-12-30",
        "ipo_price_hkd": 73.80,
        "unlock_date": "2026-12-30",
        "unlock_shares_100m": 1.564,
        "total_shares_100m": 2.243645,
        "unlock_pct_total": 69.40,
        "float_or_h_shares_100m": 0.6896,
        "float_basis_label": "解禁前流通盤",
        "unlock_pct_float": 226.80,
        "baseline_price_hkd": 32.26,
        "latest_price_hkd": 32.26,
        "price_source": "已核實基線（2026-12-16）",
        "baseline_mcap_100m_hkd": 72.38,
        "fin_period_label": "1H26",
        "fin_rev_text": "5.22 億元人民幣",
        "fin_profit_text": "虧損 0.38 億元人民幣",
        "val_metric_type": "市銷率 P/S",
        "baseline_val_multiple": 6.4,
        "pre_ipo_note": "Pre-IPO 輪次成本（港元）：天使 0.22、Pre-A 0.34、A 0.58、A+ 2.66、B 7.88、B+ 9.84、C 21.80",
        "ccass_total_pct": None,
        "ccass_total_shares_100m": None,
        "csdc_pct": 78.23,
        "baseline_csdc_pct": 78.23,
        "ccass_broker_note": "中登 A00005 持倉 78.23%，5 日均成交僅約 1,600 萬港元，鎖定為流動性不足（放棄重倉）",
        "ccass_daily_broker_inflow_pct": 0.0,
        "ccass_free_float_expansion_pct": 0.0,
        "ccass_total_surge_pct": 0.0,
        "sfc_short_date": "2026-12-04",
        "sfc_short_shares_10k": 50.43,
        "sfc_short_val_100m_hkd": 0.16,
        "sfc_short_wow_pct": -2.1,
        "adt_5d_100m_hkd": 0.16,
        "borrow_rate_pct": 12.0,
        "full_circulation_approved": 1,
        "buyback_exec_detected": 0,
        "placing_or_cb_detected": 0,
        "wvr_or_placing_detected": 0,
        "default_position_hkd": 3000000.0,
        "default_holding_days": 20,
        "hkex_short_eligible": 1,
        "hkex_ds_effective_date": "2026-12-11",
        "tick_rule_exempt": 0,
        "ibkr_available_shares": 0,
        "ibkr_fee_rate_pct": None,
        "ibkr_rebate_rate_pct": None,
        "ibkr_updated_at": "2026-12-16 09:02 HKT",
        "hkex_daily_short_date": "2026-12-15",
        "hkex_daily_short_shares": 3300,
        "hkex_daily_short_hkd": 108582.0,
        "hkex_daily_total_hkd": 66128630.0,
        "hkex_daily_short_ratio_pct": 0.16,
        "phillip_sbl_available": 0,
        "warrant_kw": "臥安",
        "listed_puts_json": "[]",
        "borrow_routing_advice": "IBKR 與本地零售券商均缺貨，78.23% 籌碼鎖於港股通中登 A00005（不可離岸借券），單日賣空僅 10.86 萬港元。維持觀望。",
    },
    {
        "stock_code": "06082.HK",
        "yf_ticker": "6082.HK",
        "hkex_stock_id": 1000286044,
        "sfc_code": "6082",
        "name_zh": "壁仞科技",
        "tier_badge": "次級觀察",
        "ipo_date": "2026-01-02",
        "ipo_price_hkd": 19.60,
        "unlock_date": "2027-01-02",
        "unlock_shares_100m": 8.675,
        "total_shares_100m": 27.30,
        "unlock_pct_total": 31.78,
        "float_or_h_shares_100m": 4.62,
        "float_basis_label": "現有已上市H股",
        "unlock_pct_float": 187.77,
        "baseline_price_hkd": 17.00,
        "latest_price_hkd": 17.00,
        "price_source": "已核實基線（2026-12-16）",
        "baseline_mcap_100m_hkd": 464.10,
        "fin_period_label": "1H26",
        "fin_rev_text": "12.36 億元人民幣",
        "fin_profit_text": "經調整虧損 3.37 億元人民幣",
        "val_metric_type": "市銷率 P/S",
        "baseline_val_multiple": 16.3,
        "pre_ipo_note": "Pre-IPO 估算成本（港元）：Pre-A 約 1.82、Final 約 11.69；8.68 億股全流通申請截至 2026-11-30 未完成轉換",
        "ccass_total_pct": None,
        "ccass_total_shares_100m": None,
        "csdc_pct": None,
        "baseline_csdc_pct": None,
        "ccass_broker_note": "8.68 億股 H 股全流通上市批文未落地，SFC 淡倉已累積 15.18 億港元，慎防擁擠淡倉逼空",
        "ccass_daily_broker_inflow_pct": 0.0,
        "ccass_free_float_expansion_pct": 0.0,
        "ccass_total_surge_pct": 0.0,
        "sfc_short_date": "2026-12-04",
        "sfc_short_shares_10k": 8603.59,
        "sfc_short_val_100m_hkd": 15.18,
        "sfc_short_wow_pct": 30.9,
        "adt_5d_100m_hkd": 11.36,
        "borrow_rate_pct": 11.91,
        "full_circulation_approved": 0,
        "buyback_exec_detected": 0,
        "placing_or_cb_detected": 0,
        "wvr_or_placing_detected": 0,
        "default_position_hkd": 10000000.0,
        "default_holding_days": 20,
        "hkex_short_eligible": 1,
        "hkex_ds_effective_date": "2026-12-11",
        "tick_rule_exempt": 0,
        "ibkr_available_shares": 250000,
        "ibkr_fee_rate_pct": 11.91,
        "ibkr_rebate_rate_pct": -8.88,
        "ibkr_updated_at": "2026-12-16 09:02 HKT",
        "hkex_daily_short_date": "2026-12-15",
        "hkex_daily_short_shares": 5908000,
        "hkex_daily_short_hkd": 99915498.0,
        "hkex_daily_total_hkd": 828375956.0,
        "hkex_daily_short_ratio_pct": 12.06,
        "phillip_sbl_available": 0,
        "warrant_kw": "壁仞",
        "listed_puts_json": "[]",
        "borrow_routing_advice": "公開池貨源最充裕：IBKR 實時可借 25.00 萬股（年息 11.91%），港交所單日賣空近 1 億港元（佔比 12.06%）。惟 8.68 億股全流通批文未落地，切忌在批文前重倉追空。",
    },
    {
        "stock_code": "02513.HK",
        "yf_ticker": "2513.HK",
        "hkex_stock_id": 1000286748,
        "sfc_code": "2513",
        "name_zh": "智譜",
        "tier_badge": "一線首選",
        "ipo_date": "2026-01-08",
        "ipo_price_hkd": 116.20,
        "unlock_date": "2027-01-08",
        "unlock_shares_100m": 1.7828,
        "total_shares_100m": 4.875872,
        "unlock_pct_total": 36.53,
        "float_or_h_shares_100m": 2.629886,
        "float_basis_label": "H股總數",
        "unlock_pct_float": 67.79,
        "baseline_price_hkd": 453.00,
        "latest_price_hkd": 453.00,
        "price_source": "已核實基線（2026-12-16）",
        "baseline_mcap_100m_hkd": 2208.77,
        "fin_period_label": "1H26",
        "fin_rev_text": "9.54 億元人民幣",
        "fin_profit_text": "虧損 20.72 億元人民幣",
        "val_metric_type": "市銷率 P/S",
        "baseline_val_multiple": 100.2,
        "pre_ipo_note": "累計 Pre-IPO 融資總額 83.64 億元人民幣（各輪每股成本支援手動輸入及即時換算）",
        "ccass_total_pct": 98.12,
        "ccass_total_shares_100m": 2.5804,
        "csdc_pct": None,
        "baseline_csdc_pct": None,
        "ccass_broker_note": "1.7828 億股全流通已獲批，CCASS 比率達 98.12%；重點監控滙豐／花旗／摩通／大摩突發轉倉及配售／可轉債公告",
        "ccass_daily_broker_inflow_pct": 0.0,
        "ccass_free_float_expansion_pct": 0.0,
        "ccass_total_surge_pct": 0.0,
        "sfc_short_date": "2026-12-04",
        "sfc_short_shares_10k": 1316.40,
        "sfc_short_val_100m_hkd": 47.73,
        "sfc_short_wow_pct": -3.6,
        "adt_5d_100m_hkd": 64.53,
        "borrow_rate_pct": 44.10,
        "full_circulation_approved": 1,
        "buyback_exec_detected": 0,
        "placing_or_cb_detected": 0,
        "wvr_or_placing_detected": 0,
        "default_position_hkd": 20000000.0,
        "default_holding_days": 20,
        "hkex_short_eligible": 1,
        "hkex_ds_effective_date": "2026-12-11",
        "tick_rule_exempt": 0,
        "ibkr_available_shares": 30000,
        "ibkr_fee_rate_pct": 44.10,
        "ibkr_rebate_rate_pct": -41.06,
        "ibkr_updated_at": "2026-12-16 09:02 HKT",
        "hkex_daily_short_date": "2026-12-15",
        "hkex_daily_short_shares": 1477100,
        "hkex_daily_short_hkd": 668502320.0,
        "hkex_daily_total_hkd": 7149140367.0,
        "hkex_daily_short_ratio_pct": 9.35,
        "phillip_sbl_available": 0,
        "warrant_kw": "智譜",
        "listed_puts_json": json.dumps(ZHIPU_DERIVATIVES, ensure_ascii=False),
        "borrow_routing_advice": "雙軌並行：IBKR 實時有 3.00 萬股（約 1,333 萬港元，年息 44.10%），PB 機構池單日沽空達 6.69 億港元；若嫌借券息貴或防 01-06 至 01-08 急升迫倉，可直接買入場內認沽輪（16133.HK／17568.HK／17531.HK 等）免借貨。",
    },
    {
        "stock_code": "00100.HK",
        "yf_ticker": "0100.HK",
        "hkex_stock_id": 1000286746,
        "sfc_code": "100",
        "name_zh": "MiniMax-W",
        "tier_badge": "一線首選",
        "ipo_date": "2026-01-09",
        "ipo_price_hkd": 165.00,
        "unlock_date": "2027-01-08",
        "unlock_shares_100m": 1.04,
        "total_shares_100m": 3.524818,
        "unlock_pct_total": 29.50,
        "float_or_h_shares_100m": 2.484818,
        "float_basis_label": "非本輪解禁股本",
        "unlock_pct_float": 41.85,
        "baseline_price_hkd": 219.20,
        "latest_price_hkd": 219.20,
        "price_source": "已核實基線（2026-12-16）",
        "baseline_mcap_100m_hkd": 772.64,
        "fin_period_label": "1H26",
        "fin_rev_text": "1.17 億美元",
        "fin_profit_text": "經調整虧損 2.93 億美元",
        "val_metric_type": "市銷率 P/S",
        "baseline_val_multiple": 42.3,
        "pre_ipo_note": "Pre-IPO 輪次成本（美元）：早期低位 1.69 至 後期高位 15.14",
        "ccass_total_pct": None,
        "ccass_total_shares_100m": None,
        "csdc_pct": None,
        "baseline_csdc_pct": None,
        "ccass_broker_note": "監控 CCASS 總股數突發實物存入激增（參考 2026 年 7 月解禁前曾出現約 40% 存倉潮）及 B 類轉 A 類／配售公告",
        "ccass_daily_broker_inflow_pct": 0.0,
        "ccass_free_float_expansion_pct": 0.0,
        "ccass_total_surge_pct": 0.0,
        "sfc_short_date": "2026-12-04",
        "sfc_short_shares_10k": 2353.92,
        "sfc_short_val_100m_hkd": 36.58,
        "sfc_short_wow_pct": 9.2,
        "adt_5d_100m_hkd": 114.47,
        "borrow_rate_pct": 5.0,
        "full_circulation_approved": 1,
        "buyback_exec_detected": 0,
        "placing_or_cb_detected": 0,
        "wvr_or_placing_detected": 0,
        "default_position_hkd": 20000000.0,
        "default_holding_days": 20,
        "hkex_short_eligible": 1,
        "hkex_ds_effective_date": "2026-12-11",
        "tick_rule_exempt": 0,
        "ibkr_available_shares": 0,
        "ibkr_fee_rate_pct": None,
        "ibkr_rebate_rate_pct": None,
        "ibkr_updated_at": "2026-12-16 09:02 HKT",
        "hkex_daily_short_date": "2026-12-15",
        "hkex_daily_short_shares": 3245320,
        "hkex_daily_short_hkd": 689561114.0,
        "hkex_daily_total_hkd": 7898972429.0,
        "hkex_daily_short_ratio_pct": 8.73,
        "phillip_sbl_available": 0,
        "warrant_kw": "稀宇",
        "listed_puts_json": json.dumps(MINIMAX_DERIVATIVES, ensure_ascii=False),
        "borrow_routing_advice": "IBKR 零售自助池 0 股，但港交所單日機構沽空高達 6.90 億港元（324.5 萬股），貨源集中於高盛／摩通／瑞銀 PB 大宗池；免借貨替代可買場內認沽輪（16132.HK／16960.HK／17645.HK）。",
    },
]

SEED_PRE_IPO_ROUNDS: dict[str, list[dict[str, Any]]] = {
    "03317.HK": [
        {"round_order": 1, "round_name": "A輪", "currency": "RMB", "cost_orig": 1.82, "is_estimated": 0},
        {"round_order": 2, "round_name": "A+輪", "currency": "RMB", "cost_orig": 4.83, "is_estimated": 0},
        {"round_order": 3, "round_name": "B輪", "currency": "RMB", "cost_orig": 7.02, "is_estimated": 0},
        {"round_order": 4, "round_name": "C/C+輪", "currency": "RMB", "cost_orig": 10.44, "is_estimated": 0},
        {"round_order": 5, "round_name": "D輪", "currency": "RMB", "cost_orig": 16.58, "is_estimated": 0},
        {"round_order": 6, "round_name": "Crossover輪", "currency": "RMB", "cost_orig": 20.73, "is_estimated": 0},
    ],
    "06651.HK": [
        {"round_order": 1, "round_name": "A輪", "currency": "RMB", "cost_orig": 0.44, "is_estimated": 0},
        {"round_order": 2, "round_name": "A+輪", "currency": "RMB", "cost_orig": 1.09, "is_estimated": 0},
        {"round_order": 3, "round_name": "B輪", "currency": "RMB", "cost_orig": 3.26, "is_estimated": 0},
        {"round_order": 4, "round_name": "B1輪", "currency": "RMB", "cost_orig": 3.49, "is_estimated": 0},
        {"round_order": 5, "round_name": "Mid輪", "currency": "RMB", "cost_orig": 5.17, "is_estimated": 0},
        {"round_order": 6, "round_name": "Late 1輪", "currency": "RMB", "cost_orig": 10.16, "is_estimated": 0},
        {"round_order": 7, "round_name": "Late 2輪", "currency": "RMB", "cost_orig": 11.22, "is_estimated": 0},
        {"round_order": 8, "round_name": "Final輪", "currency": "RMB", "cost_orig": 11.51, "is_estimated": 0},
    ],
    "06600.HK": [
        {"round_order": 1, "round_name": "天使輪", "currency": "HKD", "cost_orig": 0.22, "is_estimated": 0},
        {"round_order": 2, "round_name": "Pre-A輪", "currency": "HKD", "cost_orig": 0.34, "is_estimated": 0},
        {"round_order": 3, "round_name": "A輪", "currency": "HKD", "cost_orig": 0.58, "is_estimated": 0},
        {"round_order": 4, "round_name": "A+輪", "currency": "HKD", "cost_orig": 2.66, "is_estimated": 0},
        {"round_order": 5, "round_name": "B輪", "currency": "HKD", "cost_orig": 7.88, "is_estimated": 0},
        {"round_order": 6, "round_name": "B+輪", "currency": "HKD", "cost_orig": 9.84, "is_estimated": 0},
        {"round_order": 7, "round_name": "C輪", "currency": "HKD", "cost_orig": 21.80, "is_estimated": 0},
    ],
    "06082.HK": [
        {"round_order": 1, "round_name": "Pre-A輪（估算）", "currency": "HKD", "cost_orig": 1.82, "is_estimated": 1},
        {"round_order": 2, "round_name": "Final輪（估算）", "currency": "HKD", "cost_orig": 11.69, "is_estimated": 1},
    ],
    "02513.HK": [
        {"round_order": 1, "round_name": "早期輪次（待填／可編輯）", "currency": "RMB", "cost_orig": None, "is_estimated": 0},
        {"round_order": 2, "round_name": "最後一輪（待填／可編輯）", "currency": "RMB", "cost_orig": None, "is_estimated": 0},
    ],
    "00100.HK": [
        {"round_order": 1, "round_name": "早期低位輪（Low）", "currency": "USD", "cost_orig": 1.69, "is_estimated": 0},
        {"round_order": 2, "round_name": "後期高位輪（High）", "currency": "USD", "cost_orig": 15.14, "is_estimated": 0},
    ],
}


def build_default_borrow_venues(stock: dict[str, Any]) -> list[dict[str, Any]]:
    code = stock["stock_code"]
    ibkr_sh = int(stock.get("ibkr_available_shares") or 0)
    ibkr_fee = stock.get("ibkr_fee_rate_pct")
    short_hkd_10k = round(float(stock.get("hkex_daily_short_hkd") or 0.0) / 10_000.0, 1)
    short_ratio = float(stock.get("hkex_daily_short_ratio_pct") or 0.0)
    short_shares = int(stock.get("hkex_daily_short_shares") or 0)
    puts_list = json.loads(stock.get("listed_puts_json") or "[]")
    put_warrants = [x for x in puts_list if x.get("kind") == "認沽輪"]
    bear_cbbcs = [x for x in puts_list if x.get("kind") == "熊證"]

    if ibkr_sh >= 10000:
        ibkr_status = "有貨可借"
        ibkr_note = f"IBKR 公開 FTP 實時報出 {ibkr_sh:,} 股可借（年息 {ibkr_fee:.2f}%），可直接電子落盤。"
    elif ibkr_sh > 0:
        ibkr_status = "僅剩碎股"
        ibkr_note = f"IBKR 公開池僅餘 {ibkr_sh:,} 股（不足一手或極少量，年息 {ibkr_fee:.2f}%），難以建立主倉。"
    else:
        ibkr_status = "公開池缺貨"
        ibkr_note = "IBKR 公開電子池顯示 0 股；半新股多轉由機構 PB 櫃檯或客戶轉倉詢價借券。"

    if short_hkd_10k >= 5000:
        pb_status = "機構池活躍"
        pb_note = f"港交所日報顯示單日實際賣空 {short_hkd_10k:,.1f} 萬港元（佔總成交 {short_ratio:.2f}%），高盛／摩通／瑞銀／滙豐 PB 託管盤存貨充足，需致電 Margin/Stock Loan Desk 鎖定 Locate。"
    elif short_hkd_10k >= 300:
        pb_status = "少量流通"
        pb_note = f"港交所單日賣空 {short_hkd_10k:,.1f} 萬港元（佔 {short_ratio:.2f}%），僅部分主經紀商有零星轉倉貨源，需逐日詢價。"
    else:
        pb_status = "極度緊絀"
        pb_note = f"港交所單日賣空僅 {short_hkd_10k:,.1f} 萬港元（佔 {short_ratio:.2f}%），機構池幾乎無穩定出借盤。"

    if code in ("00100.HK", "02513.HK"):
        futu_status = "需 App 實時詢價"
        futu_note = "富途／老虎為全市場熱門 AI 標的，盤中不定期釋出客戶授權融資盤及上游融券池，息率通常較高（建議對比 IBKR）。"
    elif code == "06082.HK":
        futu_status = "較易借入"
        futu_note = "同業公開池充足且單日沽空佔比逾 12%，富途／華泰國際／老虎通常可提供電子融券額度。"
    else:
        futu_status = "極難借入"
        futu_note = "中小型半新股或高港股通持股標的，互聯網券商池長期顯示無券或超高息，請於交易時段在 App 內複核。"

    if int(stock.get("phillip_sbl_available") or 0) == 1:
        local_status = "名單內可電詢"
        local_note = "已列於輝立證券借貨沽空名單，需致電交易員或借貨部確認當日庫存及息率（P+3% 參考）。"
    else:
        local_status = "未入公開名單"
        local_note = "輝立 SBL 公開常備名單未見此股；耀才／致富／中資大行需透過專屬客戶經理人工向同業借貸櫃檯詢價。"

    if put_warrants:
        sample_codes = "、".join(x["code"] for x in put_warrants[:4])
        deriv_status = f"免借貨替代（{len(put_warrants)}隻認沽輪）"
        deriv_note = (
            f"已有 {len(put_warrants)} 隻場內認沽窩輪（如 {sample_codes}）"
            + (f"及 {len(bear_cbbcs)} 隻熊證" if bear_cbbcs else "")
            + "，買入認沽輪無需借貨、零召回風險且不受 Tick Rule 限制（注意引伸波幅與溢價；熊證防收回風險）。"
        )
    else:
        deriv_status = "暫無衍生替代"
        deriv_note = "聯交所目前未見此股上市認沽窩輪或熊證，做空只能透過現貨借券執行。"

    ts = str(stock.get("ibkr_updated_at") or "2026-12-16 09:02 HKT")
    return [
        {
            "stock_code": code,
            "venue_order": 1,
            "venue_key": "IBKR",
            "venue_name": "IBKR 盈透電子自助池",
            "venue_type": "電子融券 FTP 實時抓取",
            "availability_status": ibkr_status,
            "available_shares": ibkr_sh,
            "indicative_rate_pct": ibkr_fee,
            "is_auto": 1,
            "notes": ibkr_note,
            "updated_at": ts,
        },
        {
            "stock_code": code,
            "venue_order": 2,
            "venue_key": "PRIME_BROKER",
            "venue_name": "外資機構 PB 大宗借券池",
            "venue_type": "港交所日報賣空實測推算",
            "availability_status": pb_status,
            "available_shares": short_shares,
            "indicative_rate_pct": None,
            "is_auto": 1,
            "notes": pb_note,
            "updated_at": str(stock.get("hkex_daily_short_date") or "2026-12-15"),
        },
        {
            "stock_code": code,
            "venue_order": 3,
            "venue_key": "FUTU_TIGER",
            "venue_name": "富途／老虎／華泰互聯網池",
            "venue_type": "App 實時融券／手動記錄",
            "availability_status": futu_status,
            "available_shares": None,
            "indicative_rate_pct": None,
            "is_auto": 0,
            "notes": futu_note,
            "updated_at": "手動核對／App 查詢",
        },
        {
            "stock_code": code,
            "venue_order": 4,
            "venue_key": "LOCAL_SBL",
            "venue_name": "輝立／耀才／本地大行 SBL",
            "venue_type": "輝立名單自動核對＋人工電詢",
            "availability_status": local_status,
            "available_shares": None,
            "indicative_rate_pct": None,
            "is_auto": 1,
            "notes": local_note,
            "updated_at": "2026-12-16 核對",
        },
        {
            "stock_code": code,
            "venue_order": 5,
            "venue_key": "LISTED_DERIVATIVES",
            "venue_name": "港交所場內認沽輪／熊證替代",
            "venue_type": "披露易產品清單自動掃描",
            "availability_status": deriv_status,
            "available_shares": len(put_warrants),
            "indicative_rate_pct": 0.0 if put_warrants else None,
            "is_auto": 1,
            "notes": deriv_note,
            "updated_at": "2026-12-16 核對",
        },
    ]


def seed_database(db_path: Path | str | None = None, force: bool = False) -> None:
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        for k, v in DEFAULT_SETTINGS.items():
            if force:
                conn.execute(
                    "INSERT INTO settings (key, value) VALUES (?, ?) "
                    "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                    (k, v),
                )
            else:
                conn.execute(
                    "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
                    (k, v),
                )

        borrow_cols = [
            "hkex_short_eligible",
            "hkex_ds_effective_date",
            "tick_rule_exempt",
            "ibkr_available_shares",
            "ibkr_fee_rate_pct",
            "ibkr_rebate_rate_pct",
            "ibkr_updated_at",
            "hkex_daily_short_date",
            "hkex_daily_short_shares",
            "hkex_daily_short_hkd",
            "hkex_daily_total_hkd",
            "hkex_daily_short_ratio_pct",
            "phillip_sbl_available",
            "warrant_kw",
            "listed_puts_json",
            "borrow_routing_advice",
        ]

        for stock in SEED_STOCKS:
            cols = list(stock.keys())
            placeholders = ", ".join("?" for _ in cols)
            col_names = ", ".join(cols)
            if force:
                update_clause = ", ".join(
                    f"{c} = excluded.{c}" for c in cols if c != "stock_code"
                )
                sql = (
                    f"INSERT INTO stocks ({col_names}) VALUES ({placeholders}) "
                    f"ON CONFLICT(stock_code) DO UPDATE SET {update_clause}"
                )
            else:
                sql = f"INSERT OR IGNORE INTO stocks ({col_names}) VALUES ({placeholders})"
            conn.execute(sql, [stock[c] for c in cols])

            if not force:
                # Non-destructive backfill for pre-existing monitor.db upgraded with borrow pool columns
                existing_row = conn.execute(
                    "SELECT borrow_routing_advice FROM stocks WHERE stock_code = ?",
                    (stock["stock_code"],),
                ).fetchone()
                if existing_row and not (existing_row["borrow_routing_advice"] or "").strip():
                    set_clause = ", ".join(f"{c} = ?" for c in borrow_cols)
                    conn.execute(
                        f"UPDATE stocks SET {set_clause} WHERE stock_code = ?",
                        [stock[c] for c in borrow_cols] + [stock["stock_code"]],
                    )

        for stock_code, rounds in SEED_PRE_IPO_ROUNDS.items():
            existing_cnt = conn.execute(
                "SELECT COUNT(*) AS cnt FROM pre_ipo_rounds WHERE stock_code = ?",
                (stock_code,),
            ).fetchone()["cnt"]
            if force or existing_cnt == 0:
                conn.execute(
                    "DELETE FROM pre_ipo_rounds WHERE stock_code = ?", (stock_code,)
                )
                for rnd in rounds:
                    conn.execute(
                        "INSERT INTO pre_ipo_rounds (stock_code, round_order, round_name, currency, cost_orig, is_estimated) "
                        "VALUES (?, ?, ?, ?, ?, ?)",
                        (
                            stock_code,
                            rnd["round_order"],
                            rnd["round_name"],
                            rnd["currency"],
                            rnd["cost_orig"],
                            rnd["is_estimated"],
                        ),
                    )

        for stock in SEED_STOCKS:
            for venue in build_default_borrow_venues(stock):
                if force:
                    conn.execute(
                        """
                        INSERT INTO borrow_venues (
                            stock_code, venue_order, venue_key, venue_name, venue_type,
                            availability_status, available_shares, indicative_rate_pct,
                            is_auto, notes, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(stock_code, venue_key) DO UPDATE SET
                            venue_order = excluded.venue_order,
                            venue_name = excluded.venue_name,
                            venue_type = excluded.venue_type,
                            availability_status = excluded.availability_status,
                            available_shares = excluded.available_shares,
                            indicative_rate_pct = excluded.indicative_rate_pct,
                            is_auto = excluded.is_auto,
                            notes = excluded.notes,
                            updated_at = excluded.updated_at
                        """,
                        (
                            venue["stock_code"],
                            venue["venue_order"],
                            venue["venue_key"],
                            venue["venue_name"],
                            venue["venue_type"],
                            venue["availability_status"],
                            venue["available_shares"],
                            venue["indicative_rate_pct"],
                            venue["is_auto"],
                            venue["notes"],
                            venue["updated_at"],
                        ),
                    )
                else:
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO borrow_venues (
                            stock_code, venue_order, venue_key, venue_name, venue_type,
                            availability_status, available_shares, indicative_rate_pct,
                            is_auto, notes, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            venue["stock_code"],
                            venue["venue_order"],
                            venue["venue_key"],
                            venue["venue_name"],
                            venue["venue_type"],
                            venue["availability_status"],
                            venue["available_shares"],
                            venue["indicative_rate_pct"],
                            venue["is_auto"],
                            venue["notes"],
                            venue["updated_at"],
                        ),
                    )

        # Seed initial CCASS snapshot for stocks with known baseline CSDC/CCASS
        for stock in SEED_STOCKS:
            if stock["ccass_total_pct"] is not None or stock["csdc_pct"] is not None:
                total_shares_int = (
                    int(round(stock["ccass_total_shares_100m"] * 100_000_000))
                    if stock["ccass_total_shares_100m"] is not None
                    else None
                )
                conn.execute(
                    """
                    INSERT OR IGNORE INTO ccass_snapshots (
                        stock_code, snapshot_date, ccass_total_pct, ccass_total_shares,
                        csdc_pct, hsbc_pct, top_foreign_pct, raw_source
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        stock["stock_code"],
                        "2026-12-15",
                        stock["ccass_total_pct"],
                        total_shares_int,
                        stock["csdc_pct"],
                        None,
                        None,
                        "2026-12-16 初始核實基線",
                    ),
                )

        conn.commit()
    finally:
        conn.close()
