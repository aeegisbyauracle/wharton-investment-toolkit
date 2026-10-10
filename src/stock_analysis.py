import pandas as pd
from .risk_metrics import metrics as risk
from .technicals import metrics as technicals

FUNDAMENTALS = [
    "market_cap",
    "pe",
    "forward_pe",
    "price_book",
    "revenue_growth",
    "eps_growth",
    "profit_margin",
    "return_on_equity",
    "debt_equity",
    "free_cash_flow",
    "fcf_yield",
]


def analyze(data, benchmark, research, risk_free):
    prices = data.prices.adjusted
    cutoff = prices.index.max() - pd.DateOffset(years=research["lookback_years"])
    # Risk window includes one boundary price; performance anniversaries use full history.
    out = risk(
        prices.loc[prices.index >= cutoff],
        benchmark,
        risk_free,
        research["var_confidence"],
        research["min_observations"],
    )
    from .risk_metrics import annual_return

    out.update({f"return_{y}y": annual_return(prices, y) for y in (1, 3, 5)})
    out.update(technicals(data.prices.close))
    out.update({k: data.facts.get(k) for k in FUNDAMENTALS})
    if (
        out["fcf_yield"] is None
        and out["free_cash_flow"] is not None
        and out["market_cap"]
        and out["market_cap"] > 0
    ):
        out["fcf_yield"] = out["free_cash_flow"] / out["market_cap"]
    return out
