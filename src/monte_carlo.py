"""Annual rebalancing and beginning-year flows. Common shocks across strategies."""

import numpy as np
import pandas as pd

from .reserve_model import buckets, reserve


def asset_draws(m, n, years, seed):
    if n < 1:
        raise ValueError("simulations must be positive")
    mu = np.array([m["stock_return"], m["bond_return"]])
    sd = np.array([m["stock_volatility"], m["bond_volatility"]])
    cov = np.outer(sd, sd) * np.array([[1, m["correlation"]], [m["correlation"], 1]])
    rng = np.random.default_rng(seed)
    if m["distribution"] == "normal":
        draws = rng.multivariate_normal(mu, cov, size=(n, years))
        if (draws < -1).any():
            raise ValueError(
                "Normal simple-return draw below -100%; use lognormal or review assumptions"
            )
        return draws
    logcov = np.log1p(cov / np.outer(1 + mu, 1 + mu))
    if not np.isfinite(logcov).all() or np.linalg.eigvalsh(logcov).min() < -1e-10:
        raise ValueError("Infeasible lognormal moments")
    logmu = np.log1p(mu) - np.diag(logcov) / 2
    return np.expm1(rng.multivariate_normal(logmu, logcov, size=(n, years)))


def simulate(s, simulations=None, seed=None, start_year=None, start_value=None):
    c, m = s["case"], s["model"]
    n = m["simulations"] if simulations is None else simulations
    seed = m["seed"] if seed is None else seed
    begin = min(c["contributions"]) if start_year is None else start_year
    years = list(range(begin, c["valuation_year"]))
    if not years or (start_year is not None and (start_value is None or start_value < 0)):
        raise ValueError("Conditional simulation requires nonnegative start value and growth years")
    draws = asset_draws(m, n, len(years), seed)
    paths, summaries = {}, []
    required = reserve(s)
    for name, weights in s["strategies"].items():
        values = np.full(n, 0.0 if start_value is None else float(start_value))
        for j, year in enumerate(years):
            if start_year is None:
                values += c["contributions"].get(year, 0)
            w = weights[year]
            values *= 1 + w * draws[:, j, 0] + (1 - w) * draws[:, j, 1]
        b = buckets(values, required, m["cushion"])
        frame = pd.DataFrame({"portfolio": values, **b})
        paths[name] = frame
        row = {
            "strategy": name,
            "simulations": n,
            "seed": seed,
            "reserve_required": required,
            "reserve_success": float(np.mean(values >= required)),
            "reserve_cushion_success": float(np.mean(values >= required + m["cushion"])),
        }
        row["reserve_success_mc_standard_error"] = float(
            np.sqrt(row["reserve_success"] * (1 - row["reserve_success"]) / n)
        )
        row["meets_team_certainty_target"] = row["reserve_success"] >= m["funding_certainty_target"]
        for q in (5, 10, 25, 50, 75, 90, 95):
            row[f"portfolio_p{q}"] = float(np.percentile(values, q))
            row[f"facility_p{q}"] = float(np.percentile(frame.facility, q))
        for threshold in m["facility_thresholds"]:
            row[f"facility_at_least_{threshold}"] = float(np.mean(frame.facility >= threshold))
        row["facility_positive"] = float(np.mean(frame.facility > 0))
        summaries.append(row)
    return pd.DataFrame(summaries), paths


def pledge(s, value, simulations=None, seed=None):
    summary, paths = simulate(s, simulations, seed, start_year=2031, start_value=value)
    m = s["model"]
    rows = []
    for name, frame in paths.items():
        f = frame.facility.to_numpy()
        unit = m["pledge_rounding"]
        lo = np.floor(np.quantile(f, m["pledge_low_quantile"]) / unit) * unit
        hi = np.floor(np.quantile(f, m["pledge_high_quantile"]) / unit) * unit
        rows.append(
            {
                "strategy": name,
                "value_at_start_2031": value,
                "lower": lo,
                "upper": hi,
                "probability_within_range": float(np.mean((f >= lo) & (f <= hi))),
                "probability_at_least_lower": float(np.mean(f >= lo)),
                "probability_at_least_upper": float(np.mean(f >= hi)),
                "reserve_success": float(np.mean(frame.reserve_shortfall == 0)),
                "no_firm_floor": bool(lo == 0),
            }
        )
    return pd.DataFrame(rows)
