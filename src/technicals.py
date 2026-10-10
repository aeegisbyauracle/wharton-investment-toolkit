import numpy as np
import pandas as pd


def rsi(prices, period=14):
    p = pd.Series(prices, dtype=float).dropna()
    if len(p) <= period:
        return None
    d = p.diff().dropna().to_numpy()
    gains, losses = np.maximum(d, 0), np.maximum(-d, 0)
    avg_gain, avg_loss = gains[:period].mean(), losses[:period].mean()
    for x, y in zip(gains[period:], losses[period:], strict=True):
        avg_gain, avg_loss = (
            ((period - 1) * avg_gain + x) / period,
            ((period - 1) * avg_loss + y) / period,
        )
    return (
        50.0
        if avg_gain == avg_loss == 0
        else 100.0
        if avg_loss == 0
        else float(100 - 100 / (1 + avg_gain / avg_loss))
    )


def bollinger(prices, window=20, deviations=2):
    p = pd.Series(prices, dtype=float).dropna()
    if len(p) < window:
        return {
            "bollinger_middle": None,
            "bollinger_upper": None,
            "bollinger_lower": None,
        }
    mean, sd = p.iloc[-window:].mean(), p.iloc[-window:].std(ddof=0)
    return {
        "bollinger_middle": float(mean),
        "bollinger_upper": float(mean + deviations * sd),
        "bollinger_lower": float(mean - deviations * sd),
    }


def metrics(prices):
    p = prices.dropna()
    result = {f"sma{n}": float(p.iloc[-n:].mean()) if len(p) >= n else None for n in (20, 50, 200)}
    result.update(bollinger(p))
    result["rsi14"] = rsi(p)
    price = float(p.iloc[-1]) if len(p) else None
    result["last_close"] = price
    for name in ("sma50", "sma200", "bollinger_upper", "bollinger_lower"):
        result["price_to_" + name] = (
            price / result[name] - 1 if price is not None and result[name] else None
        )
    return result
