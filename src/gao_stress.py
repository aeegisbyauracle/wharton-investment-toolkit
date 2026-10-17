"""Deterministic stress tests on a baseline path (both strategies, nominal and 2026 dollars).

Baseline: constant assumed annual returns and the forward curve implied by today's curve (no
level or slope shift). A scenario overrides one year's returns, shifts the curve level from the
following year start onward, or pins the 2033 curve flat. Shock sizes are STYLIZED assumptions.
"""

import numpy as np
import pandas as pd

from .liabilities import real


def baseline_scenario(engine):
    r = len(engine.years) - 1
    b = engine.sim["stress"]["baseline"]
    return {
        "eq": np.full((1, r), b["equity_return"]),
        "bd": np.full((1, r), b["bond_return"]),
        "dlevel": np.zeros((1, r + 1)),
        "dslope": np.zeros((1, r + 1)),
    }


def apply_scenario(engine, spec):
    sc = {k: v.copy() for k, v in baseline_scenario(engine).items()}
    flat = spec.get("curve_flat_2033")
    if "year" in spec:
        k = engine.years.index(spec["year"])
        if k >= len(engine.years) - 1:
            raise ValueError("shock year must be a return year before the reserve purchase")
        sc["eq"][:, k] = spec["equity"]
        sc["bd"][:, k] = spec["bond"]
        sc["dlevel"][:, k + 1 :] += spec.get("level_shift", 0.0)
    return sc, flat


def run_stress(engine):
    liab, end = engine.liab, engine.years[-1]
    specs = {"baseline": {}, **engine.sim["stress"]["scenarios"]}
    rows = []
    for name, spec in specs.items():
        sc, flat = apply_scenario(engine, spec)
        for label, res in (
            ("lock_early_treasury_ladder", engine.run_lock(sc, flat_end=flat)),
            ("grow_then_buy_reserve_2033", engine.run_grow(sc, flat_end=flat)),
        ):
            surplus = float(res["surplus"][0])
            row = {
                "scenario": name,
                "strategy": label,
                "as_of": engine.sim["stress"]["as_of"],
                "wealth_2033_nominal": float(res["wealth"][0]),
                "reserve_cost_2033_nominal": float(res["cost"][0]),
                "surplus_nominal": surplus,
                "all_10_funded": surplus >= 0,
                "shortfall_nominal": max(0.0, -surplus),
            }
            for infl in liab["inflation_rates"]:
                f = real(1.0, end, infl, liab["base_year"])
                row[f"surplus_2026usd_infl_{infl}"] = surplus * f
                row[f"shortfall_2026usd_infl_{infl}"] = max(0.0, -surplus) * f
                row[f"reserve_cost_2026usd_infl_{infl}"] = row["reserve_cost_2033_nominal"] * f
            rows.append(row)
    table = pd.DataFrame(rows)
    base = table[table.scenario == "baseline"].set_index("strategy").surplus_nominal
    table["surplus_change_vs_baseline_nominal"] = table.surplus_nominal - table.strategy.map(base)
    return table


def stress_chart(table):
    import matplotlib.pyplot as plt

    pivot = table.pivot(index="scenario", columns="strategy", values="surplus_nominal") / 1000
    fig, ax = plt.subplots()
    pivot.plot.bar(ax=ax, rot=15)
    ax.axhline(0, color="#a43139", linestyle="--")
    ax.set(ylabel="Surplus after reserve, nominal $ thousands", title="Stress tests: surplus after reserve")
    fig.subplots_adjust(bottom=0.25)
    return fig
