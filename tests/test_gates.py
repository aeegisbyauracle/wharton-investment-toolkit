from pathlib import Path

import pytest

from src.gates import etf_gates, load_gates, wins_check

ROOT = Path(__file__).resolve().parents[1]
CFG = load_gates(ROOT)
GOOD = {
    "ticker": "VT",
    "asset_class": "equity",
    "expense_ratio": 0.0006,
    "aum": 5e10,
    "history_years": 12,
    "top10_concentration": 0.2,
    "as_of": "2026-10-10",
}


def status(res, gate):
    return next(g["status"] for g in res["gates"] if g["gate"] == gate)


def test_good_etf_passes():
    assert etf_gates(GOOD, CFG)["overall"] == "PASS"


@pytest.mark.parametrize(
    "field,value",
    [
        ("top10_concentration", 0.45),  # must be strictly below 45%
        ("expense_ratio", 0.00251),
        ("aum", 99_999_999),
        ("history_years", 4.9),
    ],
)
def test_boundaries_fail(field, value):
    res = etf_gates({**GOOD, field: value}, CFG)
    assert status(res, field) == "FAIL" and res["overall"] == "FAIL"


def test_boundaries_inclusive_where_specified():
    res = etf_gates(
        {
            **GOOD,
            "expense_ratio": 0.0025,
            "aum": 100_000_000,
            "history_years": 5,
            "top10_concentration": 0.4499,
        },
        CFG,
    )
    assert res["overall"] == "PASS"


def test_history_exempt_for_treasury_target_maturity_and_bonds():
    young = {**GOOD, "history_years": 1.0}
    ibond = {**young, "asset_class": "bond", "subtype": "treasury_target_maturity"}
    assert status(etf_gates(ibond, CFG), "history_years") == "NOT_APPLICABLE"
    bond = {**young, "asset_class": "bond"}
    assert status(etf_gates(bond, CFG), "history_years") == "NOT_APPLICABLE"
    assert status(etf_gates(young, CFG), "history_years") == "FAIL"


def test_missing_metric_is_unknown_not_pass():
    res = etf_gates({k: v for k, v in GOOD.items() if k != "aum"}, CFG)
    assert status(res, "aum") == "UNKNOWN" and res["overall"] == "INCOMPLETE"


ORDER = {
    "ticker": "AAPL",
    "shares": 100,
    "price": 200.0,
    "daily_volume": 5e7,
    "security_type": "common_stock",
    "currency": "USD",
}


def test_wins_pass_and_fx_flag():
    assert wins_check(ORDER, CFG)["overall"] == "PASS"
    assert not wins_check(ORDER, CFG)["fx_exposure_flag"]
    assert wins_check({**ORDER, "currency": "EUR"}, CFG)["fx_exposure_flag"]
    assert wins_check({**ORDER, "foreign_weight": 0.5}, CFG)["fx_exposure_flag"]


def test_wins_failures():
    assert wins_check({**ORDER, "price": 4.99}, CFG)["overall"] == "FAIL"
    assert wins_check({**ORDER, "shares": 2.0001 * 5e7}, CFG)["overall"] == "FAIL"
    assert wins_check({**ORDER, "security_type": "option"}, CFG)["overall"] == "FAIL"


def test_trade_counter_boundary():
    assert wins_check(ORDER, CFG, trades_so_far=199)["overall"] == "PASS"  # 200th allowed
    assert wins_check(ORDER, CFG, trades_so_far=200)["overall"] == "FAIL"  # 201st blocked
