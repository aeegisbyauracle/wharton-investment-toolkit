"""Walk-forward portfolio simulation.

Two modes, both walking forward day by day through realized historical prices
with no lookahead:

``simulate`` — fixed target weights allocated once, reset on calendar
rebalance dates. No forecast, no optimization, no automatic buy/sell signal.

``refit_walk_forward`` — the stronger form of walk-forward: weights are
re-optimized (minimum-variance) on a rolling formation window using only data
strictly before each test window, then held through that test window with no
further rebalancing. Folds roll forward and compound into one stitched
equity curve, mirroring a classic train-then-test-out-of-sample backtest.
"""

import numpy as np
import pandas as pd

from .risk_metrics import metrics as risk_profile


def price_matrix(data, tickers):
    prices = pd.concat({t: data[t].prices.adjusted for t in tickers}, axis=1).sort_index()
    return prices.dropna()


def drift_path(prices, weights, rebalance_day=None, start_value=10000.0):
    """Equity curve for `weights` held from day 0, drifting with realized
    returns and resetting to `weights` wherever `rebalance_day` is True."""
    rets = prices.pct_change(fill_method=None).replace([np.inf, -np.inf], np.nan)
    if rets.iloc[1:].isna().any().any():
        raise ValueError("Missing daily return within the simulated window")
    asset_rets = rets.fillna(0.0).to_numpy()
    if rebalance_day is None:
        rebalance_day = np.zeros(len(prices), dtype=bool)

    w0 = np.asarray(weights, dtype=float)
    cur_w = w0.copy()
    value = start_value
    values = [start_value]
    for i in range(1, len(prices)):
        r = asset_rets[i]
        p_ret = float(cur_w @ r)
        value *= 1 + p_ret
        cur_w = cur_w * (1 + r) / (1 + p_ret) if 1 + p_ret != 0 else w0.copy()
        if rebalance_day[i]:
            cur_w = w0.copy()
        values.append(value)
    return pd.Series(values, index=prices.index)


def equity_summary(series, risk_free, min_observations):
    years = (series.index[-1] - series.index[0]).days / 365.25
    profile = risk_profile(series, risk_free=risk_free, min_observations=min_observations)
    return {
        "start_value": float(series.iloc[0]),
        "final_value": float(series.iloc[-1]),
        "total_return": float(series.iloc[-1] / series.iloc[0] - 1),
        "cagr": float((series.iloc[-1] / series.iloc[0]) ** (1 / years) - 1) if years > 0 else None,
        "max_drawdown": profile["max_drawdown"],
        "volatility": profile["volatility"],
        "sharpe": profile["sharpe"],
        "sortino": profile["sortino"],
    }


def simulate(data, weights, risk_free, rebalance="Q", start_value=10000.0, min_observations=60):
    if start_value <= 0:
        raise ValueError("start_value must be positive")
    prices = price_matrix(data, list(weights))
    if len(prices) < min_observations:
        raise ValueError(f"Only {len(prices)} common daily observations; need {min_observations}")
    w = pd.Series(weights).reindex(prices.columns, fill_value=0.0)
    if not np.isclose(w.sum(), 1) or (w < 0).any():
        raise ValueError("Weights must sum to 1")

    periods = pd.PeriodIndex(prices.index, freq=rebalance)
    rebalance_day = periods != periods.to_series().shift(1).to_numpy()
    rebalance_day[0] = False  # start already at target weights
    rebalance_dates = [str(d.date()) for d, r in zip(prices.index, rebalance_day, strict=True) if r]

    w0 = w.to_numpy()
    equity = pd.DataFrame(
        {
            "rebalanced": drift_path(prices, w0, rebalance_day, start_value),
            "buy_and_hold": drift_path(prices, w0, None, start_value),
        }
    )

    return {
        "equity_curve": equity,
        "summary": {
            col: equity_summary(equity[col], risk_free, min_observations) for col in equity
        },
        "rebalance_frequency": rebalance,
        "rebalance_dates": rebalance_dates,
        "weights": dict(zip(prices.columns, w0, strict=True)),
        "observations": len(prices),
        "period_start": str(prices.index.min().date()),
        "period_end": str(prices.index.max().date()),
    }


def min_variance_weights(returns, max_weight=1.0):
    """Long-only minimum-variance weights on the covariance of `returns`.
    Falls back to equal weight if the optimizer does not converge."""
    from scipy.optimize import minimize

    cov = returns.cov().to_numpy()
    n = cov.shape[0]
    equal = np.full(n, 1 / n)
    result = minimize(
        lambda w: float(w @ cov @ w),
        equal,
        jac=lambda w: 2 * cov @ w,
        method="SLSQP",
        bounds=[(0.0, max_weight)] * n,
        constraints=[
            {"type": "eq", "fun": lambda w: w.sum() - 1, "jac": lambda w: np.ones(n)}
        ],
        options={"maxiter": 500, "ftol": 1e-12},
    )
    w = result.x if result.success else equal
    w = np.clip(w, 0, None)
    return pd.Series(w / w.sum(), index=returns.columns)


def make_folds(index, formation_years, test_months):
    start, end = index.min(), index.max()
    folds = []
    test_start = start + pd.DateOffset(years=formation_years)
    while test_start <= end:
        test_end = min(test_start + pd.DateOffset(months=test_months) - pd.Timedelta(days=1), end)
        folds.append(
            (test_start - pd.DateOffset(years=formation_years), test_start - pd.Timedelta(days=1), test_start, test_end)
        )
        test_start += pd.DateOffset(months=test_months)
    return folds


def refit_walk_forward(
    data,
    tickers,
    risk_free,
    formation_years=2,
    test_months=6,
    start_value=10000.0,
    min_observations=60,
    max_weight=1.0,
):
    """Roll a formation window forward: re-fit minimum-variance weights on
    data strictly before each test window, hold through the test window with
    no mid-window rebalancing, roll forward, compound equity across folds."""
    if start_value <= 0:
        raise ValueError("start_value must be positive")
    prices = price_matrix(data, tickers)
    folds = make_folds(prices.index, formation_years, test_months)
    if not folds:
        raise ValueError("Insufficient history for the requested formation_years")

    rows, weight_path, equity_chain = [], [], []
    capital = start_value
    for i, (fs, fe, ts, te) in enumerate(folds, 1):
        form_prices = prices.loc[fs:fe]
        form_returns = form_prices.pct_change(fill_method=None).dropna()
        if len(form_returns) < min_observations:
            raise ValueError(
                f"Fold {i} formation window has only {len(form_returns)} observations; need {min_observations}"
            )
        test_prices = prices.loc[ts:te]
        if test_prices.empty:
            continue
        weights = min_variance_weights(form_returns, max_weight)
        equity = drift_path(test_prices, weights.to_numpy(), None, capital)
        rows.append(
            {
                "fold": i,
                "formation_start": str(fs.date()),
                "formation_end": str(fe.date()),
                "test_start": str(ts.date()),
                "test_end": str(te.date()),
                "formation_observations": len(form_returns),
                **equity_summary(equity, risk_free, min_observations),
                "weights": weights.to_dict(),
            }
        )
        weight_path.append(weights)
        equity_chain.append(equity)
        capital = float(equity.iloc[-1])

    if not rows:
        raise ValueError("No fold had a non-empty test window")

    stitched = pd.concat(equity_chain)
    stitched = stitched[~stitched.index.duplicated(keep="first")].sort_index()
    turnover = [
        float((a - b).abs().sum() / 2) for a, b in zip(weight_path[:-1], weight_path[1:], strict=True)
    ]

    return {
        "equity_curve": stitched.rename("equity"),
        "summary": equity_summary(stitched, risk_free, min_observations),
        "folds": rows,
        "fold_test_dates": [r["test_start"] for r in rows],
        "weight_turnover": turnover,
        "average_weight_turnover": float(np.mean(turnover)) if turnover else None,
        "formation_years": formation_years,
        "test_months": test_months,
        "period_start": str(stitched.index.min().date()),
        "period_end": str(stitched.index.max().date()),
    }
