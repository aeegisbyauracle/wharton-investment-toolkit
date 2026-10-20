from pathlib import Path

import pytest

from src.gao_sim import build_engine
from src.gao_stress import apply_scenario, run_stress

ROOT = Path(__file__).resolve().parents[1]
ENG = build_engine(ROOT)
T = run_stress(ENG)


def get(scn, strat, col="surplus_nominal"):
    return T[(T.scenario == scn) & (T.strategy == strat)][col].iloc[0]


GROW = "grow_then_buy_reserve_2033"
LOCK = "lock_early_treasury_ladder"


def test_all_scenarios_and_strategies_present_with_as_of():
    assert set(T.scenario) == {
        "baseline", "crash_2008_style_2032", "yields_2pct_2033", "drawdown_2022_style_2032"
    }
    assert len(T) == 8 and (T.as_of == ENG.sim["stress"]["as_of"]).all()


def test_equity_crash_hurts_growth_portfolio():
    assert get("crash_2008_style_2032", GROW) < get("baseline", GROW)
    assert get("drawdown_2022_style_2032", GROW) < get("baseline", GROW)


def test_2pct_yields_raise_reserve_cost_and_cut_surplus_for_grow_only():
    assert get("yields_2pct_2033", GROW, "reserve_cost_2033_nominal") > get(
        "baseline", GROW, "reserve_cost_2033_nominal"
    )
    assert get("yields_2pct_2033", GROW) < get("baseline", GROW)
    # a ladder locked before the move is already protected from the 2033 rate shock
    assert get("yields_2pct_2033", LOCK) == pytest.approx(get("baseline", LOCK))


def test_2022_style_rate_rise_lowers_reserve_cost():
    assert get("drawdown_2022_style_2032", GROW, "reserve_cost_2033_nominal") < get(
        "baseline", GROW, "reserve_cost_2033_nominal"
    )


def test_real_values_are_deflated_nominal():
    row = T.iloc[0]
    assert row["surplus_2026usd_infl_0.025"] == pytest.approx(row.surplus_nominal / 1.025**7)
    assert row["surplus_2026usd_infl_0.04"] == pytest.approx(row.surplus_nominal / 1.04**7)


def test_shortfall_nonnegative_and_consistent_with_funded_flag():
    assert (T.shortfall_nominal >= 0).all()
    assert ((T.shortfall_nominal > 0) == (~T.all_10_funded)).all()


def test_shock_year_must_be_a_return_year():
    with pytest.raises(ValueError):
        apply_scenario(ENG, {"year": 2033, "equity": -0.3, "bond": 0.0})


def test_deterministic():
    assert T.equals(run_stress(ENG))
