from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import pytest

from src.walk_forward import make_folds, min_variance_weights, refit_walk_forward, simulate


@dataclass
class Security:
    prices: pd.DataFrame
    facts: dict = field(default_factory=dict)


def frame(prices):
    dates = pd.bdate_range("2020-01-01", periods=len(prices))
    return pd.DataFrame({"adjusted": prices}, index=dates)


def test_weights_must_sum_to_one():
    data = {"A": Security(frame([100.0] * 70)), "B": Security(frame([100.0] * 70))}
    with pytest.raises(ValueError, match="sum to 1"):
        simulate(data, {"A": 0.6, "B": 0.6}, risk_free=0.03, min_observations=60)


def test_insufficient_observations():
    data = {"A": Security(frame([100.0] * 10)), "B": Security(frame([100.0] * 10))}
    with pytest.raises(ValueError, match="need 60"):
        simulate(data, {"A": 0.5, "B": 0.5}, risk_free=0.03, min_observations=60)


def test_single_asset_rebalancing_is_a_no_op():
    rng = np.random.default_rng(1)
    prices = 100 * np.cumprod(1 + rng.normal(0.0004, 0.01, 90))
    data = {"A": Security(frame(prices))}
    result = simulate(data, {"A": 1.0}, risk_free=0.03, rebalance="M", min_observations=60)
    equity = result["equity_curve"]
    assert equity["rebalanced"].equals(equity["buy_and_hold"])


def test_no_rebalance_boundary_matches_buy_and_hold():
    rng = np.random.default_rng(2)
    a = 100 * np.cumprod(1 + rng.normal(0.0008, 0.01, 65))
    b = 100 * np.cumprod(1 + rng.normal(-0.0002, 0.008, 65))
    data = {"A": Security(frame(a)), "B": Security(frame(b))}
    # Annual rebalance, window entirely within one calendar year: no rebalance dates.
    result = simulate(data, {"A": 0.5, "B": 0.5}, risk_free=0.03, rebalance="Y", min_observations=60)
    assert result["rebalance_dates"] == []
    equity = result["equity_curve"]
    assert equity["rebalanced"].equals(equity["buy_and_hold"])


def test_rebalance_resets_to_target_weights_and_diverges_from_buy_and_hold():
    dates = pd.bdate_range("2020-01-01", periods=45)
    a = np.full(45, 100.0)
    b = np.full(45, 100.0)
    a[1:] = 100 * 1.01 ** np.arange(1, 45)  # A drifts steadily up
    b[25:] *= 0.7  # B drops sharply partway through, after the monthly rebalance
    prices = pd.DataFrame({"A": a, "B": b}, index=dates)
    data = {
        "A": Security(pd.DataFrame({"adjusted": prices["A"]}, index=dates)),
        "B": Security(pd.DataFrame({"adjusted": prices["B"]}, index=dates)),
    }
    result = simulate(data, {"A": 0.5, "B": 0.5}, risk_free=0.03, rebalance="M", min_observations=30)
    assert result["rebalance_dates"]

    rebalance_date = pd.Timestamp(result["rebalance_dates"][0])
    idx = prices.index.get_loc(rebalance_date)
    # Right after a reset, weights are exactly target, so the next day's realized
    # return must equal the target-weighted average of that day's raw asset returns.
    next_return = prices.iloc[idx + 1] / prices.iloc[idx] - 1
    expected = 0.5 * next_return["A"] + 0.5 * next_return["B"]
    equity = result["equity_curve"]
    actual = equity["rebalanced"].iloc[idx + 1] / equity["rebalanced"].iloc[idx] - 1
    assert actual == pytest.approx(expected)

    # Buy-and-hold never resets, so A's steady climb lets it dominate the drop in B.
    assert result["summary"]["rebalanced"]["final_value"] != pytest.approx(
        result["summary"]["buy_and_hold"]["final_value"]
    )


def test_min_variance_prefers_the_lower_volatility_asset():
    rng = np.random.default_rng(5)
    dates = pd.bdate_range("2020-01-01", periods=300)
    returns = pd.DataFrame(
        {"LOW": rng.normal(0, 0.002, 300), "HIGH": rng.normal(0, 0.02, 300)}, index=dates
    )
    w = min_variance_weights(returns)
    assert w.sum() == pytest.approx(1)
    assert ((w >= -1e-9) & (w <= 1 + 1e-9)).all()
    cov = returns.cov().to_numpy()
    equal_variance = float(np.full(2, 0.5) @ cov @ np.full(2, 0.5))
    chosen_variance = float(w.to_numpy() @ cov @ w.to_numpy())
    # The optimum can never be worse than the equal-weight portfolio.
    assert chosen_variance <= equal_variance + 1e-12
    assert w["LOW"] > w["HIGH"]


def test_make_folds_formation_strictly_precedes_test_and_tiles_forward():
    idx = pd.bdate_range("2020-01-01", "2026-01-01")
    folds = make_folds(idx, formation_years=2, test_months=6)
    assert len(folds) >= 2
    for fs, fe, ts, te in folds:
        assert fs < fe < ts <= te
        assert fe == ts - pd.Timedelta(days=1)  # no gap, no overlap with test start
    for (_, _, _, prev_test_end), (_, _, next_test_start, _) in zip(folds[:-1], folds[1:], strict=True):
        assert next_test_start > prev_test_end  # test windows never overlap


def test_refit_walk_forward_requires_enough_formation_history():
    dates = pd.bdate_range("2020-01-01", periods=250)  # under a year, needs 2
    data = {
        "A": Security(pd.DataFrame({"adjusted": [100.0] * 250}, index=dates)),
        "B": Security(pd.DataFrame({"adjusted": [100.0] * 250}, index=dates)),
    }
    with pytest.raises(ValueError, match="Insufficient history"):
        refit_walk_forward(data, ["A", "B"], risk_free=0.03, formation_years=2, test_months=6)


def test_refit_walk_forward_rolls_folds_and_compounds_equity():
    rng = np.random.default_rng(7)
    dates = pd.bdate_range("2019-01-01", periods=1300)  # ~5 years
    low = 100 * np.cumprod(1 + rng.normal(0.0001, 0.002, len(dates)))
    high = 100 * np.cumprod(1 + rng.normal(0.0003, 0.02, len(dates)))
    data = {
        "LOW": Security(pd.DataFrame({"adjusted": low}, index=dates)),
        "HIGH": Security(pd.DataFrame({"adjusted": high}, index=dates)),
    }
    result = refit_walk_forward(
        data, ["LOW", "HIGH"], risk_free=0.03, formation_years=2, test_months=6, start_value=10000.0
    )
    folds = result["folds"]
    assert len(folds) >= 3
    for fold in folds:
        # No lookahead: formation strictly ends before the test window it feeds.
        assert pd.Timestamp(fold["formation_end"]) < pd.Timestamp(fold["test_start"])
    # Capital compounds: each fold's start_value is the prior fold's final_value.
    for prev, nxt in zip(folds[:-1], folds[1:], strict=True):
        assert nxt["start_value"] == pytest.approx(prev["final_value"])
    assert result["equity_curve"].iloc[-1] == pytest.approx(folds[-1]["final_value"])
    assert len(result["weight_turnover"]) == len(folds) - 1
