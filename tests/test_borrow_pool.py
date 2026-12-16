from backend.scrapers import (
    parse_hkex_dayquot_short_turnover,
    parse_hkex_ds_csv,
    parse_ibkr_shortstock_text,
)
from backend.seed_data import SEED_STOCKS


def test_parse_ibkr_shortstock_text() -> None:
    sample = "\n".join(
        [
            "#BOF|2026.12.16|01:02:59",
            "#SYM|CUR|NAME|CON|ISIN|REBATERATE|FEERATE|AVAILABLE|FIGI|",
            "1|HKD|CKH|1|HK1|2.0811|0.9544|>10000000|FIGI1|",
            "2513|HKD|Z AI CO LTD|842382870|CNE100007DH9|-41.0608|44.0963|30000|FIGI2|",
            "3317|HKD|SHENZHEN XUNCE|840179204|CNE100007CW0|-46.7682|49.8037|50|FIGI3|",
            "6082|HKD|SHANGHAI BIREN|841249842|CNE100007DD8|-8.8788|11.9143|250000|FIGI4|",
            "#EOF|703",
        ]
    )
    res = parse_ibkr_shortstock_text(sample, SEED_STOCKS)
    assert res["stocked_count"] == 3
    upd = res["updates"]
    assert upd["02513.HK"]["ibkr_available_shares"] == 30000
    assert upd["02513.HK"]["ibkr_fee_rate_pct"] == 44.10
    assert upd["03317.HK"]["ibkr_available_shares"] == 50
    assert upd["03317.HK"]["ibkr_fee_rate_pct"] == 49.80
    assert upd["06082.HK"]["ibkr_available_shares"] == 250000
    assert upd["06082.HK"]["ibkr_fee_rate_pct"] == 11.91
    assert upd["00100.HK"]["ibkr_available_shares"] == 0
    assert upd["00100.HK"]["ibkr_fee_rate_pct"] is None
    assert upd["06651.HK"]["ibkr_available_shares"] == 0
    assert upd["06600.HK"]["ibkr_available_shares"] == 0


def test_parse_hkex_ds_csv() -> None:
    sample_csv = "\n".join(
        [
            "可進行賣空的指定證券名單,",
            "生效日期:18/12/2026,",
            "附註:不包括已除牌證券,",
            "",
            "數目,股份代號,股份簡稱,交易貨幣,種類,豁免賣空價規例,備註",
            "36,100,MINIMAX-W,HKD,股本證券,,,",
            "504,2513,智譜,HKD,股本證券,,,",
            "753,3317,迅策,HKD,股本證券,,,",
            "921,6082,壁仞科技,HKD,股本證券,,,",
            "939,6600,臥安機器人,HKD,股本證券,,,",
            "944,6651,五一視界,HKD,股本證券,,,",
        ]
    )
    res = parse_hkex_ds_csv(sample_csv, SEED_STOCKS)
    assert res["eligible_count"] == 6
    assert res["effective_date"] == "2026-12-18"
    for code in ("03317.HK", "06651.HK", "06600.HK", "06082.HK", "02513.HK", "00100.HK"):
        assert res["updates"][code]["hkex_short_eligible"] == 1
        assert res["updates"][code]["tick_rule_exempt"] == 0


def test_parse_hkex_dayquot_short_turnover() -> None:
    sample_html = """
    <a name = "short_selling">SHORT SELLING TURNOVER - DAILY REPORT</a>
      100 MINIMAX-W             3,245,320         689,561,114      37,650,569       7,898,972,429
     2513 Z.AI                  1,477,100         668,502,320      15,758,163       7,149,140,367
     6082 BIREN TECH            5,908,000          99,915,498      48,934,316         828,375,956
     6600 ONEROBOTICS               3,300             108,582       1,988,000          66,128,630
    <a name = "adj_short">PREVIOUS DAY'S ADJUSTED SHORT SELLING TURNOVER</a>
      100 MINIMAX-W             2,656,680         598,904,008
    """
    res = parse_hkex_dayquot_short_turnover(sample_html, "2026-12-15", SEED_STOCKS)
    assert res["matched_count"] == 4
    upd = res["updates"]
    assert upd["00100.HK"]["hkex_daily_short_shares"] == 3245320
    assert upd["00100.HK"]["hkex_daily_short_ratio_pct"] == 8.73
    assert upd["06082.HK"]["hkex_daily_short_ratio_pct"] == 12.06
    assert upd["06600.HK"]["hkex_daily_short_ratio_pct"] == 0.16
