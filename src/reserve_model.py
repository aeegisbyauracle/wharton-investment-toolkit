import numpy as np
import pandas as pd
from scipy.optimize import brentq


def reserve_schedule(yield_rate=0.04, payment=50000, count=10, start=2033, spot_yields=None):
    if yield_rate <= -1 or payment <= 0 or count < 1:
        raise ValueError("Invalid reserve inputs")
    rates = (
        np.full(count, yield_rate) if spot_yields is None else np.asarray(spot_yields, dtype=float)
    )
    if len(rates) != count or not np.isfinite(rates).all() or (rates <= -1).any():
        raise ValueError("One finite yield greater than -1 per payment required")
    return pd.DataFrame(
        {
            "year": np.arange(start, start + count),
            "years_from_valuation": np.arange(count),
            "payment": payment,
            "assumed_spot_yield": rates,
            "present_value": payment / (1 + rates) ** np.arange(count),
            "instrument": ["Immediate cash"]
            + ["Idealized zero-coupon Treasury maturity"] * (count - 1),
        }
    )


def reserve(s, rate=None):
    c = s["case"]
    return float(
        reserve_schedule(
            s["model"]["reserve_yield"] if rate is None else rate,
            c["annual_payment"],
            c["payment_count"],
            c["payment_start"],
        ).present_value.sum()
    )


def future_value(rate, contributions, valuation_year):
    if rate <= -1 or any(y >= valuation_year for y in contributions):
        raise ValueError("Return > -1 and contributions before valuation required")
    return float(
        sum(
            amount * (1 + rate) ** (valuation_year - year) for year, amount in contributions.items()
        )
    )


def break_even(target, contributions, valuation_year):
    if target <= 0 or sum(contributions.values()) <= 0:
        raise ValueError("Positive target and capital required")
    high = 1.0
    while future_value(high, contributions, valuation_year) < target:
        high *= 2
    return float(
        brentq(
            lambda r: future_value(r, contributions, valuation_year) - target,
            -0.999999,
            high,
        )
    )


def buckets(value, required, cushion):
    v = np.asarray(value)
    return {
        "reserve_shortfall": np.maximum(required - v, 0),
        "cushion_shortfall": cushion - np.minimum(np.maximum(v - required, 0), cushion),
        "signed_surplus": v - required - cushion,
        "facility": np.maximum(v - required - cushion, 0),
    }


def model_tables(s):
    c, m = s["case"], s["model"]
    reserves = []
    for r in m["reserve_yields"]:
        pv = reserve(s, r)
        reserves.append(
            {
                "yield": r,
                "required_reserve": pv,
                "saving_vs_cash": c["annual_payment"] * c["payment_count"] - pv,
                "break_even_reserve": break_even(pv, c["contributions"], c["valuation_year"]),
                "break_even_with_cushion": break_even(
                    pv + m["cushion"], c["contributions"], c["valuation_year"]
                ),
            }
        )
    draft = {0.04: 562094, 0.05: 593471, 0.06: 626290, 0.07: 660602}
    fv = pd.DataFrame(
        [
            {
                "return": g,
                "value": future_value(g, c["contributions"], c["valuation_year"]),
                "draft_value": d,
                "difference_from_draft": future_value(g, c["contributions"], c["valuation_year"])
                - d,
            }
            for g, d in draft.items()
        ]
    )
    inflation = pd.DataFrame(
        [
            {
                "year": y,
                "inflation": i,
                "nominal_payment": c["annual_payment"],
                "value_in_2033_dollars": c["annual_payment"] / (1 + i) ** (y - c["payment_start"]),
            }
            for i in m["inflation_rates"]
            for y in range(c["payment_start"], c["payment_start"] + c["payment_count"])
        ]
    )
    return pd.DataFrame(reserves), fv, inflation
