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
    if not 0 < cfg["etf"]["max_position"] <= 1 or cfg["etf"]["max_names"] < 1:
        raise ValueError("ranking.yaml: etf.max_position must be in (0, 1], etf.max_names >= 1")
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

    return order_and_weight(
        table,
        min_score=cfg["eligibility"]["min_total_score"],
        min_coverage=model_cfg["method"]["min_coverage"],
        max_names=cfg["eligibility"]["max_names"],
        cap=cfg["weights"]["max_position"],
    )


def order_and_weight(table, min_score, min_coverage, max_names, cap, require=None):
    """Rank by score (scored names first, partial-coverage observed score only when coverage
    >= min_coverage) and derive weight ∝ score / volatility among eligible names."""
    usable = table.gao_coverage.ge(min_coverage)
    score = table.gao_total_score.where(
        table.gao_total_score.notna(), table.gao_observed_score.where(usable)
    )
    table = table.assign(
        gao_rank_score=score,
        rank_basis=np.where(
            table.gao_total_score.notna(),
            "gao_total_score",
            np.where(
                score.notna(),
                "gao_observed_score (partial data coverage)",
                "gao_observed_score (coverage too low to weight; ranked below scored names)",
            ),
        ),
    )
    table = (
        table.assign(
            _scored=score.notna(), _s=score.fillna(-1), _o=table.gao_observed_score.fillna(-1)
        )
        .sort_values(["_scored", "_s", "_o", "ticker"], ascending=[False, False, False, True])
        .drop(columns=["_scored", "_s", "_o"])
        .reset_index(drop=True)
    )
    table.insert(0, "rank", range(1, len(table) + 1))
    volatility = col_from(table, "volatility")
    eligible = table.gao_rank_score.ge(min_score) & volatility.gt(0) & (table["rank"] <= max_names)
    missing_required = table[require].isna() if require else pd.Series(False, index=table.index)
    eligible &= ~missing_required
    table["target_weight_pct"] = 0.0
    if eligible.any():
        raw = (table.gao_rank_score / volatility)[eligible]
        table.loc[eligible, "target_weight_pct"] = 100 * capped_weights(raw, cap)
    table["weight_note"] = np.where(
        eligible,
        "weighted",
        np.where(
            missing_required,
            "no weight: maturity match unavailable (supply weighted_avg_maturity in "
            "config/verified_fund_data.yaml)",
            np.where(
                table.gao_rank_score.isna(),
                "no weight: score withheld (insufficient data coverage)",
                np.where(
                    table.gao_rank_score.lt(min_score),
                    f"no weight: score below minimum {min_score}",
                    "no weight: outside max_names or volatility unavailable",
                ),
            ),
        ),
    )
    return table


def classify_etf(ticker, role, name, pattern):
    """Bond sleeve if tickers.csv role is bond or the fund name matches the configured pattern."""
    if role == "bond":
        return "bond", "config/tickers.csv role"
    if isinstance(name, str) and re.search(pattern, name, flags=re.I):
        return "bond", "fund name matches bond pattern"
    return "growth", "default (not identified as bond)"


def rank_etfs(rows, facts, model_cfg, cfg):
    """{'etf_growth': table, 'etf_bond': table}: Gao ETF scores ranked within each sleeve."""
    ok = pd.DataFrame([r for r in rows if r.get("status") == "OK" and r.get("kind") == "etf"])
    if ok.empty:
        return {}
    ecfg = cfg["etf"]
    sleeves = [
        classify_etf(
            r.ticker, r.role, (facts.get(r.ticker) or {}).get("name"), ecfg["bond_name_pattern"]
        )
        for r in ok.itertuples()
    ]
    ok = ok.assign(sleeve=[s[0] for s in sleeves], sleeve_basis=[s[1] for s in sleeves])

    def col(df, name):
        return df[name].map(_num) if name in df else pd.Series(np.nan, index=df.index)

    as_of = model_cfg["as_of"]
    out = {}
    for sleeve in ("growth", "bond"):
        part = ok[ok.sleeve == sleeve].reset_index(drop=True)
        if part.empty:
            continue
        inputs = pd.DataFrame(
            {
                "ticker": part.ticker,
                "expense_ratio": col(part, "expense_ratio"),
                "top10_concentration": col(part, "top10_concentration"),
                "volatility": col(part, "volatility"),
                "aum": col(part, "aum"),
                "vol_change": col(part, "volatility_change"),
                "client_alignment": col(part, "client_alignment"),
                "maturity_years": part.ticker.map(
                    lambda t: _num((facts.get(t) or {}).get("weighted_avg_maturity"))
                ),
            }
        )
        scored = sm.score_etfs(inputs, model_cfg, sleeve, as_of).drop(columns=["sleeve"])
        scored = scored.rename(columns={c: f"gao_{c}" for c in scored.columns if c != "ticker"})
        table = part.merge(scored, on="ticker")
        out[f"etf_{sleeve}"] = order_and_weight(
            table,
            min_score=ecfg["min_observed_score"],
            min_coverage=ecfg["min_coverage_for_weight"],
            max_names=ecfg["max_names"],
            cap=ecfg["max_position"],
            require="gao_client_alignment_score" if sleeve == "bond" else None,
        )
    return out


def col_from(table, name):
    return table[name].map(_num) if name in table else pd.Series(np.nan, index=table.index)


STOCK_VIEW = [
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
ETF_VIEW = [
    "rank",
    "ticker",
    "target_weight_pct",
    "gao_rank_score",
    "gao_coverage",
    "gao_cost_score",
    "gao_diversification_score",
    "gao_risk_score",
    "gao_liquidity_score",
    "gao_portfolio_fit_score",
    "gao_client_alignment_score",
    "rank_basis",
    "weight_note",
    "sleeve_basis",
    "result",
    "expense_ratio",
    "aum",
    "top10_concentration",
    "volatility",
    "max_drawdown",
    "sharpe",
]
GROUP_TITLES = {
    "stock": "Stocks",
    "etf_growth": "Growth ETFs (equity and other non-bond funds)",
    "etf_bond": "Bond ETFs (Treasury reserve candidates)",
}


def combined_table(groups):
    """One CSV-ready frame: every ranked security with a `group` column."""
    frames = [t.assign(group=name) for name, t in groups.items() if len(t)]
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def build_markdown(groups, sections, components, meta):
    total = sum(len(t) for t in groups.values())
    text = f"# Investment ranking: stocks and ETFs{' • SYNTHETIC DEMO' if meta['demo'] else ''}\n\n"
    text += (
        f"Data: {meta['source']} · {total} securities ranked · "
        f"config as of {meta['ranking_as_of']}\n\n"
    )
    if meta["demo"]:
        text += "> **SYNTHETIC DEMO DATA — not market data, never evidence.**\n\n"
    text += (
        f"> {DISCLAIMER} Ranks and target weights below are formula outputs over team-editable "
        "configuration (ASSUMPTION), for the team to review, adjust or reject (TEAM DECISION).\n\n"
    )

    text += "## 1. Rankings (strongest to weakest within each group)\n\n"
    text += (
        "Ranks restart in each group: stocks, growth ETFs and bond ETFs are scored on different "
        "criteria and are never merged into one list. `target_weight_pct` is the share of that group's "
        "sleeve and sums to 100% within the group. Names whose score is withheld for low data coverage "
        "are listed after scored names.\n\n"
    )
    for name, table in groups.items():
        text += f"### 1.{list(groups).index(name) + 1} {GROUP_TITLES[name]} ({len(table)})\n\n"
        if not len(table):
            text += "None analysed.\n\n"
            continue
        view = table.assign(target_weight_pct=table.target_weight_pct.round(2))
        text += md_table(view, STOCK_VIEW if name == "stock" else ETF_VIEW)
        text += f"Total weight allocated: {table.target_weight_pct.sum():.2f}% of this sleeve.\n\n"

    text += "## 2. Criteria and weighting (Wharton Gao case alignment)\n\n"
    text += (
        "**FACT (case):** $300k in 2027 and $150k in 2028; ten fixed $50k payments at the start of "
        "2033-2042 that must be funded with a high degree of certainty, with no outside funding; the "
        "remaining portfolio funds a facility contribution while preserving flexibility.\n\n"
        "**ASSUMPTION (stock ranking):** stocks sit in the growth sleeve that supports the facility "
        "contribution and surplus, so the score weights capital-protection and business-quality factors "
        "most heavily. Category weights (config/scoring_model.yaml): "
        + ", ".join(f"{k} {v:.0%}" for k, v in meta["category_weights"].items())
        + ". Metrics inside each category are percentile-ranked within sector (winsorized at 1/99); "
        "missing values are never zero-filled.\n\n"
        "**ASSUMPTION (ETF ranking):** growth ETFs are scored on "
        + ", ".join(f"{k} {v:.0%}" for k, v in meta["etf_growth_weights"].items())
        + "; bond ETFs on "
        + ", ".join(f"{k} {v:.0%}" for k, v in meta["etf_bond_weights"].items())
        + ". Percentile ranks are taken within the sleeve's peer set. Bond sleeve: a fund is bond if its "
        "`config/tickers.csv` role is bond or its name matches the pattern in config/ranking.yaml "
        "(see `sleeve_basis`); client alignment for bonds is maturity match to 2033-2042.\n\n"
        "**DATA QUALITY (ETFs):** Yahoo gives no verified expense ratio or bond maturity, so most ETFs "
        "lack the cost and client-alignment/maturity categories. Their observed score (average of "
        "available categories) is ranked and weighted when coverage ≥ "
        f"{meta['etf_min_coverage']:.0%}; `gao_coverage` shows how much of the model each score uses. "
        "Verified fees in config/verified_fund_data.yaml would raise coverage and can change ranks.\n\n"
        "**ASSUMPTION (target weights):** weight ∝ score ÷ volatility among names scoring at least "
        f"{meta['min_total_score']} (stocks, top {meta['max_names']}, cap {meta['max_position']:.0%}) "
        f"or {meta['etf_min_score']} (ETFs per sleeve, top {meta['etf_max_names']}, cap "
        f"{meta['etf_max_position']:.0%}), renormalised to 100% within each sleeve. A volatility tilt "
        "and a position cap limit the chance that a few volatile positions endanger the 2033 operating "
        "reserve.\n\n"
        "**TEAM DECISION:** how much of the portfolio goes to stocks, growth ETFs and the bond/Treasury "
        "sleeve; the minimum scores, caps and name counts; which funds count as bond; and whether any of "
        "these weights are used. The Treasury operating reserve is sized by the funding model, not by "
        "this ranking.\n\n"
    )

    text += "## 3. Full numerical data per security (rank order within group)\n\n"
    text += (
        "Every reported value for every security, including technical indicators (SMAs, Bollinger "
        "bands, RSI), risk, return, fundamental or fund metrics and each rule outcome. Blank = "
        "unavailable. The same data is in investment_ranking.csv.\n\n"
    )
    skip = {"error", "status", "ticker"}
    for name, table in groups.items():
        for row in table.to_dict("records"):
            text += f"### {GROUP_TITLES[name].split(' (')[0]} #{row['rank']} {row['ticker']}\n\n"
            text += section_table({k: v for k, v in row.items() if k not in skip})

    text += "## 4. Calculation and data-quality detail per security\n\n"
    for table in groups.values():
        for ticker in table.ticker:
            if ticker not in sections:
                continue
            text += f"### {ticker}\n\n"
            for name, content in clean(sections[ticker]).items():
                text += f"#### {name}\n\n" + section_table(content)

    text += "## 5. Portfolio-wide analyses (not per security)\n\n"
    if components:
        text += (
            "Monte Carlo, stress, walk-forward, funding-model, frontier and advanced-risk results "
            "describe the configured portfolio (config/portfolio.csv) or the equal-weight basket of "
            "the analysed tickers, not individual securities.\n\n"
        )
        for title, body in components:
            body = re.sub(r"^(#+) ", lambda m: "#" * (len(m.group(1)) + 2) + " ", body, flags=re.M)
            text += f"### {one_line(title)}\n\n{body}\n"
    else:
        text += (
            "Not run. Add `--full` to include Monte Carlo, stress, walk-forward and the other "
            "portfolio-wide analyses.\n\n"
        )
    return text
