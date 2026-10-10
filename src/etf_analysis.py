import pandas as pd

from .risk_metrics import annual_return
from .risk_metrics import metrics as risk
from .scoring import rules
from .technicals import metrics as technicals

FIELDS = [
    "expense_ratio",
    "aum",
    "inception",
    "holdings_count",
    "top10_concentration",
    "client_alignment",
]


def analyze(data, benchmark, research, risk_free, role, config):
    p = data.prices.adjusted
    cutoff = p.index.max() - pd.DateOffset(years=research["lookback_years"])
    out = risk(
        p.loc[p.index >= cutoff],
        benchmark,
        risk_free,
        research["var_confidence"],
        research["min_observations"],
    )
    out.update({f"return_{y}y": annual_return(p, y) for y in (1, 3, 5)})
    out.update(technicals(data.prices.close))
    out.update({k: data.facts.get(k) for k in FIELDS})
    out["history_years"] = None
    if out["inception"]:
        out["history_years"] = (
            pd.Timestamp(data.provenance["retrieved_at"]).tz_localize(None)
            - pd.Timestamp(out["inception"]).tz_localize(None)
        ).days / 365.25
    for field in ("sectors", "geography"):
        out[field] = data.facts.get(field)
        out[field + "_largest_weight"] = max(out[field].values()) if out[field] else None
        out[field + "_coverage"] = sum(out[field].values()) if out[field] else None
    return out, rules(out, config["etf_rules"][role])
