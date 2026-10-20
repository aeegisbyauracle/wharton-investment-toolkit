"""Historical descriptive statistics, with decimal returns and signed loss VaR."""

import numpy as np
import pandas as pd
from scipy import stats


def returns(prices):
    p = pd.Series(prices, dtype=float)
    if (p.dropna() <= 0).any():
        raise ValueError("Prices must be positive")
    return p.pct_change(fill_method=None).replace([np.inf, -np.inf], np.nan).dropna()


def drawdown(prices):
    p = pd.Series(prices, dtype=float).dropna()
    return float((p / p.cummax() - 1).min()) if len(p) else None


def annual_return(prices, years):
    p = prices.dropna().sort_index()
    if len(p) < 2:
        return None
    target = p.index[-1] - pd.DateOffset(years=years)
    prior = p.loc[p.index <= target]
    if prior.empty or (target - prior.index[-1]).days > 7:
        return None
    elapsed = (p.index[-1] - prior.index[-1]).days / 365.25
    return float((p.iloc[-1] / prior.iloc[-1]) ** (1 / elapsed) - 1)


def cornish_fisher_var(mean, std, skew, excess_kurt, confidence=0.95):
    """Loss-positive VaR with the Cornish-Fisher expansion of the normal quantile."""
    z = stats.norm.ppf(1 - confidence)
    z_cf = (
        z
        + (z**2 - 1) * skew / 6
        + (z**3 - 3 * z) * excess_kurt / 24
        - (2 * z**3 - 5 * z) * skew**2 / 36
    )
    return float(-(mean + z_cf * std))


def metrics(prices, benchmark=None, risk_free=0.035, confidence=0.95, min_observations=60):
    p = pd.Series(prices, dtype=float).dropna()
    r = returns(prices)
    out = {f"return_{y}y": annual_return(prices, y) for y in (1, 3, 5)}
    names = [
        "volatility",
        "beta",
        "max_drawdown",
        "downside_deviation",
        "sharpe",
        "sortino",
        "var",
        "cvar",
        "calmar",
        "skewness",
        "excess_kurtosis",
        "cornish_fisher_var",
    ]
    out.update(dict.fromkeys(names))
    out["observations"] = len(r)
    if len(r) < min_observations:
        return out
    rf = (1 + risk_free) ** (1 / 252) - 1
    excess = r - rf
    vol = r.std(ddof=1) * np.sqrt(252)
    downside = np.sqrt(np.mean(np.minimum(excess, 0) ** 2)) * np.sqrt(252)
    cutoff = r.quantile(1 - confidence)
    out.update(
        volatility=float(vol),
        max_drawdown=drawdown(prices),
        downside_deviation=float(downside),
        sharpe=float(excess.mean() * 252 / vol) if vol > 1e-12 else None,
        sortino=float(excess.mean() * 252 / downside) if downside > 1e-12 else None,
        var=float(-cutoff),
        cvar=float(-r[r <= cutoff].mean()),
    )
    max_dd = out["max_drawdown"]
    years = (p.index[-1] - p.index[0]).days / 365.25
    if years > 0 and max_dd is not None and abs(max_dd) > 1e-12:
        cagr = (p.iloc[-1] / p.iloc[0]) ** (1 / years) - 1
        out["calmar"] = float(cagr / abs(max_dd))
    skew = float(stats.skew(r, bias=False))
    kurt = float(stats.kurtosis(r, fisher=True, bias=False))
    out.update(
        skewness=skew,
        excess_kurtosis=kurt,
        cornish_fisher_var=cornish_fisher_var(r.mean(), r.std(ddof=1), skew, kurt, confidence),
    )
    if benchmark is not None:
        aligned = pd.concat(
            [r.rename("a"), returns(benchmark).rename("b")], axis=1, sort=True
        ).dropna()
        if len(aligned) >= min_observations and aligned.b.var() > 1e-15:
            out["beta"] = float(aligned.cov().iloc[0, 1] / aligned.b.var())
    return out


def allocation(
    stock_weight,
    stock_return,
    bond_return,
    stock_volatility,
    bond_volatility,
    correlation,
    risk_free_rate,
):
    w = stock_weight
    mu = w * stock_return + (1 - w) * bond_return
    vol = np.sqrt(
        (w * stock_volatility) ** 2
        + ((1 - w) * bond_volatility) ** 2
        + 2 * w * (1 - w) * correlation * stock_volatility * bond_volatility
    )
    return {
        "stock_weight": float(w),
        "expected_return": float(mu),
        "volatility": float(vol),
        "sharpe": float((mu - risk_free_rate) / vol) if vol > 0 else None,
    }
