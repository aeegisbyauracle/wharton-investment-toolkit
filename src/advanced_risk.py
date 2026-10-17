"""Advanced risk and return-assumption evidence.

Four jobs, all evidence for a human to read (never a trade signal):

1. ``tail_diagnostics`` — skewness, excess kurtosis, historical vs Gaussian vs
   Cornish-Fisher VaR, and the Calmar ratio.
2. ``fit_garch11`` — GARCH(1,1) maximum-likelihood fit and a forward-looking
   volatility forecast, next to trailing vol.
3. ``black_litterman`` — market-implied (reverse-optimized) returns blended
   with explicit, sourced, confidence-weighted views.
4. ``mean_cvar_frontier`` / ``michaud_frontier`` — constrained efficient
   frontiers (mean-CVaR; resampled mean-variance) under position caps and
   sleeve bounds. Frontiers are shown as a curve, not as a pick.

Every numeric assumption lives in config/advanced_risk.yaml.
"""

import numpy as np
import pandas as pd
import yaml
from scipy import stats
from scipy.optimize import linprog, minimize

from .risk_metrics import cornish_fisher_var

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

REQUIRED_VIEW_FIELDS = ("assets", "return", "confidence", "source", "as_of")


def load_advanced_config(root):
    cfg = yaml.safe_load((root / "config/advanced_risk.yaml").read_text())
    for view in cfg["black_litterman"].get("views") or []:
        missing = [f for f in REQUIRED_VIEW_FIELDS if f not in view]
        if missing:
            raise ValueError(f"Black-Litterman view needs {missing} (provenance is required)")
        if not 0 < view["confidence"] <= 1:
            raise ValueError("View confidence must be in (0, 1]")
    return cfg


# ---------------------------------------------------------------------------
# 1. Fat-tail diagnostics + Calmar
# ---------------------------------------------------------------------------


def calmar_ratio(annual_return, max_drawdown):
    if annual_return is None or max_drawdown is None or abs(max_drawdown) < 1e-12:
        return None
    return float(annual_return / abs(max_drawdown))


def tail_diagnostics(returns, confidence=0.95, min_observations=60):
    """Distribution-shape diagnostics for a return series at its own frequency
    (VaR is per-period, not annualized)."""
    r = pd.Series(returns, dtype=float).dropna()
    out = dict.fromkeys(
        ["skewness", "excess_kurtosis", "historical_var", "gaussian_var", "cornish_fisher_var"]
    )
    out["observations"] = len(r)
    if len(r) < min_observations:
        return out
    mean, std = float(r.mean()), float(r.std(ddof=1))
    skew = float(stats.skew(r, bias=False))
    kurt = float(stats.kurtosis(r, fisher=True, bias=False))
    out.update(
        skewness=skew,
        excess_kurtosis=kurt,
        historical_var=float(-r.quantile(1 - confidence)),
        gaussian_var=float(-(mean + stats.norm.ppf(1 - confidence) * std)),
        cornish_fisher_var=cornish_fisher_var(mean, std, skew, kurt, confidence),
    )
    return out


# ---------------------------------------------------------------------------
# 2. GARCH(1,1)
# ---------------------------------------------------------------------------

_GARCH_SCALE = 100.0  # fit in percent returns; keeps omega away from the optimizer's tolerance


def _garch_variance_path(eps, omega, alpha, beta):
    sigma2 = np.empty(len(eps) + 1)
    sigma2[0] = eps.var()
    for t in range(len(eps)):
        sigma2[t + 1] = omega + alpha * eps[t] ** 2 + beta * sigma2[t]
    return sigma2


def fit_garch11(returns, horizon_days=21, periods_per_year=252, min_observations=500):
    """Gaussian-QMLE GARCH(1,1) on demeaned returns, with the closed-form
    multi-step variance forecast. Returns None-valued fit if data is too short."""
    r = pd.Series(returns, dtype=float).dropna()
    out = {
        "observations": len(r),
        "converged": False,
        "omega": None,
        "alpha": None,
        "beta": None,
        "persistence": None,
        "long_run_vol": None,
        "forecast_vol": None,
        "trailing_vol": float(r.std(ddof=1) * np.sqrt(periods_per_year)) if len(r) > 1 else None,
        "horizon_days": horizon_days,
    }
    if len(r) < min_observations:
        return out
    eps = (r - r.mean()).to_numpy() * _GARCH_SCALE
    var0 = float(eps.var())

    def nll(p):
        omega, alpha, beta = p
        if alpha + beta >= 0.9999:
            return 1e10
        s2 = _garch_variance_path(eps, omega, alpha, beta)[:-1]
        return 0.5 * float(np.sum(np.log(s2) + eps**2 / s2))

    best = None
    for a0, b0 in ((0.05, 0.90), (0.10, 0.80), (0.03, 0.95)):
        x0 = [var0 * (1 - a0 - b0), a0, b0]
        res = minimize(
            nll, x0, method="L-BFGS-B", bounds=[(1e-8, None), (1e-6, 0.5), (1e-6, 0.9998)]
        )
        if best is None or res.fun < best.fun:
            best = res
    omega, alpha, beta = (float(x) for x in best.x)
    persistence = alpha + beta
    out.update(
        converged=bool(best.success and persistence < 0.9999),
        omega=omega,
        alpha=alpha,
        beta=beta,
        persistence=persistence,
    )
    long_run = omega / (1 - persistence)
    next_var = _garch_variance_path(eps, omega, alpha, beta)[-1]
    steps = np.arange(horizon_days)
    path = long_run + persistence**steps * (next_var - long_run)
    out["long_run_vol"] = float(np.sqrt(long_run) / _GARCH_SCALE * np.sqrt(periods_per_year))
    out["forecast_vol"] = float(np.sqrt(path.mean()) / _GARCH_SCALE * np.sqrt(periods_per_year))
    return out


# ---------------------------------------------------------------------------
# 3. Black-Litterman
# ---------------------------------------------------------------------------


def implied_returns(cov_annual, market_weights, risk_aversion):
    """Reverse optimization: pi = delta * Sigma * w_mkt."""
    w = np.asarray(market_weights, dtype=float)
    return risk_aversion * (np.asarray(cov_annual) @ w)


def _view_matrices(views, tickers):
    p = np.zeros((len(views), len(tickers)))
    q = np.zeros(len(views))
    for k, v in enumerate(views):
        unknown = set(v["assets"]) - set(tickers)
        if unknown:
            raise ValueError(f"View references tickers outside the portfolio: {sorted(unknown)}")
        for ticker, coef in v["assets"].items():
            p[k, tickers.index(ticker)] = coef
        q[k] = v["return"]
    return p, q


def black_litterman(cov_annual, market_weights, views, tau, risk_aversion):
    """Posterior expected returns (annual).

    View uncertainty follows the Idzorek (2005) confidence convention:
    omega_k = (1/c_k - 1) * tau * p_k' Sigma p_k, so confidence 1 pins the
    posterior to the view and confidence -> 0 ignores it.
    Returns (posterior_mu, prior_pi, table) with one row per view.
    """
    tickers = list(cov_annual.columns)
    sigma = cov_annual.to_numpy()
    pi = implied_returns(sigma, market_weights, risk_aversion)
    if not views:
        return pi.copy(), pi, pd.DataFrame()
    p, q = _view_matrices(views, tickers)
    conf = np.array([v["confidence"] for v in views], dtype=float)
    tau_sigma = tau * sigma
    view_var = np.einsum("ki,ij,kj->k", p, tau_sigma, p)
    omega = np.diag(np.maximum((1 / conf - 1) * view_var, 1e-12 * np.maximum(view_var, 1e-12)))
    gain = tau_sigma @ p.T @ np.linalg.inv(p @ tau_sigma @ p.T + omega)
    posterior = pi + gain @ (q - p @ pi)
    table = pd.DataFrame(
        {
            "view": [" + ".join(f"{c:+g}*{t}" for t, c in v["assets"].items()) for v in views],
            "view_return": q,
            "prior_implied": p @ pi,
            "posterior": p @ posterior,
            "confidence": conf,
            "source": [v["source"] for v in views],
            "as_of": [str(v["as_of"]) for v in views],
        }
    )
    return posterior, pi, table


# ---------------------------------------------------------------------------
# 4. Constrained frontiers: mean-CVaR (Rockafellar-Uryasev) and Michaud
# ---------------------------------------------------------------------------


def build_constraints(portfolio, max_weight, sleeve_tolerance):
    """Per-position bounds and role-sleeve bounds, centred on the configured
    portfolio's sleeve weights +/- tolerance. Placeholder for IPS limits."""
    tickers = list(portfolio.ticker)
    bounds = [(0.0, max_weight)] * len(tickers)
    sleeves = []
    for role, group in portfolio.groupby("role"):
        centre = float(group.weight.sum())
        mask = np.array([t in set(group.ticker) for t in tickers], dtype=float)
        sleeves.append((role, mask, max(0.0, centre - sleeve_tolerance), centre + sleeve_tolerance))
    return tickers, bounds, sleeves


def _linprog_extra(n_extra, sleeves, n):
    """Sleeve rows as A_ub x <= b_ub (both sides), padded for LP auxiliaries."""
    a_rows, b_rows = [], []
    for _, mask, lo, hi in sleeves:
        row = np.concatenate([mask, np.zeros(n_extra)])
        a_rows += [row, -row]
        b_rows += [hi, -lo]
    return np.array(a_rows), np.array(b_rows)


def _min_cvar_lp(scen, mu_w, bounds, sleeves, alpha, target=None):
    """min CVaR_alpha(w) s.t. sum w = 1, optional w'mu >= target, bounds, sleeves.
    Variables: [w (n), zeta, u (T)]. Returns (w, cvar) or None if infeasible."""
    t, n = scen.shape
    c = np.concatenate([np.zeros(n), [1.0], np.full(t, 1 / ((1 - alpha) * t))])
    # u_t >= -scen_t w - zeta   ->   -scen_t w - zeta - u_t <= 0
    a_tail = np.hstack([-scen, -np.ones((t, 1)), -np.eye(t)])
    a_sl, b_sl = _linprog_extra(1 + t, sleeves, n)
    a_ub, b_ub = [a_tail, a_sl], [np.zeros(t), b_sl]
    if target is not None:
        a_ub.append(np.concatenate([-mu_w, np.zeros(1 + t)])[None, :])
        b_ub.append([-target])
    a_eq = np.concatenate([np.ones(n), np.zeros(1 + t)])[None, :]
    res = linprog(
        c,
        A_ub=np.vstack(a_ub),
        b_ub=np.concatenate(b_ub),
        A_eq=a_eq,
        b_eq=[1.0],
        bounds=[*bounds, (None, None), *[(0, None)] * t],
        method="highs",
    )
    return (res.x[:n], float(res.fun)) if res.status == 0 else None


def _max_return_lp(mu, bounds, sleeves):
    n = len(mu)
    a_sl, b_sl = _linprog_extra(0, sleeves, n)
    res = linprog(
        -mu,
        A_ub=a_sl,
        b_ub=b_sl,
        A_eq=np.ones((1, n)),
        b_eq=[1.0],
        bounds=bounds,
        method="highs",
    )
    return float(-res.fun) if res.status == 0 else None


def mean_cvar_frontier(
    returns, mu_annual, portfolio, constraints, alpha=0.95, points=15, periods_per_year=52
):
    """Efficient frontier minimizing historical-scenario CVaR for each target return.

    Scenarios keep the historical *shape* of the weekly return distribution
    (tails, co-movement) but are re-centred on ``mu_annual`` (e.g. the
    Black-Litterman posterior) so the frontier reflects the stated return
    assumptions, not the sample mean.
    """
    tickers, bounds, sleeves = constraints
    mu_w = np.asarray(mu_annual, dtype=float) / periods_per_year
    x = returns[tickers].to_numpy(dtype=float)
    scen = x - x.mean(axis=0) + mu_w
    start = _min_cvar_lp(scen, mu_w, bounds, sleeves, alpha)
    top = _max_return_lp(mu_w, bounds, sleeves)
    if start is None or top is None:
        raise ValueError("Constraints are infeasible; loosen position caps or sleeve bounds")
    lo = float(start[0] @ mu_w)
    rows = []
    for target in np.linspace(lo, max(top, lo), points):
        sol = _min_cvar_lp(scen, mu_w, bounds, sleeves, alpha, target - 1e-12)
        if sol is None:
            continue
        w, cvar = sol
        w = np.clip(w, 0.0, None)  # LP solver noise (~-1e-8) below the zero bound
        w = w / w.sum()
        rows.append(
            {
                "expected_return": float(w @ mu_w * periods_per_year),
                "cvar_weekly": cvar,
                **dict(zip(tickers, w, strict=True)),
            }
        )
    return pd.DataFrame(rows)


def evaluate_portfolio(returns, weights, mu_annual, alpha=0.95, periods_per_year=52):
    """Same scenario basis as ``mean_cvar_frontier``, for the configured weights."""
    tickers = list(returns.columns)
    w = pd.Series(weights).reindex(tickers, fill_value=0.0).to_numpy()
    mu_w = np.asarray(mu_annual, dtype=float) / periods_per_year
    x = returns.to_numpy(dtype=float)
    pnl = (x - x.mean(axis=0) + mu_w) @ w
    cutoff = np.quantile(pnl, 1 - alpha)
    return {
        "expected_return": float(w @ mu_w * periods_per_year),
        "cvar_weekly": float(-pnl[pnl <= cutoff].mean()),
    }


def _min_variance_at_target(mu, cov, bounds, sleeves, target, w0):
    n = len(mu)
    cons = [
        {"type": "eq", "fun": lambda w: w.sum() - 1, "jac": lambda w: np.ones(n)},
        {"type": "ineq", "fun": lambda w: w @ mu - target, "jac": lambda w: mu},
    ]
    for _, mask, lo, hi in sleeves:
        cons.append({"type": "ineq", "fun": lambda w, m=mask, b=lo: w @ m - b, "jac": lambda w, m=mask: m})
        cons.append({"type": "ineq", "fun": lambda w, m=mask, b=hi: b - w @ m, "jac": lambda w, m=mask: -m})
    # analytic jac is required: finite-difference SLSQP stalls at the start point
    res = minimize(
        lambda w: w @ cov @ w,
        w0,
        jac=lambda w: 2 * cov @ w,
        method="SLSQP",
        bounds=bounds,
        constraints=cons,
        options={"maxiter": 200, "ftol": 1e-12},
    )
    return res.x if res.success else None


def _mv_frontier_weights(mu, cov, bounds, sleeves, points):
    n = len(mu)
    top = _max_return_lp(mu, bounds, sleeves)
    w0 = np.full(n, 1 / n)
    low_sol = _min_variance_at_target(mu, cov, bounds, sleeves, -1e9, w0)
    if low_sol is None or top is None:
        return None
    sols = []
    for target in np.linspace(float(low_sol @ mu), top - 1e-9, points):
        w = _min_variance_at_target(mu, cov, bounds, sleeves, target, low_sol)
        if w is None:
            return None
        sols.append(w)
    return np.array(sols)


def michaud_frontier(
    mu_annual,
    cov_annual,
    n_obs,
    portfolio,
    constraints,
    resamples=200,
    points=10,
    seed=2026,
):
    """Michaud (1998) resampled efficient frontier.

    Draws ``resamples`` return histories of length ``n_obs`` from
    N(mu, Sigma), re-estimates mu/Sigma on each, traces a constrained
    mean-variance frontier per draw, and averages weights across draws at
    equal frontier rank. Averaging damps the estimation-error-driven
    corner solutions plain mean-variance produces.
    """
    tickers, bounds, sleeves = constraints
    mu = np.asarray(mu_annual, dtype=float)
    cov = cov_annual.loc[tickers, tickers].to_numpy()
    rng = np.random.default_rng(seed)
    stacks = []
    for _ in range(resamples):
        sample = rng.multivariate_normal(mu, cov, size=n_obs)
        w = _mv_frontier_weights(sample.mean(axis=0), np.cov(sample, rowvar=False), bounds, sleeves, points)
        if w is not None:
            stacks.append(w)
    if not stacks:
        raise ValueError("Every resample failed; constraints may be infeasible")
    avg = np.mean(stacks, axis=0)
    rows = []
    for w in avg:
        rows.append(
            {
                "expected_return": float(w @ mu),
                "volatility": float(np.sqrt(w @ cov @ w)),
                **dict(zip(tickers, w, strict=True)),
            }
        )
    return pd.DataFrame(rows), len(stacks)
