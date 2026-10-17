import copy
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.gao_sim import (
    build_engine,
    compare_strategies,
    draw_scenarios,
    summarize,
    synthetic_history,
)
from src.liabilities import pv

ROOT = Path(__file__).resolve().parents[1]
ENG = build_engine(ROOT)
HIST = synthetic_history(ENG.sim)
N_YEARS = len(ENG.years) - 1  # 6 return years: 2027..2032


def flat_engine(rate, equity_weight=1.0):
    eng = build_engine(ROOT)
    eng.liab = copy.deepcopy(eng.liab)
    eng.liab["curve"]["maturities"], eng.liab["curve"]["rates"] = [1.0], [rate]
    eng.base = type(eng.base).from_config(eng.liab)
    eng._fwd = {}
    eng.weights = {y: equity_weight for y in eng.weights}
    return eng


def zero_scenario(n=3):
    return {
        "eq": np.zeros((n, N_YEARS)),
        "bd": np.zeros((n, N_YEARS)),
        "dlevel": np.zeros((n, N_YEARS + 1)),
        "dslope": np.zeros((n, N_YEARS + 1)),
    }


def test_history_has_as_of_and_fixed_seed():
    assert HIST.attrs["as_of"] and HIST.attrs["source"]
    pd.testing.assert_frame_equal(HIST, synthetic_history(ENG.sim))


def test_scenarios_deterministic_per_seed_and_shaped():
    a = draw_scenarios(HIST, ENG.sim, 50, 1, N_YEARS)
    b = draw_scenarios(HIST, ENG.sim, 50, 1, N_YEARS)
    c = draw_scenarios(HIST, ENG.sim, 50, 2, N_YEARS)
    assert all(np.array_equal(a[k], b[k]) for k in a)
    assert not np.array_equal(a["eq"], c["eq"])
    assert a["eq"].shape == (50, N_YEARS) and a["dlevel"].shape == (50, N_YEARS + 1)
    assert (a["dlevel"][:, 0] == 0).all() and (a["dslope"][:, 0] == 0).all()


def test_bootstrap_resamples_rows_jointly_preserving_correlation():
    rng = np.random.default_rng(0)
    eq = rng.normal(0.005, 0.04, 120)
    hist = pd.DataFrame({"equity": eq, "bond": -0.5 * eq, "dy10": 0.1 * eq})
    sc = draw_scenarios(hist, ENG.sim, 4000, 3, 1)
    # one-year (12 monthly) compounded returns stay strongly negatively correlated
    assert np.corrcoef(sc["eq"][:, 0], sc["bd"][:, 0])[0, 1] < -0.95
    assert np.corrcoef(sc["eq"][:, 0], sc["dlevel"][:, 1])[0, 1] > 0.95


def test_contribution_timing_grow_strategy():
    eng = flat_engine(0.04)
    sc = zero_scenario(1)
    sc["eq"][:, 0] = 0.10  # only 2027 earns a return
    out = eng.run_grow(sc)
    assert out["wealth"][0] == pytest.approx(300_000 * 1.10 + 150_000)  # 2028 money skips 2027
    expected_cost = pv(eng.sched, eng.base, 2033)
    assert out["cost"][0] == pytest.approx(expected_cost)
    assert out["surplus"][0] == pytest.approx(out["wealth"][0] - expected_cost)


def test_lock_ladder_buys_earliest_rungs_first_zero_rates():
    eng = flat_engine(0.0)
    out = eng.run_lock(zero_scenario(1))
    locked = out["locked"][0]
    # 300k in 2027 -> rungs 2033..2038; 150k in 2028 -> 2039..2041; 2042 rung unfunded
    assert np.allclose(locked[:9], 1.0) and locked[9] == pytest.approx(0.0)
    assert out["surplus"][0] == pytest.approx(-50_000)


def test_lock_and_grow_agree_when_nothing_moves_after_purchase():
    # zero rates, zero returns: reserve cost 500k either way; lock = grow when ladder incomplete
    eng = flat_engine(0.0)
    sc = zero_scenario(2)
    assert eng.run_lock(sc)["surplus"] == pytest.approx(eng.run_grow(sc)["surplus"])


def test_surplus_sign_and_funded_flag():
    eng = flat_engine(0.0)
    big = eng.run_grow({**zero_scenario(1), "eq": np.full((1, N_YEARS), 1.0)})
    assert big["surplus"][0] > 0
    row = summarize(np.array([100.0, -50.0, 25.0, -10.0]), ENG.sim, ENG.liab, "x", 2033)
    assert row["p_all_10_funded"] == 0.5
    assert row["expected_shortfall_unconditional"] == pytest.approx(15.0)  # (50+10)/4
    assert row["expected_shortfall_given_shortfall"] == pytest.approx(30.0)
    assert row["cvar_5pct_surplus"] == -50.0
    assert row["surplus_mean_2026usd_infl_0.025"] == pytest.approx(row["surplus_mean"] / 1.025**7)


def test_higher_2033_yields_lower_cost_and_raise_funding():
    eng = build_engine(ROOT)
    sc = zero_scenario(2)
    sc["dlevel"][1, -1] = 0.02
    cost = eng.run_grow(sc)["cost"]
    assert cost[1] < cost[0]
    sc["dlevel"][1, -1] = -1.0  # floored: cost is bounded by undiscounted face
    assert eng.run_grow(sc)["cost"][1] == pytest.approx(500_000)


def test_compare_is_reproducible_and_lock_has_less_shortfall_risk():
    a = compare_strategies(ENG, HIST, n=2000, seed=5)
    b = compare_strategies(ENG, HIST, n=2000, seed=5)
    pd.testing.assert_frame_equal(a["table"], b["table"])
    t = a["table"].set_index("strategy")
    assert set(t.index) == {"lock_early_treasury_ladder", "grow_then_buy_reserve_2033"}
    assert (t["expected_shortfall_unconditional"] >= 0).all()
    assert (t["as_of"] == ENG.sim["as_of"]).all()
    lock, grow = t.loc["lock_early_treasury_ladder"], t.loc["grow_then_buy_reserve_2033"]
    assert lock["p_all_10_funded"] >= grow["p_all_10_funded"]  # locked rungs remove 2033 curve risk
    assert lock["surplus_p95"] < grow["surplus_p95"]  # ...and give up the upside
