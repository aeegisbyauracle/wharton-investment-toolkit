from pathlib import Path

import numpy as np
import pytest

from src.liabilities import (
    Curve,
    defeasance_table,
    load_liabilities,
    payment_schedule,
    pv,
    real,
    rung_costs,
    shifted_rates,
)

CFG = load_liabilities(Path(__file__).resolve().parents[1])
SCHED = payment_schedule(CFG)


def test_schedule_is_ten_start_of_year_payments_2033_to_2042():
    assert SCHED.year.tolist() == list(range(2033, 2043))
    assert (SCHED.amount == 50_000).all()
    assert CFG["contributions"] == {2027: 300_000, 2028: 150_000}


@pytest.mark.parametrize("r", [0.0, 0.02, 0.04, 0.08])
def test_pv_at_first_payment_date_is_annuity_due_formula(r):
    expected = 50_000 * 10 if r == 0 else 50_000 * (1 - (1 + r) ** -10) / r * (1 + r)
    assert pv(SCHED, Curve.flat(r), 2033) == pytest.approx(expected)


def test_first_payment_is_undiscounted_at_its_own_date():
    one = SCHED.iloc[:1]
    assert pv(one, Curve.flat(0.5), 2033) == pytest.approx(50_000)  # m=0, DF=1
    assert pv(one, Curve.flat(0.05), 2032) == pytest.approx(50_000 / 1.05)  # one year early


def test_pv_before_first_payment_discounts_exactly_the_gap():
    r = 0.04
    assert pv(SCHED, Curve.flat(r), 2027) == pytest.approx(pv(SCHED, Curve.flat(r), 2033) / 1.04**6)


def test_pv_decreases_in_rates_and_is_positive():
    lo, hi = pv(SCHED, Curve.flat(0.02), 2033), pv(SCHED, Curve.flat(0.06), 2033)
    assert lo > hi > 0


def test_pv_ignores_payments_already_made():
    assert pv(SCHED, Curve.flat(0.0), 2038) == pytest.approx(5 * 50_000)
    assert pv(SCHED, Curve.flat(0.0), 2043) == 0


def test_curve_interpolation_and_forward_consistency():
    c = Curve([1, 10], [0.02, 0.05])
    assert c.rate(0.1) == pytest.approx(0.02) and c.rate(40) == pytest.approx(0.05)
    assert c.rate(5.5) == pytest.approx(0.035)
    # forward spot curve: buying later at implied forwards is consistent with today's DF
    f = c.forward_spot(3)
    assert c.df(3) * f.df(4) == pytest.approx(c.df(7), rel=1e-3)


def test_flat_forward_curve_is_flat():
    f = Curve.flat(0.04).forward_spot(5)
    assert np.allclose(f.rate(np.array([1.0, 7.0, 20.0])), 0.04)


def test_rung_costs_sum_to_pv():
    c = Curve.flat(0.04)
    assert rung_costs(SCHED, c, 2030).cost.sum() == pytest.approx(pv(SCHED, c, 2030))


def test_defeasance_table_covers_2027_to_2033_and_deflates():
    t = defeasance_table(CFG, range(2027, 2034))
    assert t.purchase_year.tolist() == list(range(2027, 2034))
    assert (t.nominal_cost > 0).all()
    # with an upward curve cost rises as purchase date nears payments
    assert t.nominal_cost.is_monotonic_increasing
    row = t.iloc[-1]
    assert row["cost_2026_dollars_infl_0.025"] == pytest.approx(row.nominal_cost / 1.025**7)
    assert (t["curve_as_of"] == CFG["curve"]["as_of"]).all()


def test_real_conversion_sign():
    assert real(1000, 2026, 0.03, 2026) == 1000
    assert real(1000, 2033, 0.03, 2026) < 1000


def test_shifted_rates_floor_and_slope():
    r = shifted_rates(np.array([0.03, 0.03]), np.array([0.0, 10.0]), level=-0.05, slope=0.02, floor=0.0)
    assert (r >= 0).all()
    r2 = shifted_rates(np.array([0.03, 0.03]), np.array([0.0, 10.0]), level=0.0, slope=0.02)
    assert r2[1] - r2[0] == pytest.approx(0.02)
