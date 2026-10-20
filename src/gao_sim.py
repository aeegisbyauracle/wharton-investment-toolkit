"""Monte Carlo 2027-2033 for the Gao reserve: correlated bootstrapped returns, stochastic curve.

Timing: contributions and the reserve purchase happen at the START of a year; returns accrue over
the year. Years 2027..2032 earn returns, the reserve is bought at the start of 2033.
Surplus = free assets after the 2033 reserve (Treasury defeasance of all 10 payments) is funded;
surplus < 0 is a shortfall. Both strategies run on identical scenarios (common random numbers).
"""

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from .liabilities import Curve, load_liabilities, payment_schedule, real, shifted_rates


def load_sim(root):
    cfg = yaml.safe_load((Path(root) / "config/simulation.yaml").read_text())
    for key in ("as_of", "seed", "simulations", "history", "policies", "curve_dynamics"):
        if key not in cfg:
            raise ValueError(f"simulation.yaml missing {key}")
    w = cfg["policies"]["equity_weight"]
    if any(not 0 <= v <= 1 for v in w.values()):
        raise ValueError("equity weights must be in [0, 1]")
    return cfg


# ---------------------------------------------------------------- historical returns
def synthetic_history(cfg):
    """Deterministic synthetic monthly history; labelled demo, never evidence."""
    d = cfg["history"]["demo"]
    rng = np.random.default_rng(cfg["seed"])
    n = d["months"]
    z = rng.multivariate_normal([0, 0], [[1, d["equity_bond_corr"]], [d["equity_bond_corr"], 1]], n)
    dy = rng.normal(0.0, d["dy10"]["vol"], n)
    eq = d["equity"]["mean"] + d["equity"]["vol"] * z[:, 0]
    bd = d["bond"]["mean"] + d["bond"]["vol"] * z[:, 1] - d["bond_duration"] * dy
    out = pd.DataFrame({"equity": eq, "bond": bd, "dy10": dy})
    out.attrs.update(as_of=d["as_of"], source="synthetic demo")
    return out


def live_history(root, cfg):
    from .data_provider import YahooProvider

    h = cfg["history"]
    prov = YahooProvider(Path(root) / "data_cache", years=h["lookback_years"])
    series = {}
    for name, ticker in h["tickers"].items():
        data = prov.get(ticker)
        px = data.prices["close" if name == "yield10" else "adjusted"]
        m = px.resample("ME").last()
        series[name] = m.diff() / 100.0 if name == "yield10" else m.pct_change()
    out = pd.DataFrame(series).rename(columns={"yield10": "dy10"}).dropna()
    last = max(prov.get(t).prices.index.max() for t in h["tickers"].values())
    out.attrs.update(as_of=last.date().isoformat(), source="Yahoo Finance via yfinance")
    return out


def historical_returns(root, cfg, demo):
    return synthetic_history(cfg) if demo else live_history(root, cfg)


# ---------------------------------------------------------------- scenario generation
def draw_scenarios(hist, cfg, n, seed, n_years):
    """Joint circular block bootstrap of monthly (equity, bond, dy10) rows.
    Returns eq, bd (n, n_years) annual returns; dlevel, dslope (n, n_years+1) cumulative
    changes in the curve level / slope at each year start (column 0 = 0)."""
    rng = np.random.default_rng(seed)
    arr = hist[["equity", "bond", "dy10"]].to_numpy(dtype=float)
    T, months, B = len(arr), 12 * n_years, cfg["history"]["block_months"]
    nblocks = -(-months // B)
    starts = rng.integers(0, T, size=(n, nblocks))
    idx = ((starts[:, :, None] + np.arange(B)) % T).reshape(n, -1)[:, :months]
    draws = arr[idx].reshape(n, n_years, 12, 3)
    eq = np.prod(1 + draws[..., 0], axis=2) - 1
    bd = np.prod(1 + draws[..., 1], axis=2) - 1
    dlevel = np.concatenate([np.zeros((n, 1)), np.cumsum(draws[..., 2].sum(axis=2), axis=1)], axis=1)
    sig = cfg["curve_dynamics"]["slope_sigma_annual"]
    dslope = np.concatenate(
        [np.zeros((n, 1)), np.cumsum(rng.normal(0, sig, size=(n, n_years)), axis=1)], axis=1
    )
    return {"eq": eq, "bd": bd, "dlevel": dlevel, "dslope": dslope}


# ---------------------------------------------------------------- engine
class Engine:
    def __init__(self, sim_cfg, liab_cfg):
        self.sim, self.liab = sim_cfg, liab_cfg
        self.years = list(range(sim_cfg["start_year"], sim_cfg["end_year"] + 1))
        self.sched = payment_schedule(liab_cfg)
        self.base = Curve.from_config(liab_cfg)
        self.ref = liab_cfg["curve"]["reference_year"]
        self.floor = liab_cfg["curve"]["floor"]
        self.contrib = {int(k): float(v) for k, v in liab_cfg["contributions"].items()}
        self.weights = {int(k): v for k, v in sim_cfg["policies"]["equity_weight"].items()}
        self._fwd = {}

    def fwd(self, year):
        if year not in self._fwd:
            self._fwd[year] = self.base.forward_spot(year - self.ref)
        return self._fwd[year]

    def growth(self, sc, k):
        w = self.weights[self.years[k]]
        return 1.0 + w * sc["eq"][:, k] + (1 - w) * sc["bd"][:, k]

    def unit_costs(self, year, level, slope, flat=None):
        """(n, rungs) cost of the face amount of each remaining rung bought at start of `year`;
        rungs with pay year >= year. `flat` overrides the curve with a flat rate."""
        s = self.sched[self.sched.year >= year]
        m = (s.year - year).to_numpy(dtype=float)
        if flat is not None:
            r = np.full((len(level), len(m)), max(flat, self.floor))
        else:
            base = self.fwd(year).rate(m)
            r = shifted_rates(base[None, :], m[None, :], level[:, None], slope[:, None], self.floor)
        return s.amount.to_numpy()[None, :] * (1.0 + r) ** (-m[None, :]), s.index.to_numpy()

    def reserve_cost(self, year, level, slope, flat=None):
        return self.unit_costs(year, level, slope, flat)[0].sum(axis=1)

    # -- strategy B: grow everything, buy the reserve in 2033
    def run_grow(self, sc, capture=None, flat_end=None):
        n = len(sc["eq"])
        F = np.zeros(n)
        states = {}
        for k, y in enumerate(self.years[:-1]):
            F = F + self.contrib.get(y, 0.0)
            if capture and y == capture:
                states = {"F": F.copy(), "level": sc["dlevel"][:, k].copy(), "slope": sc["dslope"][:, k].copy()}
            F = F * self.growth(sc, k)
        y_end = self.years[-1]
        if capture and y_end == capture:
            states = {"F": F.copy(), "level": sc["dlevel"][:, -1].copy(), "slope": sc["dslope"][:, -1].copy()}
        F = F + self.contrib.get(y_end, 0.0)
        cost = self.reserve_cost(y_end, sc["dlevel"][:, -1], sc["dslope"][:, -1], flat_end)
        return {"wealth": F, "cost": cost, "surplus": F - cost, "states": states}

    # -- strategy A: lock reserve early with a Treasury ladder (earliest payment first)
    def run_lock(self, sc, flat_end=None):
        n = len(sc["eq"])
        nr = len(self.sched)
        locked = np.zeros((n, nr))
        F = np.zeros(n)
        for k, y in enumerate(self.years):
            F = F + self.contrib.get(y, 0.0)
            flat = flat_end if y == self.years[-1] else None
            costs, cols = self.unit_costs(y, sc["dlevel"][:, k], sc["dslope"][:, k], flat)
            for j, col in enumerate(cols):
                need = 1.0 - locked[:, col]
                take = np.clip(F / costs[:, j], 0.0, need)
                locked[:, col] += take
                F = F - take * costs[:, j]
            if k < len(self.years) - 1:
                F = F * self.growth(sc, k)
        y_end = self.years[-1]
        costs, cols = self.unit_costs(y_end, sc["dlevel"][:, -1], sc["dslope"][:, -1], flat_end)
        remaining = ((1.0 - locked[:, cols]) * costs).sum(axis=1)
        return {"wealth": F, "cost": remaining, "surplus": F - remaining, "locked": locked}


# ---------------------------------------------------------------- summaries
def summarize(surplus, cfg, liab, label, end_year):
    tail = cfg["risk"]["tail"]
    s = np.asarray(surplus)
    n = len(s)
    p = float((s >= 0).mean())
    short = np.maximum(0.0, -s)
    worst = np.sort(s)[: max(1, int(np.ceil(tail * n)))]
    row = {
        "strategy": label,
        "as_of": cfg["as_of"],
        "paths": n,
        "p_all_10_funded": p,
        "p_funded_std_error": float(np.sqrt(p * (1 - p) / n)),
        "meets_certainty_target": bool(p >= cfg["risk"]["funding_certainty_target"]),
        "expected_shortfall_unconditional": float(short.mean()),
        "expected_shortfall_given_shortfall": float(short[short > 0].mean()) if (short > 0).any() else 0.0,
        f"cvar_{int(tail * 100)}pct_surplus": float(worst.mean()),
        "surplus_mean": float(s.mean()),
    }
    for q in (0.05, 0.25, 0.5, 0.75, 0.95):
        row[f"surplus_p{int(q * 100)}"] = float(np.quantile(s, q))
    for infl in liab["inflation_rates"]:
        f = real(1.0, end_year, infl, liab["base_year"])
        row[f"surplus_mean_2026usd_infl_{infl}"] = row["surplus_mean"] * f
        row[f"surplus_p50_2026usd_infl_{infl}"] = row["surplus_p50"] * f
        row[f"expected_shortfall_2026usd_infl_{infl}"] = row["expected_shortfall_unconditional"] * f
    return row


def compare_strategies(engine, hist, n=None, seed=None):
    cfg = engine.sim
    n = n or cfg["simulations"]
    seed = cfg["seed"] if seed is None else seed
    sc = draw_scenarios(hist, cfg, n, seed, len(engine.years) - 1)
    grow, lock = engine.run_grow(sc), engine.run_lock(sc)
    end = engine.years[-1]
    table = pd.DataFrame(
        [
            summarize(lock["surplus"], cfg, engine.liab, "lock_early_treasury_ladder", end),
            summarize(grow["surplus"], cfg, engine.liab, "grow_then_buy_reserve_2033", end),
        ]
    )
    return {"table": table, "grow": grow, "lock": lock, "scenarios": sc}


def surplus_chart(grow, lock):
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots()
    for name, r in (("Lock early (Treasury ladder)", lock), ("Grow, buy reserve 2033", grow)):
        ax.hist(r["surplus"] / 1000, bins=80, density=True, histtype="step", linewidth=1.6, label=name)
    ax.axvline(0, color="#a43139", linestyle="--", label="Reserve exactly funded")
    ax.set(xlabel="Surplus after reserve, start-2033 nominal $ thousands", ylabel="Density",
           title="Surplus after reserve (negative = shortfall)")
    ax.legend()
    return fig


def build_engine(root):
    return Engine(load_sim(root), load_liabilities(root))
