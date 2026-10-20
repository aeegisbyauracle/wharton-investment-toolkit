"""Nested simulation from 2031 to 2033 (grow-then-buy strategy).

Outer: simulate 2027..2031 and record the 2031 state (free assets, curve level/slope).
Inner: from each state simulate 2031-2032 and the 2033 curve, using ONE shared inner draw
(common random numbers) so results are monotone in the floor.

Floor rule: an announced floor F (a guaranteed facility contribution, paid in 2033) is moved into
2-year Treasuries at the 2031 curve, i.e. PV = F * DF_2y(2031) leaves the risky pool. The floor is
the largest F on the grid for which P(reserve funded AFTER paying F) >= confidence target.
  surplus_F = (A_2031 - PV_F) * growth_2031_32 - reserve_cost_2033   (F cancels: it is paid from
  the Treasuries bucket). Facility contribution = F + phi * max(0, surplus_F); the remaining
  (1 - phi) * max(0, surplus_F) is kept as a flexibility buffer. Evidence only, not advice.
"""

import numpy as np
import pandas as pd

from .gao_sim import draw_scenarios
from .liabilities import real, shifted_rates


def run_nested(engine, hist):
    sim, liab = engine.sim, engine.liab
    nc = sim["nested"]
    from_year, end = nc["from_year"], engine.years[-1]
    if from_year not in engine.years[:-1]:
        raise ValueError("nested from_year must precede the reserve purchase year")
    outer = draw_scenarios(hist, sim, nc["outer_paths"], sim["seed"], len(engine.years) - 1)
    state = engine.run_grow(outer, capture=from_year)["states"]
    n_inner_years = end - from_year
    inner = draw_scenarios(hist, sim, nc["inner_paths"], nc["seed"], n_inner_years)

    growth = np.ones(nc["inner_paths"])
    for j in range(n_inner_years):
        w = engine.weights[from_year + j]
        growth *= 1.0 + w * inner["eq"][:, j] + (1 - w) * inner["bd"][:, j]

    grid = np.arange(0.0, nc["floor_max"] + nc["floor_step"] / 2, nc["floor_step"])
    m_f = nc["floor_instrument_years"]
    fwd_rate = engine.fwd(from_year).rate(m_f)
    target = nc["confidence"]
    phis = np.array(nc["facility_fractions"])
    q_lo, q_hi = nc["range_quantiles"]

    rows, surplus_at_floor = [], np.zeros((nc["outer_paths"], nc["inner_paths"]))
    for i in range(nc["outer_paths"]):
        A = state["F"][i]
        lvl, slp = state["level"][i], state["slope"][i]
        r2 = float(shifted_rates(fwd_rate, m_f, lvl, slp, engine.floor))
        pv_ring = grid * (1.0 + r2) ** (-m_f)
        feasible = pv_ring <= A
        cost = engine.reserve_cost(
            end, lvl + inner["dlevel"][:, -1], slp + inner["dslope"][:, -1]
        )
        S = (A - pv_ring[:, None]) * growth[None, :] - cost[None, :]  # (grid, inner)
        conf = (S >= 0).mean(axis=1)
        ok = np.where(feasible & (conf >= target))[0]
        g = int(ok.max()) if len(ok) else 0  # no floor meets target -> announce 0
        S_star = S[g]
        surplus_at_floor[i] = S_star
        pos = np.maximum(S_star, 0.0)
        phi = nc["chosen_fraction"]
        contrib = grid[g] + phi * pos
        buffer = (1 - phi) * pos
        row = {
            "state_id": i,
            "as_of": sim["as_of"],
            "assets_2031_nominal": A,
            "curve_level_shift_2031": lvl,
            "announced_floor": grid[g],
            "floor_moved_to_2y_treasuries_pv": pv_ring[g],
            "two_year_rate_2031": r2,
            "confidence_reserve_funded_after_floor": float(conf[g]),
            "target_met": bool(len(ok) > 0),
            "contribution_low": float(np.quantile(contrib, q_lo)),
            "contribution_median": float(np.median(contrib)),
            "contribution_high": float(np.quantile(contrib, q_hi)),
            "buffer_median": float(np.median(buffer)),
        }
        for infl in liab["inflation_rates"]:
            f = real(1.0, end, infl, liab["base_year"])
            row[f"contribution_median_2026usd_infl_{infl}"] = row["contribution_median"] * f
            row[f"announced_floor_2026usd_infl_{infl}"] = row["announced_floor"] * f
        rows.append(row)
    states = pd.DataFrame(rows)

    # trade-off across the fraction of surplus contributed (floor fixed per state)
    floors = states["announced_floor"].to_numpy()[:, None]
    pos = np.maximum(surplus_at_floor, 0.0)
    trade = []
    for phi in phis:
        contrib = floors + phi * pos
        buffer = (1 - phi) * pos
        trade.append(
            {
                "fraction_of_surplus": phi,
                "contribution_mean": float(contrib.mean()),
                "contribution_p5": float(np.quantile(contrib, q_lo)),
                "contribution_p95": float(np.quantile(contrib, q_hi)),
                "buffer_mean": float(buffer.mean()),
                "buffer_p5": float(np.quantile(buffer, q_lo)),
                "buffer_p95": float(np.quantile(buffer, q_hi)),
                "p_buffer_at_least_cushion": float((buffer >= nc["cushion"]).mean()),
            }
        )
    tradeoff = pd.DataFrame(trade)
    summary = {
        "as_of": sim["as_of"],
        "outer_paths": nc["outer_paths"],
        "inner_paths": nc["inner_paths"],
        "confidence_target": target,
        "share_of_states_meeting_target": float(states["target_met"].mean()),
        "floor_median": float(states["announced_floor"].median()),
        "floor_low": float(states["announced_floor"].quantile(q_lo)),
        "floor_high": float(states["announced_floor"].quantile(q_hi)),
        "contribution_range_low_median_state": float(states["contribution_low"].median()),
        "contribution_range_high_median_state": float(states["contribution_high"].median()),
        "chosen_fraction_of_surplus": nc["chosen_fraction"],
        "rule": f"floor moved into {m_f}-year Treasuries at the {from_year} curve; "
        "facility contribution = floor + fraction * surplus; rest = flexibility buffer",
    }
    return {"states": states, "tradeoff": tradeoff, "summary": summary}


def tradeoff_chart(tradeoff, cushion):
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots()
    x = tradeoff.fraction_of_surplus
    ax.plot(x, tradeoff.contribution_mean / 1000, color="#1f5f8b", label="Facility contribution (mean)")
    ax.fill_between(x, tradeoff.contribution_p5 / 1000, tradeoff.contribution_p95 / 1000, color="#1f5f8b", alpha=0.15)
    ax.plot(x, tradeoff.buffer_mean / 1000, color="#a43139", label="Flexibility buffer kept (mean)")
    ax.fill_between(x, tradeoff.buffer_p5 / 1000, tradeoff.buffer_p95 / 1000, color="#a43139", alpha=0.15)
    ax.axhline(cushion / 1000, color="#475569", linestyle=":", label=f"Cushion ${cushion / 1000:,.0f}k")
    ax.set(xlabel="Fraction of surplus contributed to the facility", ylabel="Start-2033 nominal $ thousands",
           title="Facility contribution vs flexibility buffer (bands = 5th-95th pct)")
    ax.legend()
    return fig
