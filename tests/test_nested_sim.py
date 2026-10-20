from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.gao_sim import build_engine, synthetic_history
from src.nested_sim import run_nested

ROOT = Path(__file__).resolve().parents[1]


def small_engine(**nested):
    eng = build_engine(ROOT)
    eng.sim["nested"].update({"outer_paths": 40, "inner_paths": 300, **nested})
    return eng, synthetic_history(eng.sim)


def test_nested_is_deterministic():
    eng, hist = small_engine()
    a, b = run_nested(eng, hist), run_nested(eng, hist)
    pd.testing.assert_frame_equal(a["states"], b["states"])
    pd.testing.assert_frame_equal(a["tradeoff"], b["tradeoff"])


def test_floor_respects_confidence_and_grid():
    eng, hist = small_engine()
    out = run_nested(eng, hist)
    s, nc = out["states"], eng.sim["nested"]
    met = s[s.target_met]
    assert (met.confidence_reserve_funded_after_floor >= nc["confidence"]).all()
    assert (s.announced_floor % nc["floor_step"] == 0).all()
    assert (s.announced_floor <= nc["floor_max"]).all()
    assert (s[~s.target_met].announced_floor == 0).all()


def test_floor_ring_fenced_in_two_year_treasuries_at_discount():
    eng, hist = small_engine()
    s = run_nested(eng, hist)["states"]
    pos = s[s.announced_floor > 0]
    assert len(pos) > 0
    expected = pos.announced_floor * (1 + pos.two_year_rate_2031) ** -2
    assert np.allclose(pos.floor_moved_to_2y_treasuries_pv, expected)
    assert (pos.floor_moved_to_2y_treasuries_pv < pos.announced_floor).all()
    assert (pos.floor_moved_to_2y_treasuries_pv <= pos.assets_2031_nominal).all()


def test_higher_confidence_target_never_raises_floor():
    eng, hist = small_engine(confidence=0.80)
    lo = run_nested(eng, hist)["states"].announced_floor
    eng2, _ = small_engine(confidence=0.99)
    hi = run_nested(eng2, hist)["states"].announced_floor
    assert (hi.to_numpy() <= lo.to_numpy()).all()


def test_tradeoff_contribution_up_buffer_down_and_ranges_ordered():
    eng, hist = small_engine()
    out = run_nested(eng, hist)
    t = out["tradeoff"]
    assert t.fraction_of_surplus.iloc[0] == 0 and t.fraction_of_surplus.iloc[-1] == 1
    assert t.contribution_mean.is_monotonic_increasing
    assert t.buffer_mean.is_monotonic_decreasing
    assert t.buffer_mean.iloc[-1] == 0
    assert (t.contribution_p5 <= t.contribution_p95).all()
    s = out["states"]
    assert (s.contribution_low <= s.contribution_median).all()
    assert (s.contribution_median <= s.contribution_high).all()
    assert (s.contribution_low >= s.announced_floor - 1e-9).all()  # floor is the minimum payout


def test_real_dollars_below_nominal():
    eng, hist = small_engine()
    s = run_nested(eng, hist)["states"]
    pos = s[s.announced_floor > 0]
    assert (pos["announced_floor_2026usd_infl_0.025"] < pos.announced_floor).all()
    assert pos["announced_floor_2026usd_infl_0.025"].iloc[0] == pytest.approx(
        pos.announced_floor.iloc[0] / 1.025**7
    )
