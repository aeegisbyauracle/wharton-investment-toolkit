import numpy as np
import pandas as pd
import pytest
from scipy import stats

from src import advanced_risk as ar
from src.risk_metrics import metrics


def test_cornish_fisher_reduces_to_gaussian_for_normal_moments():
    cf = ar.cornish_fisher_var(0.001, 0.01, 0.0, 0.0, 0.95)
    assert cf == pytest.approx(-(0.001 + stats.norm.ppf(0.05) * 0.01))


def test_cornish_fisher_exceeds_gaussian_for_fat_tails():
    r = pd.Series(stats.t.rvs(df=3, size=5000, random_state=1) * 0.01)
    d = ar.tail_diagnostics(r, confidence=0.99)
    assert d["excess_kurtosis"] > 1
    assert d["cornish_fisher_var"] > d["gaussian_var"]


def test_tail_diagnostics_short_series_is_none():
    d = ar.tail_diagnostics(pd.Series([0.01, -0.01] * 10), min_observations=60)
    assert d["cornish_fisher_var"] is None and d["observations"] == 20


def test_calmar_hand_check():
    assert ar.calmar_ratio(0.10, -0.25) == pytest.approx(0.4)
    assert ar.calmar_ratio(0.10, 0.0) is None


def test_metrics_exposes_calmar_and_tail_fields():
    idx = pd.bdate_range("2020-01-01", periods=600)
    rng = np.random.default_rng(0)
    prices = pd.Series(100 * np.cumprod(1 + rng.normal(0.0004, 0.01, 600)), index=idx)
    m = metrics(prices)
    years = (idx[-1] - idx[0]).days / 365.25
    cagr = (prices.iloc[-1] / prices.iloc[0]) ** (1 / years) - 1
    assert m["calmar"] == pytest.approx(cagr / abs(m["max_drawdown"]))
    assert m["skewness"] is not None and m["cornish_fisher_var"] is not None


def _simulate_garch(n, omega, alpha, beta, seed=3):
    rng = np.random.default_rng(seed)
    z = rng.standard_normal(n)
    s2, out = omega / (1 - alpha - beta), np.empty(n)
    for t in range(n):
        out[t] = np.sqrt(s2) * z[t]
        s2 = omega + alpha * out[t] ** 2 + beta * s2
    return out


def test_garch_recovers_persistence_and_forecast_reverts_to_long_run():
    r = pd.Series(_simulate_garch(6000, 0.05, 0.08, 0.90) / 100)  # percent -> decimal
    g = ar.fit_garch11(r, horizon_days=5000)
    assert g["converged"]
    assert g["persistence"] == pytest.approx(0.98, abs=0.03)
    assert g["forecast_vol"] == pytest.approx(g["long_run_vol"], rel=0.05)


def test_garch_short_series_skipped():
    g = ar.fit_garch11(pd.Series(np.random.default_rng(0).normal(0, 0.01, 100)))
    assert g["omega"] is None and g["trailing_vol"] is not None


COV = pd.DataFrame(
    [[0.04, 0.01, 0.0], [0.01, 0.03, 0.0], [0.0, 0.0, 0.0025]],
    index=["A", "B", "C"],
    columns=["A", "B", "C"],
)
MKT = np.array([0.4, 0.3, 0.3])


def test_implied_returns_round_trip_to_market_weights():
    pi = ar.implied_returns(COV, MKT, 2.5)
    w = np.linalg.solve(2.5 * COV.to_numpy(), pi)
    assert w == pytest.approx(MKT)


def test_bl_no_views_returns_prior():
    post, pi, table = ar.black_litterman(COV, MKT, [], 0.05, 2.5)
    assert post == pytest.approx(pi) and table.empty


def _view(conf, ret=0.20):
    return {"assets": {"A": 1.0}, "return": ret, "confidence": conf, "source": "t", "as_of": "x"}


def test_bl_confidence_interpolates_between_prior_and_view():
    _, pi, _ = ar.black_litterman(COV, MKT, [], 0.05, 2.5)
    hi, _, _ = ar.black_litterman(COV, MKT, [_view(1.0)], 0.05, 2.5)
    lo, _, _ = ar.black_litterman(COV, MKT, [_view(0.01)], 0.05, 2.5)
    assert hi[0] == pytest.approx(0.20, abs=1e-4)
    assert abs(lo[0] - pi[0]) < 0.1 * abs(0.20 - pi[0])
    assert pi[0] < lo[0] < hi[0]


def test_bl_relative_view_and_unknown_ticker_rejected():
    rel = {"assets": {"A": 1, "C": -1}, "return": 0.10, "confidence": 0.8, "source": "t", "as_of": "x"}
    post, pi, table = ar.black_litterman(COV, MKT, [rel], 0.05, 2.5)
    assert post[0] - post[2] > pi[0] - pi[2]
    assert len(table) == 1
    with pytest.raises(ValueError, match="outside the portfolio"):
        ar.black_litterman(COV, MKT, [{**rel, "assets": {"ZZZ": 1}}], 0.05, 2.5)


def test_config_view_requires_provenance(tmp_path):
    (tmp_path / "config").mkdir()
    (tmp_path / "config/advanced_risk.yaml").write_text(
        "black_litterman:\n  views:\n    - {assets: {A: 1}, return: 0.05, confidence: 0.5}\n"
    )
    with pytest.raises(ValueError, match="provenance"):
        ar.load_advanced_config(tmp_path)


PF = pd.DataFrame(
    {"ticker": ["A", "B", "C"], "weight": [0.3, 0.3, 0.4], "role": ["core", "core", "bond"]}
)
MU = np.array([0.08, 0.06, 0.03])


def _scenarios(n=300, seed=5):
    rng = np.random.default_rng(seed)
    x = rng.multivariate_normal([0.001, 0.0008, 0.0003], COV.to_numpy() / 52, size=n)
    return pd.DataFrame(x, columns=["A", "B", "C"])


def test_mean_cvar_frontier_respects_constraints_and_is_monotone():
    cons = ar.build_constraints(PF, 0.5, 0.1)
    f = ar.mean_cvar_frontier(_scenarios(), MU, PF, cons, 0.95, points=6)
    w = f[["A", "B", "C"]]
    assert w.sum(axis=1).to_numpy() == pytest.approx(1.0)
    assert (w >= 0).all().all() and (w <= 0.5 + 1e-9).all().all()
    core = w[["A", "B"]].sum(axis=1)
    assert core.between(0.5 - 1e-6, 0.7 + 1e-6).all()  # core sleeve 0.6 +/- 0.1
    assert f.cvar_weekly.is_monotonic_increasing and f.expected_return.is_monotonic_increasing


def test_mean_cvar_matches_empirical_cvar_of_returned_weights():
    r = _scenarios()
    cons = ar.build_constraints(PF, 0.6, 0.2)
    f = ar.mean_cvar_frontier(r, MU, PF, cons, 0.95, points=3)
    row = f.iloc[0]
    emp = ar.evaluate_portfolio(r, row[["A", "B", "C"]].astype(float), MU, 0.95)
    assert emp["cvar_weekly"] == pytest.approx(row.cvar_weekly, rel=0.05)


def test_infeasible_constraints_raise():
    cons = ar.build_constraints(PF, 0.2, 0.0)  # three assets capped at 0.2 cannot reach 1
    with pytest.raises(ValueError, match="infeasible"):
        ar.mean_cvar_frontier(_scenarios(), MU, PF, cons, 0.95, points=3)


def test_michaud_frontier_feasible_deterministic():
    cons = ar.build_constraints(PF, 0.6, 0.2)
    a, n = ar.michaud_frontier(MU, COV, 156, PF, cons, resamples=20, points=4, seed=1)
    b, _ = ar.michaud_frontier(MU, COV, 156, PF, cons, resamples=20, points=4, seed=1)
    pd.testing.assert_frame_equal(a, b)
    w = a[["A", "B", "C"]]
    assert n > 0 and w.sum(axis=1).to_numpy() == pytest.approx(1.0)
    assert (w >= -1e-9).all().all() and (w <= 0.6 + 1e-6).all().all()
    assert a.expected_return.is_monotonic_increasing
