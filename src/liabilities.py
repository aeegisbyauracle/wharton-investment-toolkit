"""Liability engine: Gao payment schedule (annuity due), PV under any curve, defeasance cost.

Timing: every cash flow is at the START of its calendar year. A payment in year Y valued at the
start of year V has maturity m = Y - V years; m = 0 means "paid today" with discount factor 1.
Rates are annually compounded decimals. PV is reported as a positive liability magnitude.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import yaml


def load_liabilities(root):
    cfg = yaml.safe_load((Path(root) / "config/liabilities.yaml").read_text())
    for key in ("as_of", "base_year", "contributions", "liabilities", "curve"):
        if key not in cfg:
            raise ValueError(f"liabilities.yaml missing {key}")
    if not cfg["curve"].get("as_of"):
        raise ValueError("yield curve requires an as_of date")
    if len(cfg["curve"]["maturities"]) != len(cfg["curve"]["rates"]):
        raise ValueError("curve maturities/rates length mismatch")
    return cfg


class Curve:
    """Spot (zero) curve: linear interpolation in maturity, flat extrapolation."""

    def __init__(self, maturities, rates):
        self.m = np.asarray(maturities, dtype=float)
        self.r = np.asarray(rates, dtype=float)
        if self.m.ndim != 1 or len(self.m) != len(self.r) or len(self.m) == 0:
            raise ValueError("bad curve")
        if np.any(np.diff(self.m) <= 0):
            raise ValueError("maturities must be strictly increasing")

    @classmethod
    def flat(cls, rate):
        return cls([1.0], [rate])

    @classmethod
    def from_config(cls, cfg):
        return cls(cfg["curve"]["maturities"], cfg["curve"]["rates"])

    def rate(self, m):
        return np.interp(m, self.m, self.r)

    def df(self, m):
        m = np.asarray(m, dtype=float)
        return (1.0 + self.rate(m)) ** (-m)

    def forward_spot(self, offset):
        """Spot curve implied for `offset` years ahead: z_f(m) = (DF(a) / DF(a+m))**(1/m) - 1."""
        grid = np.arange(0.25, 41.0, 0.25)
        fwd = (self.df(offset) / self.df(offset + grid)) ** (1.0 / grid) - 1.0
        return Curve(grid, fwd)


def shifted_rates(base_rate, m, level=0.0, slope=0.0, floor=0.0):
    """Base rates at maturity m plus a level shift and a slope tilt (slope * min(m,10)/10)."""
    return np.maximum(base_rate + level + slope * np.minimum(m, 10.0) / 10.0, floor)


def payment_schedule(cfg):
    L = cfg["liabilities"]
    years = [L["first_year"] + k for k in range(L["count"])]
    return pd.DataFrame({"year": years, "amount": float(L["annual_payment"])})


def pv(schedule, curve, valuation_year):
    """PV at the start of valuation_year of payments due in or after that year."""
    s = schedule[schedule.year >= valuation_year]
    m = (s.year - valuation_year).to_numpy(dtype=float)
    return float(np.sum(s.amount.to_numpy() * curve.df(m)))


def real(amount, year, inflation, base_year):
    """Deflate a nominal amount at the start of `year` into base_year dollars."""
    return amount / (1.0 + inflation) ** (year - base_year)


def rung_costs(schedule, curve, purchase_year):
    """Cost per rung of buying zero-coupon Treasuries at purchase_year for each payment due then
    or later, using `curve` as the spot curve as of purchase_year."""
    s = schedule[schedule.year >= purchase_year]
    m = (s.year - purchase_year).to_numpy(dtype=float)
    return pd.DataFrame({"year": s.year.to_numpy(), "face": s.amount.to_numpy(), "cost": s.amount.to_numpy() * curve.df(m)})


def defeasance_table(cfg, purchase_years):
    """Cost to defease all payments with Treasuries bought at the start of each purchase year,
    under the forward curve implied by today's curve. Nominal and base-year (2026) dollars."""
    sched = payment_schedule(cfg)
    base = Curve.from_config(cfg)
    ref = cfg["curve"]["reference_year"]
    rows = []
    for y in purchase_years:
        spot = base.forward_spot(y - ref)
        nominal = pv(sched, spot, y)
        row = {
            "purchase_year": y,
            "curve_as_of": cfg["curve"]["as_of"],
            "nominal_cost": nominal,
            "face_total": float(sched[sched.year >= y].amount.sum()),
        }
        for infl in cfg["inflation_rates"]:
            row[f"cost_2026_dollars_infl_{infl}"] = real(nominal, y, infl, cfg["base_year"])
        rows.append(row)
    return pd.DataFrame(rows)
