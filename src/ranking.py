"""Stock ranking and formula-derived target weights for the `report` command.

Ranks every analysed stock by the Gao percentile-rank model (src/scoring_model.py, weights in
config/scoring_model.yaml) and derives target weights from config/ranking.yaml. Mechanical and
reproducible: same inputs and config always give the same ranks and weights. The team approves or
overrides every number; nothing here is a trade instruction.
"""

import re

import numpy as np
import pandas as pd
import yaml

from . import scoring_model as sm
from .reporting import clean
from .unified import DISCLAIMER, md_table, one_line, section_table


def load_config(root):
    cfg = yaml.safe_load((root / "config/ranking.yaml").read_text())
    if not 0 < cfg["weights"]["max_position"] <= 1:
        raise ValueError("ranking.yaml: weights.max_position must be in (0, 1]")
    if cfg["eligibility"]["max_names"] < 1:
        raise ValueError("ranking.yaml: eligibility.max_names must be >= 1")
    return cfg


def _num(x):
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else np.nan


def capped_weights(raw, cap):
    """Normalise `raw` to sum to 1 with every weight <= cap (cap relaxed to 1/n if infeasible)."""
    w = raw / raw.sum()
    cap = max(cap, 1 / len(w))
    for _ in range(len(w) + 1):
        over = w > cap + 1e-12
        if not over.any():
            break
        excess = (w[over] - cap).sum()
        w[over] = cap
        free = w < cap - 1e-12
        w[free] += excess * w[free] / w[free].sum()
    return w


def rank_stocks(rows, sectors, model_cfg, cfg):
    """One row per analysed stock: rank, Gao scores, target weight, plus every reported metric."""
    ok = pd.DataFrame([r for r in rows if r.get("status") == "OK" and r.get("kind") == "stock"])
    if ok.empty:
        return ok

    def col(name):
        return ok[name].map(_num) if name in ok else pd.Series(np.nan, index=ok.index)

    inputs = pd.DataFrame(
        {
            "ticker": ok.ticker,
            "sector": ok.ticker.map(lambda t: sectors.get(t)),
            "roe": col("return_on_equity"),
            "profit_margin": col("profit_margin"),
            "debt_to_equity": col("debt_equity"),
            "fcf_yield": col("fcf_yield"),
            "forward_pe": col("forward_pe"),
            "volatility": col("volatility"),
            "vol_change": col("volatility_change"),
            "price_to_sma200": col("price_to_sma200"),
        }
    )
    scored = sm.score_stocks(inputs, model_cfg).drop(columns=["sector"])
    # The original per-ticker scores keep their own names; Gao-model columns carry a gao_ prefix.
    scored = scored.rename(columns={c: f"gao_{c}" for c in scored.columns if c != "ticker"})
    table = ok.merge(scored, on="ticker")
    table["sector"] = table.ticker.map(lambda t: sectors.get(t))

    has_total = table.gao_total_score.notna()
    table["rank_basis"] = np.where(
        has_total,
        "gao_total_score",
        "gao_observed_score (coverage below minimum; ranked below scored names)",
    )
    table = (
        table.assign(_scored=has_total, _total=table.gao_total_score.fillna(-1))
        .sort_values(
            ["_scored", "_total", "gao_observed_score", "ticker"],
            ascending=[False, False, False, True],
        )
        .drop(columns=["_scored", "_total"])
        .reset_index(drop=True)
    )
    table.insert(0, "rank", range(1, len(table) + 1))

    elig = cfg["eligibility"]
    volatility = col_from(table, "volatility")
    eligible = (
        table.gao_total_score.ge(elig["min_total_score"])
        & volatility.gt(0)
        & (table["rank"] <= elig["max_names"])
    )
    table["target_weight_pct"] = 0.0
    if eligible.any():
        raw = (table.gao_total_score / volatility)[eligible]
        table.loc[eligible, "target_weight_pct"] = 100 * capped_weights(
            raw, cfg["weights"]["max_position"]
        )
    table["weight_note"] = np.where(
        eligible,
        "weighted",
        np.where(
            table.gao_total_score.isna(),
            "no weight: score withheld (insufficient data coverage)",
            np.where(
                table.gao_total_score.lt(elig["min_total_score"]),
                f"no weight: score below minimum {elig['min_total_score']}",
                "no weight: outside max_names or volatility unavailable",
            ),
        ),
    )
    return table


def col_from(table, name):
    return table[name].map(_num) if name in table else pd.Series(np.nan, index=table.index)


RANK_VIEW = [
    "rank",
    "ticker",
    "sector",
    "target_weight_pct",
    "gao_total_score",
    "gao_coverage",
    "gao_risk_score",
    "gao_quality_score",
    "gao_valuation_score",
    "gao_portfolio_fit_score",
    "gao_technical_score",
    "weight_note",
    "result",
    "volatility",
    "max_drawdown",
    "sharpe",
]


def build_markdown(table, sections, components, meta):
    text = f"# Stock investment ranking{' • SYNTHETIC DEMO' if meta['demo'] else ''}\n\n"
    text += (
        f"Data: {meta['source']} · {len(table)} stocks ranked · "
        f"config as of {meta['ranking_as_of']}\n\n"
    )
    if meta["demo"]:
        text += "> **SYNTHETIC DEMO DATA — not market data, never evidence.**\n\n"
    text += (
        f"> {DISCLAIMER} Ranks and target weights below are formula outputs over team-editable "
        "configuration (ASSUMPTION), for the team to review, adjust or reject (TEAM DECISION).\n\n"
    )

    text += "## 1. Ranking (strongest to weakest)\n\n"
    text += (
        "Rank 1 has the highest Gao total score. Names whose score is withheld for low data coverage "
        "are listed after all scored names, ordered by their observed (partial) score. "
        "`target_weight_pct` is the share of the stock sleeve; it sums to 100% across weighted names.\n\n"
    )
    view = table.assign(target_weight_pct=table.target_weight_pct.round(2))
    text += md_table(view, RANK_VIEW)
    text += f"Total weight allocated: {table.target_weight_pct.sum():.2f}% of the stock sleeve.\n\n"

    text += "## 2. Criteria and weighting (Wharton Gao case alignment)\n\n"
    text += (
        "**FACT (case):** $300k in 2027 and $150k in 2028; ten fixed $50k payments at the start of "
        "2033-2042 that must be funded with a high degree of certainty, with no outside funding; the "
        "remaining portfolio funds a facility contribution while preserving flexibility.\n\n"
        "**ASSUMPTION (ranking):** stocks sit in the growth sleeve that supports the facility "
        "contribution and surplus, so the score weights capital-protection and business-quality factors "
        "most heavily. Category weights (config/scoring_model.yaml): "
        + ", ".join(f"{k} {v:.0%}" for k, v in meta["category_weights"].items())
        + ". Metrics inside each category are percentile-ranked within sector (winsorized at 1/99); "
        "missing values are never zero-filled.\n\n"
        "**ASSUMPTION (target weights):** weight ∝ total score ÷ volatility among names with total "
        f"score ≥ {meta['min_total_score']} (top {meta['max_names']} ranks), each capped at "
        f"{meta['max_position']:.0%} of the sleeve, renormalised to 100%. A volatility tilt and a "
        "position cap limit the chance that a few volatile positions endanger the 2033 operating "
        "reserve.\n\n"
        "**TEAM DECISION:** the stock sleeve's share of the whole portfolio, the minimum score, the "
        "cap, and whether any of these weights are used. The Treasury operating reserve is sized by "
        "the funding model, not by this ranking.\n\n"
    )

    text += "## 3. Full numerical data per stock (rank order)\n\n"
    text += (
        "Every reported value for every stock, including technical indicators (SMAs, Bollinger bands, "
        "RSI), risk, return and fundamental metrics and each rule outcome. Blank = unavailable. "
        "The same data is in investment_ranking.csv.\n\n"
    )
    skip = {"error", "status", "ticker"}
    for row in table.to_dict("records"):
        text += f"### #{row['rank']} {row['ticker']}\n\n"
        text += section_table({k: v for k, v in row.items() if k not in skip})

    text += "## 4. Calculation and data-quality detail per stock\n\n"
    for ticker in table.ticker:
        if ticker not in sections:
            continue
        text += f"### {ticker}\n\n"
        for name, content in clean(sections[ticker]).items():
            text += f"#### {name}\n\n" + section_table(content)

    text += "## 5. Portfolio-wide analyses (not per stock)\n\n"
    if components:
        text += (
            "Monte Carlo, stress, walk-forward, funding-model, frontier and advanced-risk results "
            "describe the configured portfolio (config/portfolio.csv) or the equal-weight basket of "
            "the analysed tickers, not individual stocks.\n\n"
        )
        for title, body in components:
            body = re.sub(
                r"^(#+) ", lambda m: "#" * (len(m.group(1)) + 2) + " ", body, flags=re.M
            )
            text += f"### {one_line(title)}\n\n{body}\n"
    else:
        text += (
            "Not run. Add `--full` to include Monte Carlo, stress, walk-forward and the other "
            "portfolio-wide analyses.\n\n"
        )
    return text
