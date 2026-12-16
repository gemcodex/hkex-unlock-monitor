from __future__ import annotations

import math
from typing import Any

CURRENCY_LABELS: dict[str, str] = {
    "HKD": "港元",
    "RMB": "人民幣",
    "CNY": "人民幣",
    "USD": "美元",
}


def convert_to_hkd(
    amount: float,
    currency: str,
    usd_hkd: float = 7.78,
    rmb_hkd: float = 1.09,
) -> float:
    curr = (currency or "HKD").strip().upper()
    if curr in ("HKD", "港元"):
        return amount
    if curr in ("USD", "美元"):
        return amount * usd_hkd
    if curr in ("RMB", "CNY", "人民幣"):
        return amount * rmb_hkd
    raise ValueError(f"不支援的貨幣代碼：{currency}")


def calc_pre_ipo_metrics(
    cost_orig: float | None,
    currency: str,
    ipo_price_hkd: float,
    latest_price_hkd: float,
    usd_hkd: float = 7.78,
    rmb_hkd: float = 1.09,
) -> dict[str, Any]:
    curr = (currency or "HKD").strip().upper()
    curr_label = CURRENCY_LABELS.get(curr, curr)
    if cost_orig is None or cost_orig <= 0:
        return {
            "currency": curr,
            "currency_label": curr_label,
            "cost_orig": cost_orig,
            "hkd_cost": None,
            "discount_to_ipo_pct": None,
            "paper_gain_multiple": None,
            "net_gain_pct": None,
        }

    hkd_cost = convert_to_hkd(cost_orig, curr, usd_hkd=usd_hkd, rmb_hkd=rmb_hkd)
    discount_to_ipo_pct = (
        (1.0 - hkd_cost / ipo_price_hkd) * 100.0 if ipo_price_hkd > 0 else 0.0
    )
    paper_gain_multiple = latest_price_hkd / hkd_cost if hkd_cost > 0 else 0.0
    net_gain_pct = (paper_gain_multiple - 1.0) * 100.0

    return {
        "currency": curr,
        "currency_label": curr_label,
        "cost_orig": round(cost_orig, 4),
        "hkd_cost": round(hkd_cost, 2),
        "discount_to_ipo_pct": round(discount_to_ipo_pct, 2),
        "paper_gain_multiple": round(paper_gain_multiple, 2),
        "net_gain_pct": round(net_gain_pct, 2),
    }


def summarize_paper_gain_range(rounds_with_metrics: list[dict[str, Any]]) -> dict[str, Any]:
    multiples = [
        r["paper_gain_multiple"]
        for r in rounds_with_metrics
        if r.get("paper_gain_multiple") is not None
    ]
    if not multiples:
        return {
            "min_multiple": None,
            "max_multiple": None,
            "early_multiple": None,
            "latest_multiple": None,
            "range_label": "待補充輪次成本",
        }
    early = multiples[0]
    latest = multiples[-1]
    min_m = min(multiples)
    max_m = max(multiples)
    if abs(max_m - min_m) < 0.01:
        label = f"{max_m:.2f} 倍"
    else:
        label = f"{latest:.2f} 倍 至 {early:.2f} 倍"
    return {
        "min_multiple": round(min_m, 2),
        "max_multiple": round(max_m, 2),
        "early_multiple": round(early, 2),
        "latest_multiple": round(latest, 2),
        "range_label": label,
    }


def calc_carry_cost(
    position_hkd: float,
    borrow_rate_pct: float,
    holding_days: int,
    latest_price_hkd: float,
) -> dict[str, Any]:
    pos = max(0.0, float(position_hkd))
    rate = max(0.0, float(borrow_rate_pct))
    days = max(0, int(holding_days))
    price = max(0.0, float(latest_price_hkd))

    carry_cost_hkd = pos * (rate / 100.0) * (days / 365.0)
    break_even_drop_pct = (carry_cost_hkd / pos) * 100.0 if pos > 0 else 0.0
    break_even_target_price_hkd = price * max(0.0, 1.0 - break_even_drop_pct / 100.0)

    return {
        "position_hkd": round(pos, 2),
        "borrow_rate_pct": round(rate, 2),
        "holding_days": days,
        "carry_cost_hkd": round(carry_cost_hkd, 2),
        "break_even_drop_pct": round(break_even_drop_pct, 2),
        "break_even_target_price_hkd": round(break_even_target_price_hkd, 2),
    }


def calc_sfc_reporting_threshold(
    total_shares_100m: float,
    latest_price_hkd: float,
    position_hkd: float | None = None,
) -> dict[str, Any]:
    total_shares = max(0.0, float(total_shares_100m)) * 100_000_000.0
    price = max(0.0, float(latest_price_hkd))
    pct_threshold_shares = total_shares * 0.0002  # 0.02%
    pct_threshold_hkd = pct_threshold_shares * price
    cap_threshold_hkd = 30_000_000.0  # 3,000 萬港元

    effective_hkd = min(pct_threshold_hkd, cap_threshold_hkd) if price > 0 else cap_threshold_hkd
    effective_shares = math.ceil(effective_hkd / price) if price > 0 else 0
    binding_rule = (
        "0.02% 已發行股份" if pct_threshold_hkd <= cap_threshold_hkd else "3,000 萬港元上限"
    )
    exceeds = bool(position_hkd is not None and position_hkd >= effective_hkd)

    return {
        "pct_threshold_shares": int(round(pct_threshold_shares)),
        "pct_threshold_hkd": round(pct_threshold_hkd, 2),
        "cap_threshold_hkd": cap_threshold_hkd,
        "effective_hkd": round(effective_hkd, 2),
        "effective_hkd_10k": round(effective_hkd / 10_000.0, 2),
        "effective_shares": effective_shares,
        "effective_shares_10k": round(effective_shares / 10_000.0, 2),
        "binding_rule": binding_rule,
        "position_exceeds_threshold": exceeds,
    }
