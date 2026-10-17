"""Percentile-rank scoring (stocks, growth ETFs, bond-sleeve ETFs) and weight sensitivity.

Rules: percentile ranks within sector; winsorize 1/99 before ranking; missing inputs stay NaN and
are never filled with zero; categories average only the components that exist; the total
renormalises over available categories and is withheld below min_coverage.
Output scores are 0-100, higher = better. This is evidence, not a recommendation.
"""

import math
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.stats import rankdata

STOCK_CATEGORIES = ["risk", "quality", "valuation", "portfolio_fit", "technical"]


def load_model(root):
    cfg = yaml.safe_load((Path(root) / "config/scoring_model.yaml").read_text())
    for key in ("stock_weights", "etf_growth_weights", "etf_bond_weights"):
        total = sum(cfg[key].values())
        if not math.isclose(total, 1.0, abs_tol=1e-9):
            raise ValueError(f"{key} must sum to 1, got {total}")
    if not cfg.get("as_of"):
        raise ValueError("scoring_model.yaml requires an as_of date")
    return cfg


def winsorize(s, lo=0.01, hi=0.99):
    """Clip to the [lo, hi] quantiles of the non-NaN values; NaN stays NaN."""
    s = pd.Series(s, dtype=float)
    valid = s.dropna()
    if valid.empty:
        return s
    return s.clip(valid.quantile(lo), valid.quantile(hi))


def pct_rank(s, higher_is_better=True):
    """Percentile in [0, 1] (average ties); NaN stays NaN; fewer than 2 valid values -> NaN."""
    s = pd.Series(s, dtype=float)
    out = pd.Series(np.nan, index=s.index)
    valid = s.dropna()
    if len(valid) < 2:
        return out
    ranks = rankdata(valid.to_numpy() if higher_is_better else -valid.to_numpy())
    out.loc[valid.index] = (ranks - 1) / (len(valid) - 1)
    return out


def grouped_rank(values, groups, cfg, higher_is_better=True):
    """Winsorize then percentile-rank within each group; small groups use the whole universe.
    Returns (ranks, fell_back) where fell_back flags rows ranked against the universe."""
    lo, hi = cfg["method"]["winsorize"]
    values = pd.Series(values, dtype=float)
    out = pd.Series(np.nan, index=values.index)
    fell_back = pd.Series(False, index=values.index)
    universe = None
    for _, idx in groups.groupby(groups).groups.items():
        idx = list(idx)
        if values.loc[idx].notna().sum() >= cfg["method"]["min_sector_size"]:
            out.loc[idx] = pct_rank(winsorize(values.loc[idx], lo, hi), higher_is_better)
        else:
            if universe is None:
                universe = pct_rank(winsorize(values, lo, hi), higher_is_better)
            out.loc[idx] = universe.loc[idx]
            fell_back.loc[idx] = True
    return out, fell_back


def composite(parts):
    """Mean of the available component ranks per row (NaN only if every component is NaN)."""
    return pd.concat(parts, axis=1).mean(axis=1, skipna=True)


def _total(cat_scores, weights, min_coverage):
    w = pd.Series(weights)
    avail = cat_scores[list(w.index)].notna()
    coverage = avail.mul(w, axis=1).sum(axis=1)
    weighted = cat_scores[list(w.index)].fillna(0).mul(w, axis=1).sum(axis=1)  # fill ONLY masks
    observed = (weighted / coverage.where(coverage > 0)).rename("observed_score")
    total = observed.where(coverage >= min_coverage)
    return total, observed, coverage


def score_stocks(df, cfg):
    """df columns: ticker, sector, roe, profit_margin, debt_to_equity, fcf_yield, forward_pe,
    volatility, vol_change (lower better), price_to_sma200 (lower better), book_equity (optional).
    Returns one row per ticker with 0-100 category scores, total, coverage and flags."""
    df = df.reset_index(drop=True).copy()
    sector = df["sector"].fillna("unknown").str.lower().str.replace(" ", "_")
    fin = sector.isin(cfg["method"]["financial_sectors"])
    equity = df.get("book_equity", pd.Series(np.nan, index=df.index))
    neg_equity = (equity <= 0) | (df["debt_to_equity"] < 0)

    roe = df["roe"].where(~neg_equity)  # negative-equity ROE is meaningless: excluded (NaN)
    # Negative equity = maximally levered: known-bad, ranked worst on leverage (not a missing fill).
    de = df["debt_to_equity"].where(~neg_equity, np.inf)
    de = de.where(~fin)  # D/E is not comparable for financials
    fcf = df["fcf_yield"].where(~fin)  # FCF yield is not meaningful for financials
    fpe = df["forward_pe"]
    # Earnings yield is the inverse P/E; non-positive forward P/E (losses) ranks worst.
    ey = (1.0 / fpe).where(fpe > 0)
    ey = ey.where(~(fpe <= 0), -np.inf)

    def gr(v, better=True):
        finite = v.replace([np.inf, -np.inf], np.nan)
        r, fb = grouped_rank(finite, sector, cfg, better)
        # re-apply the known-bad extremes after ranking so they are not silently NaN
        worst = v.isin([np.inf]) if better is False else v.isin([-np.inf])
        r = r.where(~worst, 0.0)
        return r, fb

    r_roe, fb1 = gr(roe)
    r_pm, _ = gr(df["profit_margin"])
    r_de, _ = gr(de, better=False)
    r_fcf, _ = gr(fcf)
    r_ey, _ = gr(ey)
    r_vol, _ = gr(df["volatility"], better=False)
    r_fit, _ = gr(df["vol_change"], better=False)
    r_tech, _ = gr(df["price_to_sma200"], better=False)
    cats = pd.DataFrame(
        {
            "risk": r_vol,
            "quality": composite([r_roe, r_pm, r_de]),
            "valuation": composite([r_fcf, r_ey]),
            "portfolio_fit": r_fit,
            "technical": r_tech,
        }
    )
    cats = cats * 100
    total, observed, coverage = _total(cats, cfg["stock_weights"], cfg["method"]["min_coverage"])
    out = pd.concat([df[["ticker", "sector"]], cats.add_suffix("_score")], axis=1)
    out["total_score"] = total
    out["observed_score"] = observed
    out["coverage"] = coverage
    out["negative_equity"] = neg_equity
    out["financials_special_case"] = fin
    out["sector_rank_fallback"] = fb1
    return out


def maturity_alignment(maturity_years, cfg, as_of):
    """100 inside the 2033-2042 window, linear decay to 0 at tolerance_years outside; NaN stays NaN."""
    lo_year, hi_year = cfg["bond_alignment"]["target_years"]
    tol = cfg["bond_alignment"]["tolerance_years"]
    d = date.fromisoformat(as_of) if isinstance(as_of, str) else as_of
    lo = (date(lo_year, 1, 1) - d).days / 365.25
    hi = (date(hi_year, 1, 1) - d).days / 365.25
    m = pd.Series(maturity_years, dtype=float)
    dist = np.maximum(np.maximum(lo - m, m - hi), 0)
    return (100 * (1 - dist / tol)).clip(lower=0).where(m.notna())


def score_etfs(df, cfg, sleeve, as_of):
    """df columns: ticker, expense_ratio, top10_concentration, volatility, aum, vol_change,
    and client_alignment (1-5 team rating, growth) or maturity_years (bond).
    Percentile ranks are within the supplied peer set (one sleeve at a time)."""
    df = df.reset_index(drop=True).copy()
    weights = cfg["etf_growth_weights" if sleeve == "growth" else "etf_bond_weights"]
    one = pd.Series("peer", index=df.index)
    big = {"method": {**cfg["method"], "min_sector_size": 2}}

    def gr(v, better=True):
        return grouped_rank(v, one, big, better)[0] * 100

    if sleeve == "growth":
        align = ((df["client_alignment"] - 1) / 4 * 100).clip(0, 100)
    else:
        align = maturity_alignment(df["maturity_years"], cfg, as_of)
    cats = pd.DataFrame(
        {
            "cost": gr(df["expense_ratio"], False),
            "diversification": gr(df["top10_concentration"], False),
            "risk": gr(df["volatility"], False),
            "liquidity": gr(df["aum"]),
            "portfolio_fit": gr(df["vol_change"], False),
            "client_alignment": align,
        }
    )
    total, observed, coverage = _total(cats, weights, cfg["method"]["min_coverage"])
    out = pd.concat([df[["ticker"]], cats.add_suffix("_score")], axis=1)
    out["total_score"], out["observed_score"], out["coverage"] = total, observed, coverage
    out["sleeve"] = sleeve
    return out


def weight_sensitivity(scores, weights, seed, draws=5000, concentration=50, top_n=5):
    """Dirichlet(concentration * base weights) draws; reports how often each pick is top-N.
    scores: DataFrame indexed by ticker, columns = categories (0-100, NaN allowed).
    Missing categories are excluded per row and the draw's weights renormalised over the rest."""
    cats = list(weights)
    base = np.array([weights[c] for c in cats])
    rng = np.random.default_rng(seed)
    w = rng.dirichlet(concentration * base, size=draws)  # (draws, k); rows sum to 1
    s = scores[cats].to_numpy(dtype=float)  # (n, k)
    mask = ~np.isnan(s)
    filled = np.where(mask, s, 0.0)
    num = w @ filled.T  # (draws, n)
    den = w @ mask.T.astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        totals = np.where(den > 0, num / den, np.nan)
    totals = np.where(np.isnan(totals), -np.inf, totals)
    n = len(scores)
    k = min(top_n, n)
    order = np.argsort(-totals, axis=1)[:, :k]
    hits = np.zeros(n)
    for col in range(k):
        np.add.at(hits, order[:, col], 1)
    base_total = (filled @ base) / (mask @ base).clip(min=1e-12)
    out = pd.DataFrame(
        {
            "ticker": list(scores.index),
            "base_score": base_total,
            f"top{top_n}_frequency": hits / draws,
        }
    )
    out["base_rank"] = out["base_score"].rank(ascending=False, method="min")
    return out.sort_values(f"top{top_n}_frequency", ascending=False).reset_index(drop=True)
