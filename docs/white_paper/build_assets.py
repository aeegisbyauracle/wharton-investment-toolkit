"""Build figures and appendix tables for the technical white paper.

Reads the cached 2026-10-22 full-list run under reports/ (generated, read-only) and the 20 executed
orders in orders.csv. Writes figures/*.png and fragments/*.md that build.py splices into white_paper.md.
Nothing here scores, ranks or recommends; every number is a mechanical output of src/ functions.
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from src import advanced_risk as ar  # noqa: E402
from src import risk_metrics as rm  # noqa: E402
from src import wins_analytics as wa  # noqa: E402

REPORTS = Path("/Users/aaravgupta/Desktop/Coding/wharton-investment-toolkit/reports/full-list-2026-10-22")
COMP = REPORTS / "components" / "20261022T021548096519"
TOTAL = 300_000.0

orders = pd.read_csv(HERE / "orders.csv")
orders["amt"] = orders.sh * orders.px
orders["w"] = orders.amt / TOTAL
(HERE / "figures").mkdir(exist_ok=True)
(HERE / "fragments").mkdir(exist_ok=True)

px = pd.concat(
    {t: pd.read_csv(REPORTS / f"{t}_prices.csv", index_col=0, parse_dates=True)["adjusted"] for t in orders.t},
    axis=1,
)
w = orders.set_index("t").w
w = w / w.sum()
sleeve = orders.set_index("t").sleeve
common = px.dropna()
r = common.pct_change().dropna()
port = (r * w).sum(axis=1)
nav = (1 + port).cumprod()

# ---- portfolio-level statistics -------------------------------------------------------------
m = rm.metrics(nav)
tail = ar.tail_diagnostics(port)
garch = ar.fit_garch11(port)
wk = px.resample("W-FRI").last().dropna().iloc[-157:].pct_change().dropna()
cov, delta, _ = wa.ledoit_wolf_shrinkage(wk)
eu, pvol = wa.euler_risk_contributions(w, cov)
eu["sleeve"] = eu.ticker.map(sleeve)
sleeve_rc = eu.groupby("sleeve")[["weight", "pct_of_risk"]].sum()
corr = r.corr()
others_corr = {t: (corr[t].drop(t) * w.drop(t) / w.drop(t).sum()).sum() for t in corr}
eff_n_w = 1 / (w**2).sum()
eff_n_risk = 1 / (eu.pct_of_risk**2).sum()
beta_vt = np.cov(port, r["VT"])[0, 1] / r["VT"].var()
sleeve_stats = {}
for s, g in orders.groupby("sleeve"):
    ww = w[g.t] / w[g.t].sum()
    sr = (r[g.t] * ww).sum(axis=1)
    mm = rm.metrics((1 + sr).cumprod())
    sleeve_stats[s] = mm

# Historical-style scenario: worst 21d and 63d rolling window on the common sample
roll21 = (1 + port).rolling(21).apply(np.prod, raw=True) - 1
roll63 = (1 + port).rolling(63).apply(np.prod, raw=True) - 1
vt21 = (1 + r["VT"]).rolling(21).apply(np.prod, raw=True) - 1

summary = {
    "obs": len(port),
    "start": str(common.index.min().date()),
    "end": str(common.index.max().date()),
    "metrics": m,
    "tail": tail,
    "garch": garch,
    "lw_delta": delta,
    "weeks": len(wk),
    "lw_vol": pvol,
    "eff_n_w": eff_n_w,
    "eff_n_risk": eff_n_risk,
    "beta_vt": beta_vt,
    "worst21": float(roll21.min()),
    "worst21_vt": float(vt21.min()),
    "worst63": float(roll63.min()),
    "mdd_date": str((nav / nav.cummax() - 1).idxmin().date()),
    "avg_corr": float((corr.values.sum() - len(corr)) / (len(corr) ** 2 - len(corr))),
}
pd.Series({k: str(v) for k, v in summary.items()}).to_csv(HERE / "fragments" / "portfolio_summary.csv")
print({k: v for k, v in summary.items() if k not in ("metrics", "tail", "garch")})
print("sleeve_rc", sleeve_rc)
print({k: (v["volatility"], v["max_drawdown"], v["sharpe"]) for k, v in sleeve_stats.items()})

# ---- figures --------------------------------------------------------------------------------
COL = {"ETF": "#2f6f9f", "Stock": "#c8742a", "Bond": "#6a8f5a"}
plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})

# 1. weight vs risk contribution
e = eu.set_index("ticker").loc[orders.t]
fig, ax = plt.subplots(figsize=(7.2, 3.3))
x = np.arange(len(e))
ax.bar(x - 0.2, e.weight * 100, 0.4, label="Capital weight", color="#9aa5b1")
ax.bar(x + 0.2, e.pct_of_risk * 100, 0.4, label="Euler risk share", color=[COL[sleeve[t]] for t in e.index])
ax.set_xticks(x)
ax.set_xticklabels(e.index, rotation=60, fontsize=8)
ax.set_ylabel("% of portfolio")
ax.legend(frameon=False)
ax.set_title("Capital weight vs share of portfolio volatility (Ledoit-Wolf, 156 weekly obs)")
fig.tight_layout()
fig.savefig(HERE / "figures" / "risk_vs_weight.png", dpi=200)
plt.close(fig)

# 2. correlation heatmap
fig, ax = plt.subplots(figsize=(6.2, 5.4))
im = ax.imshow(corr.loc[orders.t, orders.t], cmap="RdBu_r", vmin=-0.5, vmax=1)
ax.set_xticks(range(len(orders)))
ax.set_yticks(range(len(orders)))
ax.set_xticklabels(orders.t, rotation=90, fontsize=7)
ax.set_yticklabels(orders.t, fontsize=7)
fig.colorbar(im, fraction=0.046)
ax.set_title("Daily-return correlation of the 20 positions (common window)")
fig.tight_layout()
fig.savefig(HERE / "figures" / "correlation.png", dpi=200)
plt.close(fig)

# 3. NAV vs VT and drawdown
vt_nav = (1 + r["VT"]).cumprod()
fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.2, 4.2), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
a1.plot(nav.index, nav, color="#2f6f9f", label="Executed 20-position book (daily rebalanced to order weights)")
a1.plot(vt_nav.index, vt_nav, color="#999", lw=1, label="VT")
a1.legend(frameon=False, fontsize=8)
a1.set_ylabel("Growth of $1")
a2.fill_between(nav.index, nav / nav.cummax() - 1, 0, color="#2f6f9f", alpha=0.6, label="Book")
a2.plot(vt_nav.index, vt_nav / vt_nav.cummax() - 1, color="#999", lw=0.8, label="VT")
a2.set_ylabel("Drawdown")
fig.tight_layout()
fig.savefig(HERE / "figures" / "nav_drawdown.png", dpi=200)
plt.close(fig)

# 4. funding engine: surplus distribution from cached strategy comparison
mc = pd.read_csv(COMP / "gao_sim" / "mc_strategy_comparison.csv").set_index("strategy")
nest = pd.read_csv(COMP / "gao_sim" / "nested_tradeoff.csv")
fig, ax = plt.subplots(figsize=(7.2, 3.2))
ax.plot(nest.fraction_of_surplus, nest.contribution_mean / 1e3, color="#2f6f9f", label="Mean contribution")
ax.fill_between(nest.fraction_of_surplus, nest.contribution_p5 / 1e3, nest.contribution_p95 / 1e3, alpha=0.2, color="#2f6f9f", label="5th-95th pct")
ax.plot(nest.fraction_of_surplus, nest.buffer_mean / 1e3, color="#c8742a", label="Mean flexibility buffer")
ax.set_xlabel("phi: fraction of 2031 surplus (above floor) contributed")
ax.set_ylabel("$ thousand")
ax.legend(frameon=False)
ax.set_title("Nested simulation from 2031: contribution vs buffer")
fig.tight_layout()
fig.savefig(HERE / "figures" / "nested_tradeoff.png", dpi=200)
plt.close(fig)

# ---- appendix tables ------------------------------------------------------------------------
rk = pd.read_csv(REPORTS / "investment_ranking.csv").set_index("ticker")
gates = pd.read_csv(COMP / "gao_gates" / "etf_gate_results.csv").set_index("ticker")
sens_s = pd.read_csv(COMP / "gao_score" / "gao_weight_sensitivity_stock.csv").set_index("ticker")


def pct(x, d=1):
    return "n/a" if pd.isna(x) else f"{x * 100:.{d}f}%"


def num(x, d=2):
    return "n/a" if pd.isna(x) else f"{x:.{d}f}"


rows = []
for _, o in orders.iterrows():
    t = o.t
    k = rk.loc[t]
    rows.append(
        f"| {t} | {o.sleeve} | {pct(o.w)} | {pct(k.volatility)} | {num(k.beta)} | {pct(k.max_drawdown)} | "
        f"{num(k.sharpe)} | {num(k.sortino)} | {pct(k.cvar, 2)} | {pct(e.loc[t, 'pct_of_risk'])} | {num(others_corr[t])} |"
    )
hdr = (
    "| Ticker | Sleeve | Weight | Vol (5y) | Beta vs VT | Max DD | Sharpe | Sortino | CVaR95 (1d) | Risk share | Avg corr to rest of book |\n"
    "|---|---|---|---|---|---|---|---|---|---|---|\n"
)
(HERE / "fragments" / "appendix_b_risk.md").write_text(hdr + "\n".join(rows) + "\n")

srows = []
for t in orders[orders.sleeve == "Stock"].t:
    k = rk.loc[t]
    srows.append(
        f"| {t} | {k.sector} | {num(k.gao_risk_score, 0)} / {num(k.gao_quality_score, 0)} / {num(k.gao_valuation_score, 0)} / "
        f"{num(k.gao_portfolio_fit_score, 0)} / {num(k.gao_technical_score, 0)} | {num(k.gao_total_score, 1)} | "
        f"{int(k['rank'])} of 68 | {pct(sens_s.loc[t, 'top5_frequency'], 0)} | {num(k.pe, 1)} | {num(k.forward_pe, 1)} | "
        f"{pct(k.fcf_yield)} | {pct(k.return_on_equity)} | {pct(k.profit_margin)} | {num(k.debt_equity, 2)} | "
        f"{k.failed_rules if isinstance(k.failed_rules, str) else 'none'} | {num(k.target_weight_pct, 1)}% |"
    )
shdr = (
    "| Ticker | Sector | Risk/Qual/Val/Fit/Tech | Total | Rank | Top-5 freq (Dirichlet) | P/E | Fwd P/E | FCF yld | ROE | Margin | D/E | Failed placeholder rules | Formula wt (stock sleeve) |\n"
    "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|\n"
)
(HERE / "fragments" / "appendix_c_stocks.md").write_text(shdr + "\n".join(srows) + "\n")

erows = []
for t in orders[orders.sleeve != "Stock"].t:
    k = rk.loc[t]
    g = gates.loc[t]
    erows.append(
        f"| {t} | {k.group.replace('etf_', '')} | {num(k.gao_observed_score, 1)} | {num(k.gao_coverage, 2)} | {int(k['rank'])} of "
        f"{int((rk.group == k.group).sum())} | {pct(k.top10_concentration)} | {num(k.aum / 1e9, 1)} | {num(k.history_years, 1)} | "
        f"{g.top10_concentration} / {g.expense_ratio} / {g.aum} / {g.history_years} | {g.overall} |"
    )
ehdr = (
    "| Ticker | Group | Observed score | Coverage | Rank in group | Top-10 conc. | AUM ($bn) | History (yrs) | Gates: top10 / fee / AUM / history | Overall |\n"
    "|---|---|---|---|---|---|---|---|---|---|\n"
)
(HERE / "fragments" / "appendix_d_etfs.md").write_text(ehdr + "\n".join(erows) + "\n")

# ---- per-order Trade Notes evidence lines (numbers only; rationale stays with the team) ----------
ROLE = {
    "ETF": "Growth-sleeve ETF",
    "Stock": "Single-stock position",
    "Bond": "Bond-sleeve ETF",
}
notes = []
for idx, o in orders.iterrows():
    t = o.t
    k = rk.loc[t]
    ev = e.loc[t]
    base = (
        f"**{idx + 1}. {t}** - {o.sh:,.0f} sh @ ${o.px:.2f} = ${o.amt:,.0f} ({pct(o.w)}). {ROLE[o.sleeve]}. "
        f"5y vol {pct(k.volatility)}, beta vs VT {num(k.beta)}, max DD {pct(k.max_drawdown)}, Sharpe {num(k.sharpe)} (rf 3.5%), "
        f"1d CVaR95 {pct(k.cvar, 2)}. Euler risk share {pct(ev.pct_of_risk)} vs capital weight {pct(o.w)}; avg correlation to rest of book {num(others_corr[t])}."
    )
    if o.sleeve == "Stock":
        base += (
            f" Gao score {num(k.gao_total_score, 1)} (rank {int(k['rank'])}/68; top-5 freq {pct(sens_s.loc[t, 'top5_frequency'], 0)}); "
            f"P/E {num(k.pe, 1)}, fwd P/E {num(k.forward_pe, 1)}, FCF yield {pct(k.fcf_yield)}, ROE {pct(k.return_on_equity)}, D/E {num(k.debt_equity, 2)}."
        )
    else:
        g = gates.loc[t]
        base += (
            f" Gates: top10 {g.top10_concentration}, AUM {g.aum} (${k.aum / 1e9:.1f}bn), history {g.history_years}, fee {g.expense_ratio} (not yet verified)."
        )
        if t == "GOVT":
            base += " Verified effective duration 5.69y, weighted-avg maturity 7.62y (iShares fact sheet, 2026-06-30)."
    notes.append(base)
(HERE / "fragments" / "appendix_e_trade_notes.md").write_text("\n\n".join(notes) + "\n")

pd.DataFrame(
    {"ticker": e.index, "capital_weight": e.weight.values, "risk_share": e.pct_of_risk.values, "avg_corr": [others_corr[t] for t in e.index]}
).to_csv(HERE / "fragments" / "risk_table.csv", index=False)
print("done")
