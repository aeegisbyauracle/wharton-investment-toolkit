import numpy as np
import pandas as pd


def aligned_returns(data, min_observations=60):
    # Common calendar prevents a missing day becoming a multi-day observation.
    prices = pd.concat(
        {ticker: d.prices.adjusted for ticker, d in data.items()}, axis=1
    ).sort_index()
    r = prices.pct_change(fill_method=None).replace([np.inf, -np.inf], np.nan).dropna()
    if len(r) < min_observations:
        raise ValueError(f"Only {len(r)} common daily observations; need {min_observations}")
    return r


def portfolio_stats(r, weights, risk_free):
    w = pd.Series(weights).reindex(r.columns, fill_value=0).to_numpy()
    if not np.isclose(w.sum(), 1) or (w < 0).any():
        raise ValueError("Weights must sum to 1")
    cov = r.cov().to_numpy() * 252
    vol = float(np.sqrt(w @ cov @ w))
    mean = float(r.mean().to_numpy() @ w * 252)
    asset_vol = np.sqrt(np.diag(cov))
    component = w * (cov @ w) / vol if vol > 0 else np.zeros(len(w))
    rf_daily = (1 + risk_free) ** (1 / 252) - 1
    return {
        "annualized_historical_arithmetic_return": mean,
        "volatility": vol,
        "sharpe": (mean - rf_daily * 252) / vol if vol > 1e-12 else None,
        "diversification_ratio": float(w @ asset_vol / vol) if vol > 0 else None,
        "weight_hhi": float(w @ w),
        "max_holding_weight": float(w.max()),
        "component_volatility": dict(zip(r.columns, component, strict=True)),
        "weights": dict(zip(r.columns, w, strict=True)),
    }


def overlap(a, b):
    h1, h2 = a.facts.get("holdings"), b.facts.get("holdings")
    if not h1 or not h2:
        return {"overlap": None, "status": "unavailable"}
    complete = a.facts.get("holdings_complete", False) and b.facts.get("holdings_complete", False)
    return {
        "overlap": sum(min(v, h2.get(k, 0)) for k, v in h1.items()),
        "status": "full holdings overlap" if complete else "partial holdings overlap LOWER BOUND",
        "first_coverage": sum(h1.values()),
        "second_coverage": sum(h2.values()),
    }


def exposure(weights, data, field):
    result = {}
    covered = 0.0
    for ticker, weight in weights.items():
        values = data[ticker].facts.get(field)
        # Stock domicile is not revenue geography; keep it separate, never infer it.
        if not values:
            continue
        covered += weight * sum(values.values())
        for label, x in values.items():
            result[label] = result.get(label, 0) + weight * x
    return {
        "weights": result,
        "coverage": covered,
        "unmapped_weight": max(0, 1 - covered),
    }


def analyze(data, weights, risk_free, candidate=None, candidate_weight=0.05, min_observations=60):
    if candidate and not 0 < candidate_weight < 1:
        raise ValueError("Candidate weight must be between 0 and 1")
    r = aligned_returns(data, min_observations)
    before = portfolio_stats(r, weights, risk_free)
    out = {
        "before": before,
        "observations": len(r),
        "period_start": str(r.index.min().date()),
        "period_end": str(r.index.max().date()),
    }
    out["before_exposures"] = {f: exposure(weights, data, f) for f in ("sectors", "geography")}
    if candidate:
        after_weights = {k: v * (1 - candidate_weight) for k, v in weights.items()}
        after_weights[candidate] = after_weights.get(candidate, 0) + candidate_weight
        after = portfolio_stats(r, after_weights, risk_free)
        corr = r.corr()[candidate]
        existing = pd.Series(weights).reindex(r.columns, fill_value=0)
        out.update(
            after=after,
            volatility_change=after["volatility"] - before["volatility"],
            diversification_change=after["diversification_ratio"] - before["diversification_ratio"],
            sharpe_change=after["sharpe"] - before["sharpe"]
            if after["sharpe"] is not None and before["sharpe"] is not None
            else None,
            candidate_correlation_with_holdings={k: float(corr[k]) for k in weights},
            average_correlation=float(corr.reindex(list(weights)).mean()),
            weighted_average_correlation=float(corr @ existing),
            portfolio_correlation=float(r[candidate].corr(r @ existing)),
            candidate_component_volatility=float(after["component_volatility"][candidate]),
            holdings_overlap={
                k: overlap(data[candidate], data[k]) for k in weights if k != candidate
            },
            after_exposures={f: exposure(after_weights, data, f) for f in ("sectors", "geography")},
        )
    return out
