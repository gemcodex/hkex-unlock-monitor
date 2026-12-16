from datetime import date

from backend.seed_data import SEED_STOCKS
from backend.triggers import evaluate_stock_triggers


def _seed_by_code(code: str) -> dict:
    return dict(next(s for s in SEED_STOCKS if s["stock_code"] == code))


def test_03317_xunce_triggers_and_buyback_stop_loss() -> None:
    st = _seed_by_code("03317.HK")
    ev0 = evaluate_stock_triggers(st, [], date(2026, 12, 16))
    assert ev0["severity"] == "watch"

    # CSDC outflow + >= 1.0% single-day broker inflow triggers short
    st_short = {**st, "csdc_pct": 64.5, "ccass_daily_broker_inflow_pct": 1.25}
    ev_short = evaluate_stock_triggers(st_short, [], date(2026, 12, 16))
    assert ev_short["severity"] == "critical"
    assert "做空觸發" in ev_short["primary_badge"]

    # Intention notice should NOT false-trigger buyback execution stop-loss
    intention_ann = [{"title": "自願公告 - 根據一般授權購回H股的意向", "date_time": "16/12/2026"}]
    ev_intent = evaluate_stock_triggers(st, intention_ann, date(2026, 12, 16))
    assert ev_intent["severity"] == "watch"

    # Next-day disclosure of buyback execution triggers stop-loss danger alert
    exec_ann = [{"title": "翌日披露報表 - 已發行股份變動及購回股份", "date_time": "18/12/2026"}]
    ev_exec = evaluate_stock_triggers(st, exec_ann, date(2026, 12, 18))
    assert ev_exec["severity"] == "danger"
    assert any(a["rule_type"] == "stop_loss" for a in ev_exec["alerts"])


def test_06651_51world_borrow_gate_and_float_override() -> None:
    st = _seed_by_code("06651.HK")
    ev_high = evaluate_stock_triggers(st, [], date(2026, 12, 16))
    assert ev_high["primary_badge"] == "暫緩建倉（高息軋空風險）"
    assert ev_high["severity"] == "danger"

    st_low = {**st, "borrow_rate_pct": 20.0}
    ev_low = evaluate_stock_triggers(st_low, [], date(2026, 12, 16))
    assert ev_low["primary_badge"] == "可分批介入"
    assert ev_low["severity"] == "ready"

    st_post_float = {**st, "borrow_rate_pct": 65.0, "ccass_free_float_expansion_pct": 15.0}
    ev_float = evaluate_stock_triggers(st_post_float, [], date(2026, 12, 31))
    assert ev_float["primary_badge"] == "可分批介入"
    assert ev_float["severity"] == "ready"


def test_06600_onerobotics_dual_liquidity_gate() -> None:
    st = _seed_by_code("06600.HK")
    ev_locked = evaluate_stock_triggers(st, [], date(2026, 12, 16))
    assert ev_locked["primary_badge"] == "流動性不足（放棄重倉）"
    assert ev_locked["severity"] == "locked"

    # ADT >= 0.50 alone without CSDC transfer >= 2% must stay locked
    st_adt_only = {**st, "adt_5d_100m_hkd": 0.65, "csdc_pct": 77.50}
    assert evaluate_stock_triggers(st_adt_only, [], date(2026, 12, 16))["severity"] == "locked"

    # Both ADT >= 0.50 AND CSDC transfer >= 2.0% unlocks
    st_both = {**st, "adt_5d_100m_hkd": 0.65, "csdc_pct": 75.80}
    ev_both = evaluate_stock_triggers(st_both, [], date(2026, 12, 16))
    assert ev_both["primary_badge"] == "流動性達標（可伺機部署）"
    assert ev_both["severity"] == "ready"


def test_06082_biren_hard_switch() -> None:
    st = _seed_by_code("06082.HK")
    ev_unapproved = evaluate_stock_triggers(st, [], date(2026, 12, 16))
    assert ev_unapproved["primary_badge"] == "批文未落地：慎防 15 億港元擁擠淡倉逼空"
    assert ev_unapproved["severity"] == "danger"

    fc_ann = [{"title": "聯交所就實施8.68億股H股全流通授出上市批准", "date_time": "22/12/2026"}]
    ev_approved = evaluate_stock_triggers(st, fc_ann, date(2026, 12, 22))
    assert ev_approved["primary_badge"] == "全流通就緒"
    assert ev_approved["severity"] == "ready"


def test_02513_zhipu_triggers_and_calendar_guardrail() -> None:
    st = _seed_by_code("02513.HK")
    ev_before = evaluate_stock_triggers(st, [], date(2027, 1, 5))
    assert ev_before["calendar_guardrail_active"] is False

    for d in (date(2027, 1, 6), date(2027, 1, 7), date(2027, 1, 8)):
        ev_guard = evaluate_stock_triggers(st, [], d)
        assert ev_guard["calendar_guardrail_active"] is True
        assert ev_guard["severity"] == "danger"
        assert "嚴禁解禁當日追空" in ev_guard["alerts"][0]["message"]

    ev_after = evaluate_stock_triggers(st, [], date(2027, 1, 9))
    assert ev_after["calendar_guardrail_active"] is False

    placing_ann = [{"title": "根據一般授權配售新H股及發行可換股債券", "date_time": "12/01/2027"}]
    ev_placing = evaluate_stock_triggers(st, placing_ann, date(2027, 1, 12))
    assert ev_placing["severity"] == "critical"


def test_00100_minimax_triggers() -> None:
    st = _seed_by_code("00100.HK")
    ev0 = evaluate_stock_triggers(st, [], date(2026, 12, 16))
    assert ev0["severity"] == "watch"

    st_surge = {**st, "ccass_total_surge_pct": 12.5}
    ev_surge = evaluate_stock_triggers(st_surge, [], date(2027, 1, 5))
    assert ev_surge["severity"] == "critical"

    wvr_ann = [{"title": "有關不同投票權受益人B類股份轉換為A類普通股之公告", "date_time": "05/01/2027"}]
    ev_wvr = evaluate_stock_triggers(st, wvr_ann, date(2027, 1, 5))
    assert ev_wvr["severity"] == "critical"
