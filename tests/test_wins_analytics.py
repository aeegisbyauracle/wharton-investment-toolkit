import io
import zipfile
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import pytest

from src import wins_analytics as wa

ROOT_STRATEGY = {
    "case": {
        "contributions": {2027: 300000, 2028: 150000},
        "valuation_year": 2033,
        "payment_start": 2033,
        "payment_count": 10,
        "annual_payment": 50000,
    },
    "model": {"reserve_yield": 0.04},
}


@dataclass
class Security:
    prices: pd.DataFrame
    facts: dict = field(default_factory=dict)


def price_frame(prices, start="2020-01-01"):
    dates = pd.bdate_range(start, periods=len(prices))
    return pd.DataFrame({"adjusted": prices}, index=dates)


# ---------------------------------------------------------------------------
# 1. parse_wins_export / current_weights / drift_and_trades
# ---------------------------------------------------------------------------


def test_parse_wins_export_requires_columns(tmp_path):
    bad = tmp_path / "holdings.csv"
    bad.write_text("ticker,qty\nVT,10\n")
    with pytest.raises(ValueError, match="holdings CSV needs columns"):
        wa.parse_wins_export(bad)


def test_parse_wins_export_round_trip(tmp_path):
    holdings = tmp_path / "holdings.csv"
    holdings.write_text("ticker,quantity,price\nVT,10,100\nvt,5,100\n")
    tx = tmp_path / "tx.csv"
    tx.write_text("date,ticker,action,quantity,price\n2026-01-01,VT,buy,10,100\n")
    h, t = wa.parse_wins_export(holdings, tx)
    assert h.ticker.tolist() == ["VT", "VT"]  # lower-cased ticker normalized
    assert t.action.tolist() == ["BUY"]


def test_current_weights_hand_check():
    holdings = pd.DataFrame({"ticker": ["A", "B"], "quantity": [10, 5], "price": [10.0, 20.0]})
    # market value: A=100, B=100 -> 50/50
    weights, total = wa.current_weights(holdings)
    assert total == pytest.approx(200.0)
    assert weights["A"] == pytest.approx(0.5)
    assert weights["B"] == pytest.approx(0.5)


def test_current_weights_sums_duplicate_lots():
    holdings = pd.DataFrame({"ticker": ["A", "A", "B"], "quantity": [5, 5, 10], "price": [10.0, 10.0, 10.0]})
    weights, total = wa.current_weights(holdings)
    assert total == pytest.approx(200.0)
    assert weights["A"] == pytest.approx(0.5)


def test_drift_and_trades_hand_check():
    current = pd.Series({"A": 0.6, "B": 0.4})
    target = pd.Series({"A": 0.5, "B": 0.5})
    trades = wa.drift_and_trades(current, target, portfolio_value=1000, drift_threshold=0.01)
    a = trades.set_index("ticker").loc["A"]
    b = trades.set_index("ticker").loc["B"]
    assert a.trade_value == pytest.approx(-100.0)
    assert a.action == "SELL"
    assert b.trade_value == pytest.approx(100.0)
    assert b.action == "BUY"


def test_drift_and_trades_hold_below_threshold():
    current = pd.Series({"A": 0.501, "B": 0.499})
    target = pd.Series({"A": 0.5, "B": 0.5})
    trades = wa.drift_and_trades(current, target, portfolio_value=1000, drift_threshold=0.01)
    assert (trades.action == "HOLD").all()


def test_drift_and_trades_new_ticker_not_currently_held():
    current = pd.Series({"A": 1.0})
    target = pd.Series({"A": 0.8, "B": 0.2})
    trades = wa.drift_and_trades(current, target, portfolio_value=1000, drift_threshold=0.01).set_index("ticker")
    assert trades.loc["B", "current_weight"] == 0.0
    assert trades.loc["B", "trade_value"] == pytest.approx(200.0)


# ---------------------------------------------------------------------------
# 2. Ledoit-Wolf shrinkage + Euler risk contributions
# ---------------------------------------------------------------------------


def test_ledoit_wolf_matches_naive_reference_formula():
    """Independent, unvectorized re-implementation of Ledoit & Wolf (2004)
    scaled-identity shrinkage; must match the vectorized source function."""
    rng = np.random.default_rng(7)
    r = pd.DataFrame(rng.normal(0, 0.01, size=(10, 3)), columns=["A", "B", "C"])
    x = r.to_numpy()
    t, n = x.shape
    xc = x - x.mean(axis=0)
    s = np.zeros((n, n))
    for i in range(t):
        s += np.outer(xc[i], xc[i])
    s /= t
    mu = np.trace(s) / n
    d2 = 0.0
    for i in range(n):
        for j in range(n):
            target = mu if i == j else 0.0
            d2 += (s[i, j] - target) ** 2
    b2_sum = 0.0
    for k in range(t):
        outer = np.outer(xc[k], xc[k])
        for i in range(n):
            for j in range(n):
                b2_sum += (outer[i, j] - s[i, j]) ** 2
    b2 = min(b2_sum / t**2, d2)
    delta = 0.0 if d2 == 0 else b2 / d2
    expected = delta * mu * np.eye(n) + (1 - delta) * s

    shrunk, delta_out, mu_out = wa.ledoit_wolf_shrinkage(r)
    np.testing.assert_allclose(shrunk.to_numpy(), expected, atol=1e-12)
    assert delta_out == pytest.approx(delta)
    assert mu_out == pytest.approx(mu)


def test_ledoit_wolf_shrinkage_is_valid_covariance():
    rng = np.random.default_rng(3)
    r = pd.DataFrame(rng.normal(0, 0.02, size=(50, 4)), columns=list("ABCD"))
    shrunk, delta, _ = wa.ledoit_wolf_shrinkage(r)
    assert 0.0 <= delta <= 1.0
    np.testing.assert_allclose(shrunk.to_numpy(), shrunk.to_numpy().T)  # symmetric
    eigenvalues = np.linalg.eigvalsh(shrunk.to_numpy())
    assert (eigenvalues >= -1e-10).all()  # positive semi-definite


def test_euler_risk_contributions_sum_to_portfolio_vol():
    # Two uncorrelated assets, weekly vol 0.02 and 0.01, weights 0.5/0.5.
    cov = pd.DataFrame([[0.02**2, 0], [0, 0.01**2]], index=["A", "B"], columns=["A", "B"])
    weights = pd.Series({"A": 0.5, "B": 0.5})
    result, vol = wa.euler_risk_contributions(weights, cov, periods_per_year=1)
    expected_vol = np.sqrt(0.5**2 * 0.02**2 + 0.5**2 * 0.01**2)
    assert vol == pytest.approx(expected_vol)
    assert result.risk_contribution.sum() == pytest.approx(vol)
    # A has twice B's vol and equal weight, so A must drive more of the risk.
    by_ticker = result.set_index("ticker")
    assert by_ticker.loc["A", "risk_contribution"] > by_ticker.loc["B", "risk_contribution"]


# ---------------------------------------------------------------------------
# 3. Fama-French parsing + factor regression
# ---------------------------------------------------------------------------


def test_parse_french_monthly_csv_stops_at_annual_section():
    text = (
        "some header text\n"
        "this file was produced ...\n"
        ",Mkt-RF,SMB,HML\n"
        "202401,1.00,0.50,-0.20\n"
        "202402,-2.00,0.10,0.30\n"
        "\n"
        "  Annual Factors: January-December\n"
        "1927,5.00,1.00,2.00\n"
    )
    df = wa._parse_french_monthly_csv(text, ["mkt_rf", "smb", "hml"])
    assert list(df.index.astype(str)) == ["2024-01", "2024-02"]
    assert df.loc[pd.Period("2024-01", "M"), "mkt_rf"] == pytest.approx(0.01)
    assert df.loc[pd.Period("2024-02", "M"), "hml"] == pytest.approx(0.003)


def _zip_csv(text, inner_name="data.csv"):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(inner_name, text)
    return buf.getvalue()


def test_fetch_fama_french_factors_downloads_once_and_caches(tmp_path, monkeypatch):
    five_text = "header\n202401,1.00,0.10,0.20,0.30,0.40,0.05\n202402,2.00,0.20,0.30,0.40,0.50,0.06\n\nAnnual\n"
    mom_text = "header\n202401,0.70\n202402,-0.50\n\nAnnual\n"
    bodies = {
        "https://example.test/five.zip": _zip_csv(five_text),
        "https://example.test/mom.zip": _zip_csv(mom_text),
    }
    calls = []

    class FakeResponse:
        def __init__(self, data):
            self.data = data

        def read(self):
            return self.data

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_urlopen(url, timeout=30):
        calls.append(url)
        return FakeResponse(bodies[url])

    monkeypatch.setattr(wa.urllib.request, "urlopen", fake_urlopen)

    out = wa.fetch_fama_french_factors(
        tmp_path, "https://example.test/five.zip", "https://example.test/mom.zip", cache_hours=24
    )
    assert list(out.columns) == ["mkt_rf", "smb", "hml", "rmw", "cma", "rf", "mom"]
    assert out.loc[pd.Period("2024-01", "M"), "mom"] == pytest.approx(0.007)
    assert len(calls) == 2

    # Second call within cache_hours must not hit the network again.
    wa.fetch_fama_french_factors(
        tmp_path, "https://example.test/five.zip", "https://example.test/mom.zip", cache_hours=24
    )
    assert len(calls) == 2


def test_factor_regression_recovers_exact_linear_combination():
    periods = pd.period_range("2020-01", periods=30, freq="M")
    rng = np.random.default_rng(0)
    factors = pd.DataFrame(
        {
            "mkt_rf": rng.normal(0, 0.03, 30),
            "smb": rng.normal(0, 0.02, 30),
            "hml": rng.normal(0, 0.02, 30),
            "rmw": rng.normal(0, 0.02, 30),
            "cma": rng.normal(0, 0.02, 30),
            "rf": np.full(30, 0.001),
            "mom": rng.normal(0, 0.02, 30),
        },
        index=periods,
    )
    true_alpha, true_betas = 0.002, {"mkt_rf": 1.1, "smb": 0.3, "hml": -0.2, "rmw": 0.0, "cma": 0.0, "mom": 0.5}
    excess = sum(true_betas[k] * factors[k] for k in true_betas)
    portfolio = factors["rf"] + true_alpha + excess  # exact, no noise

    result = wa.factor_regression(portfolio, factors, min_observations=24)
    assert result["alpha_monthly"] == pytest.approx(true_alpha, abs=1e-9)
    for k, v in true_betas.items():
        assert result["betas"][k] == pytest.approx(v, abs=1e-9)
    assert result["r_squared"] == pytest.approx(1.0, abs=1e-9)
    assert any("mkt_rf" in t for t in result["material_tilts"])


def test_factor_regression_requires_minimum_observations():
    periods = pd.period_range("2020-01", periods=5, freq="M")
    factors = pd.DataFrame(
        {k: np.zeros(5) for k in ["mkt_rf", "smb", "hml", "rmw", "cma", "rf", "mom"]}, index=periods
    )
    portfolio = pd.Series(np.zeros(5), index=periods)
    with pytest.raises(ValueError, match="need 24"):
        wa.factor_regression(portfolio, factors, min_observations=24)


# ---------------------------------------------------------------------------
# 4. Bond sleeve vs reserve ladder duration
# ---------------------------------------------------------------------------


def test_liability_duration_single_payment_equals_years_from_valuation():
    # One payment at the valuation year itself: Macaulay duration must be exactly 0.
    s = {
        "case": {
            "contributions": {2027: 1},
            "valuation_year": 2033,
            "payment_start": 2033,
            "payment_count": 1,
            "annual_payment": 50000,
        },
        "model": {"reserve_yield": 0.04},
    }
    assert wa.liability_duration(s) == pytest.approx(0.0)


def test_liability_duration_matches_full_ladder_hand_check():
    # Reuse reserve_schedule directly and hand-recompute the PV-weighted average year.
    from src.reserve_model import reserve_schedule

    schedule = reserve_schedule(0.04, 50000, 10, 2033)
    expected = (schedule.years_from_valuation * schedule.present_value).sum() / schedule.present_value.sum()
    assert wa.liability_duration(ROOT_STRATEGY) == pytest.approx(expected)


def test_bond_sleeve_profile_with_verified_duration():
    holdings = pd.DataFrame({"ticker": ["GOVT", "VT"], "quantity": [100, 10], "price": [25.0, 100.0]})
    data = {"GOVT": Security(price_frame([25.0] * 60), facts={"effective_duration": 5.69})}
    result = wa.bond_sleeve_profile(holdings, ["GOVT"], data, ROOT_STRATEGY)
    assert result["bond_sleeve_value"] == pytest.approx(2500.0)
    assert result["weighted_duration"] == pytest.approx(5.69)
    assert result["missing_duration_tickers"] == []
    assert result["duration_gap"] == pytest.approx(5.69 - wa.liability_duration(ROOT_STRATEGY))


def test_bond_sleeve_profile_reports_missing_duration_explicitly():
    holdings = pd.DataFrame({"ticker": ["GOVT"], "quantity": [100], "price": [25.0]})
    data = {"GOVT": Security(price_frame([25.0] * 60), facts={})}
    result = wa.bond_sleeve_profile(holdings, ["GOVT"], data, ROOT_STRATEGY)
    assert result["weighted_duration"] is None
    assert result["missing_duration_tickers"] == ["GOVT"]
    assert "UNAVAILABLE" in result["interpretation"]


# ---------------------------------------------------------------------------
# 5. Strategic role notes
# ---------------------------------------------------------------------------


def test_strategic_role_notes_tags_bond_trades_as_reserve():
    trades = pd.DataFrame(
        [
            {"ticker": "GOVT", "current_weight": 0.5, "target_weight": 0.4, "drift": -0.1, "trade_value": -1000.0, "action": "SELL"},
            {"ticker": "VT", "current_weight": 0.5, "target_weight": 0.5, "drift": 0.0, "trade_value": 0.0, "action": "HOLD"},
        ]
    )
    risk = pd.DataFrame({"ticker": ["GOVT", "VT"], "pct_of_risk": [0.1, 0.9]})
    notes = wa.strategic_role_notes(trades, risk, bond_tickers=["GOVT"])
    assert len(notes) == 1  # HOLD rows are skipped
    assert notes.iloc[0].strategic_role == "reserve"
    assert "DRAFT" in notes.iloc[0].note


def test_strategic_role_notes_tags_high_risk_sell_as_risk_control():
    trades = pd.DataFrame(
        [{"ticker": "VT", "current_weight": 0.6, "target_weight": 0.4, "drift": -0.2, "trade_value": -2000.0, "action": "SELL"}]
    )
    risk = pd.DataFrame({"ticker": ["VT", "VOO"], "pct_of_risk": [0.9, 0.1]})
    notes = wa.strategic_role_notes(trades, risk, bond_tickers=[])
    assert notes.iloc[0].strategic_role == "risk control"
