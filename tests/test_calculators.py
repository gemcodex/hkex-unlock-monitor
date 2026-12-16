import pytest

from backend.calculators import (
    calc_carry_cost,
    calc_pre_ipo_metrics,
    calc_sfc_reporting_threshold,
    convert_to_hkd,
    summarize_paper_gain_range,
)


def test_convert_to_hkd() -> None:
    assert convert_to_hkd(10.0, "HKD") == pytest.approx(10.0)
    assert convert_to_hkd(10.0, "USD", usd_hkd=7.78) == pytest.approx(77.8)
    assert convert_to_hkd(10.0, "RMB", rmb_hkd=1.09) == pytest.approx(10.9)
    assert convert_to_hkd(10.0, "人民幣", rmb_hkd=1.10) == pytest.approx(11.0)
    with pytest.raises(ValueError):
        convert_to_hkd(10.0, "EUR")


def test_pre_ipo_metrics_and_range() -> None:
    # 03317.HK: A round RMB 1.82 vs IPO 48.00 HKD, ref 48.98 HKD, RMB/HKD=1.09
    early = calc_pre_ipo_metrics(1.82, "RMB", 48.00, 48.98, usd_hkd=7.78, rmb_hkd=1.09)
    assert early["hkd_cost"] == pytest.approx(1.98, abs=0.01)
    assert early["discount_to_ipo_pct"] == pytest.approx(95.87, abs=0.05)
    assert early["paper_gain_multiple"] == pytest.approx(24.69, abs=0.05)

    # 00100.HK: Low USD 1.69, High USD 15.14 vs IPO 165.00 HKD, ref 219.20 HKD, USD/HKD=7.78
    mm_low = calc_pre_ipo_metrics(1.69, "USD", 165.00, 219.20, usd_hkd=7.78, rmb_hkd=1.09)
    mm_high = calc_pre_ipo_metrics(15.14, "USD", 165.00, 219.20, usd_hkd=7.78, rmb_hkd=1.09)
    assert mm_low["hkd_cost"] == pytest.approx(13.15, abs=0.01)
    assert mm_low["paper_gain_multiple"] == pytest.approx(16.67, abs=0.02)
    assert mm_high["hkd_cost"] == pytest.approx(117.79, abs=0.01)
    assert mm_high["paper_gain_multiple"] == pytest.approx(1.86, abs=0.02)

    rng = summarize_paper_gain_range([mm_low, mm_high])
    assert rng["min_multiple"] == pytest.approx(1.86, abs=0.02)
    assert rng["max_multiple"] == pytest.approx(16.67, abs=0.02)

    # 02513.HK unentered round cost returns None cleanly
    blank = calc_pre_ipo_metrics(None, "RMB", 116.20, 453.00)
    assert blank["hkd_cost"] is None
    assert blank["paper_gain_multiple"] is None
    assert summarize_paper_gain_range([blank])["range_label"] == "待補充輪次成本"


def test_carry_cost_act_365() -> None:
    res = calc_carry_cost(
        position_hkd=10_000_000.0,
        borrow_rate_pct=100.0,
        holding_days=30,
        latest_price_hkd=38.16,
    )
    assert res["carry_cost_hkd"] == pytest.approx(821917.81, abs=0.05)
    assert res["break_even_drop_pct"] == pytest.approx(8.22, abs=0.01)
    assert res["break_even_target_price_hkd"] == pytest.approx(35.02, abs=0.02)


def test_sfc_reporting_threshold_binding_rule() -> None:
    # 03317.HK: 3.308289e8 * 0.0002 * 48.98 = 3,240,799.90 HKD (< 30M -> 0.02% binds)
    small = calc_sfc_reporting_threshold(3.308289, 48.98, position_hkd=5_000_000.0)
    assert small["binding_rule"] == "0.02% 已發行股份"
    assert small["effective_hkd"] == pytest.approx(3240799.90, abs=10.0)
    assert small["position_exceeds_threshold"] is True

    # 02513.HK: 4.875872e8 * 0.0002 * 453.00 = 44,175,400.32 HKD (> 30M -> 30M HKD cap binds)
    large = calc_sfc_reporting_threshold(4.875872, 453.00, position_hkd=20_000_000.0)
    assert large["binding_rule"] == "3,000 萬港元上限"
    assert large["effective_hkd"] == pytest.approx(30_000_000.0)
    assert large["position_exceeds_threshold"] is False
