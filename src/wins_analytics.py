"""WInS holdings/transactions analytics.

Five jobs, each a thin pipeline over existing modules wherever one exists:

1. ``current_weights`` + ``drift_and_trades`` — current vs IPS target weights
   (reuses ``config.portfolio`` for targets), drift, and the rebalancing
   trades needed.
2. ``ledoit_wolf_shrinkage`` + ``euler_risk_contributions`` — ex-ante
   portfolio vol from a shrunk covariance of weekly returns, and which
   holding drives that risk.
3. ``fetch_fama_french_factors`` + ``factor_regression`` — Fama-French
   5-factor + momentum regression of the portfolio's monthly returns.
4. ``bond_sleeve_profile`` — weighted bond-sleeve duration vs the reserve
   ladder's own duration (reuses ``reserve_model.reserve_schedule``).
5. ``strategic_role_notes`` — one draft paragraph per trade, built only from
   the numbers above. DRAFT TEXT — rewrite in your own words before it goes
   into Trading Notes; do not paste verbatim.

See config/wins_analytics.yaml for every numeric assumption and its source,
including the ASSUMED WInS export column schema (not yet verified against a
real WInS download).
"""

import hashlib
import io
import json
import re
import urllib.request
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from .data_provider import ticker_name
from .reserve_model import reserve_schedule


def load_wins_config(root):
    return yaml.safe_load((Path(root) / "config/wins_analytics.yaml").read_text())


# ---------------------------------------------------------------------------
# 1. Current vs target weights, drift, rebalancing trades
# ---------------------------------------------------------------------------


def parse_wins_export(holdings_path, transactions_path=None):
    """Parse a WInS holdings CSV (and optional transactions CSV).

    ASSUMED schema — see config/wins_analytics.yaml: holdings need
    ticker,quantity,price[,as_of_date]; transactions need
    date,ticker,action,quantity,price. Raises clearly if columns are missing
    rather than guessing; update this function once a real export exists.
    """
    holdings = pd.read_csv(holdings_path)
    required = {"ticker", "quantity", "price"}
    if not required.issubset(holdings.columns):
        raise ValueError(f"holdings CSV needs columns {sorted(required)}, got {list(holdings.columns)}")
    holdings = holdings.copy()
    holdings["ticker"] = holdings["ticker"].map(ticker_name)
    if (holdings.quantity < 0).any() or (holdings.price <= 0).any():
        raise ValueError("Holdings require nonnegative quantity and positive price")

    transactions = None
    if transactions_path is not None:
        transactions = pd.read_csv(transactions_path)
        required_tx = {"date", "ticker", "action", "quantity", "price"}
        if not required_tx.issubset(transactions.columns):
            raise ValueError(
                f"transactions CSV needs columns {sorted(required_tx)}, got {list(transactions.columns)}"
            )
        transactions = transactions.copy()
        transactions["ticker"] = transactions["ticker"].map(ticker_name)
        transactions["action"] = transactions["action"].str.upper()
        if not transactions["action"].isin(["BUY", "SELL"]).all():
            raise ValueError("transaction action must be BUY or SELL")
    return holdings, transactions


def current_weights(holdings):
    """Market-value weights by ticker; multiple lots of the same ticker are summed."""
    value = (holdings.quantity * holdings.price).groupby(holdings.ticker).sum()
    total = value.sum()
    if total <= 0:
        raise ValueError("Total holdings market value must be positive")
    return value / total, float(total)


def drift_and_trades(current_w, target_w, portfolio_value, drift_threshold=0.01):
    """Trade $ needed to move from current_w to target_w; positive = buy."""
    tickers = sorted(set(current_w.index) | set(target_w.index))
    cur = current_w.reindex(tickers, fill_value=0.0)
    tgt = target_w.reindex(tickers, fill_value=0.0)
    drift = tgt - cur
    trade_value = drift * portfolio_value
    action = np.where(
        drift.abs() < drift_threshold, "HOLD", np.where(drift > 0, "BUY", "SELL")
    )
    return pd.DataFrame(
        {
            "ticker": tickers,
            "current_weight": cur.to_numpy(),
            "target_weight": tgt.to_numpy(),
            "drift": drift.to_numpy(),
            "trade_value": trade_value.to_numpy(),
            "action": action,
        }
    )


# ---------------------------------------------------------------------------
# 2. Ex-ante risk: Ledoit-Wolf shrunk covariance + Euler risk contributions
# ---------------------------------------------------------------------------


def weekly_returns(data, tickers, lookback_weeks=156):
    """Weekly simple returns from Friday-sampled adjusted closes, aligned across tickers."""
    prices = pd.concat({t: data[t].prices.adjusted for t in tickers}, axis=1).sort_index()
    weekly = prices.resample("W-FRI").last().dropna()
    weekly = weekly.iloc[-lookback_weeks:] if len(weekly) > lookback_weeks else weekly
    r = weekly.pct_change(fill_method=None).dropna()
    return r


def ledoit_wolf_shrinkage(returns):
    """Ledoit & Wolf (2004) shrinkage toward the scaled-identity target mu*I,
    mu = trace(S)/N (same formulation as sklearn.covariance.LedoitWolf).
    Returns (shrunk_covariance_df, shrinkage_intensity, target_mu)."""
    x = returns.to_numpy(dtype=float)
    t, n = x.shape
    if t < 2 or n < 1:
        raise ValueError("Need at least 2 observations and 1 asset for shrinkage")
    xc = x - x.mean(axis=0)
    s = xc.T @ xc / t
    mu = float(np.trace(s) / n)
    target = mu * np.eye(n)
    d2 = float(np.sum((s - target) ** 2))
    outer = np.einsum("ti,tj->tij", xc, xc)  # T x N x N, outer[t] = x_t x_t'
    per_t_sq = np.sum((outer - s) ** 2, axis=(1, 2))
    b2 = float(per_t_sq.mean() / t)
    b2 = min(b2, d2)
    delta = 0.0 if d2 == 0 else float(np.clip(b2 / d2, 0.0, 1.0))
    shrunk = delta * target + (1 - delta) * s
    return pd.DataFrame(shrunk, index=returns.columns, columns=returns.columns), delta, mu


def euler_risk_contributions(weights, cov, periods_per_year=52):
    """Annualized portfolio vol and each holding's Euler (marginal x weight)
    risk contribution; contributions sum exactly to portfolio vol."""
    tickers = list(cov.columns)
    w = pd.Series(weights).reindex(tickers, fill_value=0.0).to_numpy()
    c = cov.to_numpy() * periods_per_year
    variance = float(w @ c @ w)
    vol = float(np.sqrt(max(variance, 0.0)))
    marginal = (c @ w) / vol if vol > 1e-12 else np.zeros(len(w))
    contribution = w * marginal
    return pd.DataFrame(
        {
            "ticker": tickers,
            "weight": w,
            "marginal_contribution": marginal,
            "risk_contribution": contribution,
            "pct_of_risk": contribution / vol if vol > 1e-12 else np.zeros(len(w)),
        }
    ), vol


# ---------------------------------------------------------------------------
# 3. Fama-French 5 + momentum factor regression
# ---------------------------------------------------------------------------

_FRENCH_DATE = re.compile(r"^\s*(\d{6})\s*,")


def _parse_french_monthly_csv(text, value_names):
    """Pull the monthly section out of a Ken French Data Library CSV: rows
    are 'YYYYMM,v1,v2,...' until the first non-matching line (the file then
    repeats the same columns annually, which is not wanted here)."""
    rows = []
    for line in text.splitlines():
        m = _FRENCH_DATE.match(line)
        if m is None:
            if rows:
                break
            continue
        parts = [p.strip() for p in line.split(",")]
        period = pd.Period(parts[0], freq="M")
        values = [float(v) / 100.0 for v in parts[1 : 1 + len(value_names)]]
        rows.append((period, *values))
    if not rows:
        raise ValueError("No monthly rows found in Fama-French CSV")
    frame = pd.DataFrame(rows, columns=["period", *value_names]).set_index("period")
    return frame


def _cached_download(url, cache_dir, name, cache_hours):
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(url.encode()).hexdigest()[:20]
    meta_path = cache_dir / f"{name}_{key}.json"
    body_path = cache_dir / f"{name}_{key}.zip"
    now = datetime.now(UTC)
    if meta_path.exists() and body_path.exists():
        meta = json.loads(meta_path.read_text())
        age_hours = (now - datetime.fromisoformat(meta["retrieved_at"])).total_seconds() / 3600
        if age_hours <= cache_hours:
            return body_path.read_bytes()
    with urllib.request.urlopen(url, timeout=30) as resp:
        body = resp.read()
    body_path.write_bytes(body)
    meta_path.write_text(json.dumps({"url": url, "retrieved_at": now.isoformat()}))
    return body


def fetch_fama_french_factors(cache_dir, five_factor_url, momentum_url, cache_hours=168):
    """Download (or reuse the cache in `cache_dir`) the Ken French 5-factor
    and momentum monthly CSVs and return one decimal-rate monthly DataFrame:
    mkt_rf, smb, hml, rmw, cma, rf, mom."""
    five = _cached_download(five_factor_url, cache_dir, "ff5", cache_hours)
    mom = _cached_download(momentum_url, cache_dir, "mom", cache_hours)
    with zipfile.ZipFile(io.BytesIO(five)) as z:
        five_text = z.read(z.namelist()[0]).decode("latin-1")
    with zipfile.ZipFile(io.BytesIO(mom)) as z:
        mom_text = z.read(z.namelist()[0]).decode("latin-1")
    five_df = _parse_french_monthly_csv(five_text, ["mkt_rf", "smb", "hml", "rmw", "cma", "rf"])
    mom_df = _parse_french_monthly_csv(mom_text, ["mom"])
    return five_df.join(mom_df, how="inner")


def monthly_portfolio_returns(data, weights):
    """Fixed-weight monthly simple return series from daily adjusted prices."""
    tickers = list(weights)
    prices = pd.concat({t: data[t].prices.adjusted for t in tickers}, axis=1).sort_index().dropna()
    monthly_prices = prices.resample("ME").last()
    w = pd.Series(weights).reindex(monthly_prices.columns, fill_value=0.0).to_numpy()
    rets = monthly_prices.pct_change(fill_method=None).dropna()
    portfolio = pd.Series(rets.to_numpy() @ w, index=rets.index)
    portfolio.index = portfolio.index.to_period("M")
    return portfolio


_FACTOR_TILTS = {
    "mkt_rf": ("equity market exposure", "below-market equity exposure"),
    "smb": ("tilted toward smaller companies", "tilted toward larger companies"),
    "hml": ("tilted toward value", "tilted toward growth"),
    "rmw": ("tilted toward more profitable companies", "tilted toward less profitable companies"),
    "cma": ("tilted toward conservative-investment firms", "tilted toward aggressive-investment firms"),
    "mom": ("tilted toward recent winners (momentum)", "tilted toward recent losers"),
}


def factor_regression(portfolio_returns, factors, min_observations=24, material_beta=0.1):
    """OLS of excess portfolio return on Mkt-RF, SMB, HML, RMW, CMA, Mom."""
    factor_cols = ["mkt_rf", "smb", "hml", "rmw", "cma", "mom"]
    joined = factors.join(portfolio_returns.rename("portfolio"), how="inner").dropna()
    if len(joined) < min_observations:
        raise ValueError(f"Only {len(joined)} common monthly observations; need {min_observations}")
    y = (joined["portfolio"] - joined["rf"]).to_numpy()
    x = np.column_stack([np.ones(len(joined)), joined[factor_cols].to_numpy()])
    coeffs, residuals, rank, _ = np.linalg.lstsq(x, y, rcond=None)
    fitted = x @ coeffs
    resid = y - fitted
    ss_res = float(np.sum(resid**2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    r_squared = 1 - ss_res / ss_tot if ss_tot > 1e-15 else None
    alpha_monthly = float(coeffs[0])
    betas = dict(zip(factor_cols, (float(c) for c in coeffs[1:]), strict=True))
    tilts = []
    for name, beta in betas.items():
        if abs(beta) < material_beta:
            continue
        positive, negative = _FACTOR_TILTS[name]
        tilts.append(f"{name}: beta {beta:+.2f} ({positive if beta > 0 else negative})")
    return {
        "alpha_monthly": alpha_monthly,
        "alpha_annualized": float((1 + alpha_monthly) ** 12 - 1),
        "betas": betas,
        "r_squared": r_squared,
        "observations": len(joined),
        "material_tilts": tilts,
        "period_start": str(joined.index.min()),
        "period_end": str(joined.index.max()),
    }


# ---------------------------------------------------------------------------
# 4. Bond sleeve duration vs the reserve ladder
# ---------------------------------------------------------------------------


def liability_duration(s):
    """Macaulay duration (years) of the reserve ladder, from reserve_model.reserve_schedule."""
    c, m = s["case"], s["model"]
    schedule = reserve_schedule(m["reserve_yield"], c["annual_payment"], c["payment_count"], c["payment_start"])
    pv = schedule.present_value
    return float((schedule.years_from_valuation * pv).sum() / pv.sum())


def bond_sleeve_profile(holdings, bond_tickers, data, s):
    """Weighted bond-sleeve effective duration vs the reserve ladder's own
    duration. `data` is ticker -> SecurityData (facts must carry a verified
    effective_duration override; unverified tickers are reported, not guessed)."""
    value = (holdings.quantity * holdings.price).groupby(holdings.ticker).sum()
    bond_value = value.reindex(bond_tickers, fill_value=0.0)
    total_bond_value = float(bond_value.sum())
    rows, missing = [], []
    weighted_duration = 0.0
    for ticker in bond_tickers:
        duration = data[ticker].facts.get("effective_duration") if ticker in data else None
        maturity = data[ticker].facts.get("weighted_avg_maturity") if ticker in data else None
        weight = float(bond_value.get(ticker, 0.0) / total_bond_value) if total_bond_value > 0 else 0.0
        if duration is None:
            missing.append(ticker)
        else:
            weighted_duration += weight * duration
        rows.append({"ticker": ticker, "weight_of_sleeve": weight, "effective_duration": duration, "weighted_avg_maturity": maturity})
    liab_duration = liability_duration(s)
    return {
        "holdings": pd.DataFrame(rows),
        "bond_sleeve_value": total_bond_value,
        "weighted_duration": weighted_duration if not missing else None,
        "missing_duration_tickers": missing,
        "liability_duration": liab_duration,
        "duration_gap": (weighted_duration - liab_duration) if not missing else None,
        "interpretation": (
            "UNAVAILABLE: duration missing a verified override for "
            + ", ".join(missing)
            if missing
            else (
                "Bond sleeve duration exceeds the liability ladder's duration: more rate-sensitive than the "
                "payments it is meant to fund."
                if weighted_duration - liab_duration > 0
                else "Bond sleeve duration is at or below the liability ladder's duration."
            )
        ),
    }


# ---------------------------------------------------------------------------
# 5. Draft strategic-role notes
# ---------------------------------------------------------------------------


def strategic_role_notes(trades, risk, bond_tickers, factor_result=None, bond_profile=None):
    """One draft paragraph per non-HOLD trade. DRAFT TEXT for Trading Notes —
    rewrite in your own words; do not paste verbatim."""
    risk_by_ticker = risk.set_index("ticker")["pct_of_risk"] if risk is not None else pd.Series(dtype=float)
    notes = []
    for row in trades.itertuples():
        if row.action == "HOLD":
            continue
        if row.ticker in bond_tickers:
            role = "reserve"
        elif row.action == "SELL" and risk_by_ticker.get(row.ticker, 0) > risk_by_ticker.mean():
            role = "risk control"
        elif row.action == "BUY":
            role = "growth"
        else:
            role = "liquidity"
        pieces = [
            f"{row.action} ${abs(row.trade_value):,.0f} of {row.ticker} "
            f"(weight {row.current_weight:.1%} -> {row.target_weight:.1%}, drift {row.drift:+.1%})."
        ]
        if row.ticker in risk_by_ticker.index:
            pieces.append(f"Currently {risk_by_ticker[row.ticker]:.1%} of portfolio risk contribution.")
        if row.ticker in bond_tickers and bond_profile is not None and bond_profile["duration_gap"] is not None:
            pieces.append(
                f"Bond sleeve duration gap vs the reserve ladder: {bond_profile['duration_gap']:+.2f} years."
            )
        if factor_result is not None and factor_result["material_tilts"]:
            pieces.append("Portfolio factor tilts: " + "; ".join(factor_result["material_tilts"]) + ".")
        notes.append(
            {
                "ticker": row.ticker,
                "action": row.action,
                "trade_value": row.trade_value,
                "strategic_role": role,
                "note": " ".join(pieces) + " [DRAFT — rewrite before Trading Notes.]",
            }
        )
    return pd.DataFrame(notes)
