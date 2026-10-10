from copy import deepcopy
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import config
from src.data_provider import DemoProvider
from src.monte_carlo import pledge, simulate
from src.portfolio_analysis import aligned_returns, analyze, overlap, portfolio_stats
from src.reserve_model import break_even, buckets, future_value, reserve_schedule
from src.risk_metrics import allocation, annual_return, drawdown, metrics, returns
from src.technicals import bollinger, rsi

ROOT = Path(__file__).resolve().parents[1]


def series(values):
    return pd.Series(values, index=pd.bdate_range("2020-01-01", periods=len(values)), dtype=float)


def test_returns_drawdown():
    p = series([100, 120, 90, 108])
    np.testing.assert_allclose(returns(p), [0.2, -0.25, 0.2])
    assert drawdown(p) == pytest.approx(-0.25)


def test_risk_formulas():
    r = np.array([0.01, -0.03, 0.02, -0.01, 0.04, -0.04, 0.005, -0.02])
    p = series(np.r_[100, 100 * np.cumprod(1 + r)])
    m = metrics(p, p, 0, 0.75, min_observations=2)
    vol = np.std(r, ddof=1) * np.sqrt(252)
    downside = np.sqrt(np.mean(np.minimum(r, 0) ** 2)) * np.sqrt(252)
    assert m["volatility"] == pytest.approx(vol)
    assert m["downside_deviation"] == pytest.approx(downside)
    assert m["sharpe"] == pytest.approx(r.mean() * 252 / vol)
    assert m["sortino"] == pytest.approx(r.mean() * 252 / downside)
    assert m["beta"] == pytest.approx(1)
    cutoff = np.quantile(r, 0.25)
    assert m["var"] == pytest.approx(-cutoff)
    assert m["cvar"] == pytest.approx(-r[r <= cutoff].mean())


def test_short_and_flat_histories():
    assert metrics(series([100, 101]))["volatility"] is None
    m = metrics(series([100] * 100), risk_free=0)
    assert m["sharpe"] is None and m["sortino"] is None
    assert rsi(series([100] * 30)) == 50
    assert annual_return(series([100, 101]), 1) is None


def test_calendar_return():
    p = pd.Series([100.0, 121.0], index=pd.to_datetime(["2020-01-01", "2022-01-01"]))
    assert annual_return(p, 2) == pytest.approx(1.21 ** (365.25 / 731) - 1)


def test_rsi_wilder_published_style_sequence():
    p = series(
        [
            44.34,
            44.09,
            44.15,
            43.61,
            44.33,
            44.83,
            45.10,
            45.42,
            45.84,
            46.08,
            45.89,
            46.03,
            45.61,
            46.28,
            46.28,
        ]
    )
    assert rsi(p) == pytest.approx(70.464135, rel=1e-6)
    assert rsi(series(range(1, 30))) == 100
    assert rsi(series(range(30, 0, -1))) == 0
    assert rsi(series([1, 2, 3])) is None


def test_bollinger():
    b = bollinger(series(range(1, 21)))
    assert b["bollinger_middle"] == 10.5
    assert b["bollinger_upper"] == pytest.approx(10.5 + 2 * np.std(np.arange(1, 21)))
    assert b["bollinger_lower"] == pytest.approx(10.5 - 2 * np.std(np.arange(1, 21)))


@pytest.mark.parametrize("rate", [0, 0.03, 0.04, 0.05])
def test_annuity_due_and_annual_payment_timing(rate):
    schedule = reserve_schedule(rate)
    expected = sum(50000 / (1 + rate) ** k for k in range(10))
    assert schedule.present_value.sum() == pytest.approx(expected)
    assert schedule.iloc[0].present_value == 50000
    assert schedule.year.tolist() == list(range(2033, 2043))
    balance = expected
    for k in range(10):
        balance -= 50000
        if k < 9:
            balance *= 1 + rate
    assert balance == pytest.approx(0, abs=1e-8)


def test_zero_yield_pv_and_ladder():
    assert reserve_schedule(0).present_value.sum() == 500000
    assert reserve_schedule(0.04, spot_yields=[0.03] * 10).present_value.sum() == pytest.approx(
        reserve_schedule(0.03).present_value.sum()
    )
    with pytest.raises(ValueError):
        reserve_schedule(0.04, spot_yields=[0.04])


def test_future_value_break_even():
    c = {2027: 300000, 2028: 150000}
    assert future_value(0, c, 2033) == 450000
    assert future_value(0.05, c, 2033) == pytest.approx(300000 * 1.05**6 + 150000 * 1.05**5)
    target = reserve_schedule(0.04).present_value.sum()
    assert future_value(break_even(target, c, 2033), c, 2033) == pytest.approx(target)
    assert break_even(450000, c, 2033) == pytest.approx(0, abs=1e-10)


def test_buckets_no_double_count():
    b = buckets(np.array([400000, 440000, 500000]), 420000, 50000)
    np.testing.assert_equal(b["reserve_shortfall"], [20000, 0, 0])
    np.testing.assert_equal(b["cushion_shortfall"], [50000, 30000, 0])
    np.testing.assert_equal(b["facility"], [0, 0, 30000])


def test_allocation_covariance():
    a = allocation(0.6, 0.08, 0.04, 0.16, 0.06, 0.2, 0.035)
    assert a["expected_return"] == pytest.approx(0.064)
    assert a["volatility"] == pytest.approx(
        np.sqrt(0.6**2 * 0.16**2 + 0.4**2 * 0.06**2 + 2 * 0.6 * 0.4 * 0.2 * 0.16 * 0.06)
    )


def test_portfolio_component_contributions_add_to_vol():
    rng = np.random.default_rng(8)
    r = pd.DataFrame(rng.normal(0, 0.01, (100, 2)), columns=["A", "B"])
    result = portfolio_stats(r, {"A": 0.6, "B": 0.4}, 0.03)
    assert sum(result["component_volatility"].values()) == pytest.approx(result["volatility"])
    assert result["volatility"] == pytest.approx((r @ np.array([0.6, 0.4])).std() * np.sqrt(252))


def test_monte_carlo_reproducibility_and_timing():
    s, _ = config.load(ROOT)
    a, paths = simulate(s, 2000, 42)
    b, other = simulate(s, 2000, 42)
    pd.testing.assert_frame_equal(a, b)
    pd.testing.assert_frame_equal(paths["glide"], other["glide"])
    c, _ = simulate(s, 2000, 43)
    assert not a.equals(c)
    s = deepcopy(s)
    s["model"].update(stock_return=0.05, bond_return=0.05, stock_volatility=0, bond_volatility=0)
    result, _ = simulate(s, 5, 1)
    expected = future_value(0.05, s["case"]["contributions"], 2033)
    np.testing.assert_allclose(result.portfolio_p50, expected)
    conditional, _ = simulate(s, 5, 1, start_year=2031, start_value=560000)
    np.testing.assert_allclose(conditional.portfolio_p50, 560000 * 1.05**2)


def test_pledge_reports_actual_interval_coverage():
    s, _ = config.load(ROOT)
    p = pledge(s, 560000, 4000, 12)
    assert (p.probability_within_range <= p.probability_at_least_lower).all()
    assert (p.lower <= p.upper).all()
    assert (p.probability_within_range < 0.8).all()


def test_candidate_already_owned_combines_weight():
    p = DemoProvider()
    data = {t: p.get(t) for t in ["VT", "GOVT"]}
    result = analyze(data, {"VT": 0.6, "GOVT": 0.4}, 0.035, "VT", 0.1)
    assert result["after"]["weights"]["VT"] == pytest.approx(0.64)
    assert sum(result["after"]["weights"].values()) == pytest.approx(1)


def test_partial_overlap_labeled():
    p = DemoProvider()
    result = overlap(p.get("VT"), p.get("ACWI"))
    assert result["overlap"] == pytest.approx(0.3)
    assert "LOWER BOUND" in result["status"]


def test_missing_day_not_multiday_return():
    p = DemoProvider()
    a = p.get("VT")
    b = p.get("GOVT")
    missing = b.prices.index[100]
    next_day = b.prices.index[101]
    b.prices = b.prices.drop(missing)
    r = aligned_returns({"VT": a, "GOVT": b})
    assert missing not in r.index and next_day not in r.index


def test_lognormal_support_and_moments():
    from src.monte_carlo import asset_draws

    s, _ = config.load(ROOT)
    m = deepcopy(s["model"])
    m["distribution"] = "lognormal"
    draws = asset_draws(m, 100000, 1, 42)[:, 0, :]
    assert (draws > -1).all()
    np.testing.assert_allclose(draws.mean(axis=0), [0.08, 0.04], atol=0.002)
    np.testing.assert_allclose(draws.std(axis=0), [0.16, 0.06], atol=0.002)
    assert np.corrcoef(draws.T)[0, 1] == pytest.approx(0.2, abs=0.015)
