import math
from pathlib import Path

import pandas as pd
import yaml


def load(root):
    root = Path(root)
    strategy = yaml.safe_load((root / "config/strategy.yaml").read_text())
    scoring = yaml.safe_load((root / "config/scoring.yaml").read_text())
    validate(strategy, scoring)
    return strategy, scoring


def validate(s, scoring):
    c, m = s["case"], s["model"]

    def finite_tree(value):
        if isinstance(value, dict):
            for item in value.values():
                finite_tree(item)
        elif isinstance(value, list):
            for item in value:
                finite_tree(item)
        elif isinstance(value, (int, float)) and not math.isfinite(value):
            raise ValueError("All numeric configuration values must be finite")

    finite_tree(s)
    finite_tree(scoring)
    if not c["contributions"] or not s["strategies"]:
        raise ValueError("At least one contribution and strategy are required")
    if (
        c["payment_start"] != c["valuation_year"]
        or c["payment_count"] < 1
        or c["annual_payment"] <= 0
    ):
        raise ValueError("Payment schedule must start at valuation with positive payments/count")
    years = set(range(min(c["contributions"]), c["valuation_year"]))
    if not years or any(y not in years or v < 0 for y, v in c["contributions"].items()):
        raise ValueError("Contributions must be nonnegative and precede valuation")
    for name, path in s["strategies"].items():
        if set(path) != years or any(not 0 <= w <= 1 for w in path.values()):
            raise ValueError(f"{name}: provide a stock weight in [0,1] for every growth year")
    if (
        not -1 <= m["correlation"] <= 1
        or min(m["stock_volatility"], m["bond_volatility"], m["cushion"]) < 0
    ):
        raise ValueError("Invalid covariance or cushion")
    if (
        min(
            m["reserve_yields"]
            + [
                m["reserve_yield"],
                m["risk_free_rate"],
                m["stock_return"],
                m["bond_return"],
            ]
        )
        <= -1
    ):
        raise ValueError("Rates must exceed -100%")
    if m["distribution"] not in ("normal", "lognormal") or m["simulations"] < 1:
        raise ValueError("Invalid simulation configuration")
    if not 0 < m["funding_certainty_target"] <= 1:
        raise ValueError("Invalid certainty threshold")
    if (
        not 0 <= m["pledge_low_quantile"] <= m["pledge_high_quantile"] <= 1
        or m["pledge_rounding"] <= 0
    ):
        raise ValueError("Invalid pledge settings")
    r = s["research"]
    if not 0 < r["var_confidence"] < 1 or r["min_observations"] < 2 or r["lookback_years"] < 1:
        raise ValueError("Invalid research settings")
    for kind in ("stock", "etf"):
        cats = scoring[kind]
        if any(x["weight"] < 0 or x["good"] == x["bad"] for x in cats.values()) or not math.isclose(
            sum(x["weight"] for x in cats.values()), 1
        ):
            raise ValueError("Scoring weights must sum to 1; anchors must differ")


def portfolio(path):
    df = pd.read_csv(path)
    if df.empty or not {"ticker", "weight", "kind", "role"}.issubset(df.columns):
        raise ValueError("Portfolio needs ticker,weight,kind,role rows")
    if (
        df.ticker.duplicated().any()
        or not df.weight.map(math.isfinite).all()
        or (df.weight < 0).any()
        or not math.isclose(df.weight.sum(), 1, abs_tol=1e-8)
    ):
        raise ValueError("Unique tickers and nonnegative finite weights summing to 1 required")
    return df[df.weight > 0].copy()
