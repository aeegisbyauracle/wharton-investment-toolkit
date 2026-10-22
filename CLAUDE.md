# CLAUDE.md

Guidance for Claude Code working in this repo.

## What this is

Transparent research/evidence toolkit for the Laura Gao investment case (Wharton competition). **No automatic buy/sell decisions** — every command produces evidence (reports, tables, charts) for a human to read, never a trade signal. That line is load-bearing; don't add anything that "recommends" or "decides" on its own. Pass/fail is a mechanical threshold screen over team-editable config, not a recommendation.

## Module map (`src/`)

| Module | Purpose |
|---|---|
| `cli.py` | argparse entry point (`wharton` console script / `python -m src.cli`). `Research` class holds shared per-run state (portfolio, overrides, settings, `security_sections`). Each subcommand branch in `main()` builds report sections via `Reporter`. Also holds `report_tickers`, `detect_kind`, `basket_analytics`, `run_components`, `correlation_outputs` (shared by `compare`/`correlations`/`report`). Gao commands are dispatched to `gao_cli.run`. |
| `unified.py` | Presentation only for the `report` command: `build_markdown()`, `to_html()`, `kind_frames()` (compact stock/ETF table split), `results_frame()` (exhaustive long-form calculation/check table with explicit availability and execution statuses). Never scores or ranks. |
| `config.py` | Loads `config/*.{csv,yaml}`, validates (e.g. weights must sum to 1). |
| `data_provider.py` | `DemoProvider` (deterministic synthetic data, no network — used in tests/`--demo`) and `YahooProvider` (live `yfinance`, no API key, disk-cached under `data_cache/`, `refresh=True` bypasses cache; stores `quote_type`/`name` facts). `read_overrides`/`with_overrides` apply manual fact overrides with required provenance (`source`, `as_of`). |
| `reporting.py` | `Reporter`: writes `.json`/`.md`/`.csv`/`.png`/combined docs, then `finish()` hashes every output + config file into a `manifest_<timestamp>.json` and freezes an immutable copy of code+config+outputs under `<output>/runs/<timestamp>/`. Treat manifests as the audit trail — don't bypass `Reporter` to write report files directly. |
| `risk_metrics.py` | Vol/Sharpe/Sortino/max-drawdown (`metrics()`), portfolio allocation helpers. |
| `portfolio_analysis.py`, `etf_analysis.py`, `stock_analysis.py`, `scoring.py`, `stress_testing.py`, `reserve_model.py`, `monte_carlo.py`, `technicals.py` | Per-domain analysis called from the matching CLI subcommand. `scoring.py` has `score()`, `rules()` and `verdict()` (PASS/FAIL/INCOMPLETE). |
| `walk_forward.py` | Two walk-forward backtest modes (see below). |
| `wins_analytics.py` | Holdings drift/trade suggestions, Ledoit-Wolf shrunk covariance, Euler risk contributions, Fama-French factor regression — `wins-analytics` subcommand; the risk/factor functions are also reused by `report`. |
| `advanced_risk.py` | Tail diagnostics, GARCH(1,1), Black-Litterman, mean-CVaR and Michaud frontiers (see below). |
| `gao_cli.py`, `gates.py`, `scoring_model.py`, `liabilities.py`, `gao_sim.py`, `nested_sim.py`, `gao_stress.py`, `trading_note.py` | The Gao engine (see below). |

## Unified report (`report` command) — the main entry point

```bash
python -m src.cli report AAPL MSFT VT                # tickers on the command line
python -m src.cli report --file mystocks.txt --full  # list from a file + all portfolio-wide analyses
python -m src.cli report AAPL VT --demo              # synthetic data, no network
python -m src.cli report AAPL VT --skip-factors      # skip the Ken French download
```

One run writes, under `reports/live/` (or `reports/demo/`):

- `unified_report.md` and a self-contained `unified_report.html` (heatmap embedded; FAIL rows red, INCOMPLETE cells amber).
- `unified_results.csv`: one row per calculation/check, with analysis, scope, section, metric, value, status, detail and source. This same table appears first in Markdown/HTML; HTML has a table search filter. Empty metrics are retained here.
- `unified_summary.csv` (per-security wide view), `unified_summary_stocks.csv`, `unified_summary_etfs.csv` (only columns that have values for that kind).
- `investment_ranking.{md,html,csv}` (`src/ranking.py`, `config/ranking.yaml`): the shareable ranked document. Groups, each ranked #1..N on its own (never merged): **stocks**, **growth ETFs**, **bond ETFs**, all by Gao percentile-rank scores (`scoring_model.py`, weights in `config/scoring_model.yaml`), plus formula-derived `target_weight_pct` (weight ∝ score ÷ volatility among names above a minimum score, top-N, per-name cap; sums to 100% *within each group's sleeve*). ETF sleeve = `tickers.csv` role `bond` or fund-name pattern in `config/ranking.yaml` (`sleeve_basis` column shows which). ETF scores are usually partial (no verified fee; Yahoo gives no usable bond maturity — its `bond_holdings` is category-level, don't use it), so ETFs rank on the observed score with `gao_coverage` shown; **bond ETFs get no weight until a verified `weighted_avg_maturity` is added to `config/verified_fund_data.yaml`**. Keeps every per-security number and, with `--full`, the portfolio-wide sections. CSV has a `group` column. Ranks/weights are mechanical formula outputs over team-editable config (ASSUMPTION), not a recommendation; the split across stocks/growth ETFs/bonds is a TEAM DECISION.
- Per-ticker `<T>_report.{md,json,csv}`, price CSVs, correlation matrix/pairs/heatmap, `unified_basket_*` files, manifest + `runs/` archive.

Document sections: All tests and results (one table) → Summary (compact stock and ETF tables, pass/fail grid, thresholds) → Correlation/overlap → Security detail per ticker → Basket risk and factor analytics → (with `--full`) configured portfolio, its correlations, walk-forward fixed, walk-forward re-fit, funding model, stress, Monte Carlo, frontier, Gao gates/scores/simulation and advanced risk. `--full` runs commands into a unique `<output>/components/<run>/<name>/` directory. Only hash-verified files named in that run’s manifest are included; never glob arbitrary leftover Markdown. Gao gates and scores use the successfully analysed ticker universe, while portfolio/advanced risk use configured holdings. Results from different models are labelled separately, never merged into one score.

Behavior to know:

- **Kind detection:** `config/tickers.csv` wins; otherwise Yahoo `quoteType` (`EQUITY` → stock; `ETF`/`MUTUALFUND` → etf). Caches written before `quote_type` existed trigger a lightweight `get_info()` lookup. Demo mode treats unknown tickers as stocks.
- **Non-USD listings are converted to USD** in `YahooProvider` (e.g. `7203.T`, `2330.TW`, `0700.HK`, `D05.SI`): prices × daily Yahoo `<CCY>USD=X` close (forward-filled over holiday gaps; minor units like `GBp` scaled), so returns include currency moves. Market cap/AUM/FCF use the latest rate. `facts["currency"]` becomes `USD`, `native_currency` and `provenance["fx"]` record the original; a warning is attached. Pre-FX caches (non-USD currency) are refetched. Demo mode is USD only.
- **Errors per ticker, not per run:** invalid, delisted or still-non-USD tickers (`research.get` rejects non-USD, e.g. if FX history is unavailable) become `status=ERROR` rows; the run continues; exit code 1 if any errored (same as `screen`).
- **Basket analytics** is an **equal-weight** basket of the analysed tickers (ASSUMPTION, not holdings): Ledoit-Wolf weekly covariance, Euler risk contributions, monthly FF5+momentum regression (skipped in demo / `--skip-factors`).
- **Pass/fail:** `scoring.verdict()` — FAIL when failed tests > `pass_fail.max_failed_rules` (default 0); INCOMPLETE when nothing failed but some test is UNKNOWN/UNDEFINED; else PASS. Stock thresholds live in `config/scoring.yaml: stock_rules` and are **placeholders the team has not set**; ETF thresholds are `etf_rules` per role.
- **ETF fees:** `expense_ratio` is only filled from verified overrides (`config/verified_fund_data.yaml`). Yahoo's raw field has unreliable units, so it is shown only as `yahoo_expense_ratio_raw_unverified` (reference, never scored). Consequence: most ETFs are INCOMPLETE and ETF `total_score` is blank (`observed_score` + `score_coverage` still show). Don't "fix" this by guessing units without the team's say-so.
- **Security:** `to_html()` only embeds `.png` files that resolve inside the run's output dir; user strings are flattened with `one_line()` before entering markdown. Keep both if you touch the renderer.
- Yahoo via `yfinance` is unofficial and may throttle/break; reruns reuse the 24h cache.

## Other subcommands

`stock`, `etf`, `screen <csv>`, `portfolio [--candidate T --weight W]`, `correlations`, `compare T1 T2 …` (tickers must be in `config/tickers.csv`), `model`, `monte-carlo`, `stress`, `frontier`, `pledge --value V`, `walk-forward`, `wins-analytics --holdings file.csv` (needs a WInS export; not part of `report`), `advanced-risk`, plus the Gao commands below. `report --full` integrates Gao and advanced-risk outputs. `wins-analytics`, `pledge` and `trading-note` remain separate because they require holdings, observed capital or human trade inputs; the consolidated table marks them SKIPPED with the required next command. A full component failure produces an ERROR row and nonzero exit status, while preserving successful results.

## Walk-forward (`src/walk_forward.py`)

Ported/adapted from the `PairsTradingStrategy` walk-forward engine (`flextradeinterns` repo), reshaped for this toolkit's long-only ETF/stock domain:

- `simulate()` — fixed target weights from `config/portfolio.csv`, drifting daily, resetting to target on calendar boundaries (`M`/`Q`/`Y`, pandas `PeriodIndex` freq — **use `"Y"` not `"A"`**, this pandas version rejects `"A"`). Parallel buy-and-hold path for comparison. `--rebalance`/`--start-value` flags.
- `refit_walk_forward()` — real walk-forward: rolling formation window (`--formation-years`, default 2) re-fits long-only minimum-variance weights (`min_variance_weights`, scipy SLSQP — **must pass analytic `jac=`**, finite-difference gradients silently "converge" at the equal-weight start without moving), held fixed through the following test window (`--test-months`, default 6), folds compound capital forward into one stitched equity curve. `make_folds()` guarantees formation strictly precedes test (no lookahead). Weight turnover between folds (L1 distance) is the overfitting diagnostic, analogous to the pairs-strategy's Jaccard pair-overlap.

## Gao engine (gates, scoring, liabilities, simulation)

Added 2026-10-17. All dated assumptions live in `config/{gates,scoring_model,liabilities,simulation}.yaml`, each with an `as_of`. Commands (all demo-capable, all emit FACT/CALCULATION/ASSUMPTION/TEAM DECISION reports):

```bash
python -m src.cli gao-gates --demo                      # ETF hard gates over config/tickers.csv
python -m src.cli gao-score --demo                      # percentile scores + Dirichlet top-5 sensitivity
python -m src.cli gao-sim --demo --stage all            # liabilities | mc | nested | stress | all
python -m src.cli trading-note VT --side buy --quantity 100 --price 120 --sleeve core \
  --rationale "<human text>" [--daily-volume N] [--record-trade] --demo
```

| Module | Rules to preserve |
|---|---|
| `gates.py` + `config/gates.yaml` | **Only** place for gate numbers. top10 concentration `< 45%`; expense `<= 0.25%`; AUM `>= $100M`; history `>= 5y` for **equity ETFs only** (bond ETFs and `treasury_target_maturity` subtype are NOT_APPLICABLE). Missing metric = UNKNOWN, never PASS. WInS checker: price `>= $5`, order `<= 2x` daily volume, 200-trade counter (`TradeCounter`, file `trade_log/trade_counter.json`, only written with `--record-trade`), approved types, FX flag (flag, not block). Yahoo provider has no volume: `--daily-volume` is user-supplied. top10 gate applies to ALL ETFs (iBond Treasury ETFs will fail it unless `exempt_subtypes` is added — team call). |
| `scoring_model.py` + `config/scoring_model.yaml` | Winsorize 1/99 then percentile rank **within sector** (sector < 5 names falls back to universe, flagged). NaN is never zero-filled: categories average available components; total renormalises over available weight and is withheld below `min_coverage` 0.75. Quality = ROE, margin, inverse D/E; valuation = FCF yield, inverse fwd P/E (earnings yield; P/E <= 0 ranks worst). Financials drop D/E and FCF yield. Negative equity: ROE excluded (NaN), leverage ranked worst. Weights (must sum to 1, validated on load): stock risk .20 / quality .25 / valuation .20 / fit .25 / technical .10; ETF growth cost .10 / divers .15 / risk .20 / liquidity .05 / fit .25 / client .25; bond sleeve has separate weights (ASSUMPTION) with client_alignment = maturity match to 2033-2042. `weight_sensitivity` = Dirichlet draws, reports top-5 frequency. |
| `liabilities.py` + `config/liabilities.yaml` | Contributions $300k start-2027, $150k start-2028; ten $50k annuity-due payments start-2033..2042. **All flows are start-of-year**; maturity m = pay year − valuation year (m=0 undiscounted). `pv`, `rung_costs`, `defeasance_table` (Treasuries bought each year 2027-2033 on the forward curve implied by today's). Real $ = nominal / (1+π)^(year − 2026), π in {2.5%, 4%}. **The yield curve in config is an illustrative placeholder — replace with a dated Treasury curve before citing dollars.** |
| `gao_sim.py` | Joint circular block bootstrap of monthly (equity, bond, Δ10y yield) rows; stochastic curve = forward curve + cumulated bootstrapped level + random-walk slope, floored at 0. Strategies on identical scenarios: `run_lock` (Treasury ladder, earliest rung first, from first contribution) vs `run_grow` (buy reserve 2033). Surplus = free assets after reserve (negative = shortfall); in the lock strategy `cost` is the unlocked remainder. Expected shortfall reported both as E[max(0,−S)] and CVaR 5% of surplus. `--demo` history is synthetic; live uses yfinance (VT, GOVT, ^TNX). |
| `nested_sim.py` | From 2031 states: shared inner draw; announced floor F moved to 2-year Treasuries (PV = F·DF₂ᵧ at the 2031 curve); floor = largest grid value (step $25k) with P(reserve funded after paying F) ≥ 95%; contribution = F + φ·max(0, surplus), rest = buffer; φ sweep gives the trade-off plot. |
| `gao_stress.py` | Deterministic baseline path + 2008-style crash (2032), 2% flat curve (2033), 2022-style stock+bond drawdown (2032); nominal and 2026 $. Shock sizes are stylized assumptions, not verified replays. |
| `trading_note.py` | Snapshots scores, gate results, WInS check, sleeve, rationale and config hashes at trade time; `snapshot_sha256` + `verify_note`. Rationale is always human-supplied (never generated); reflection ≤ 100 words. Never invent trades. |

Testing notes: use `python -m pytest` (plain `pytest` can't import `src` without the editable install). Tests cover sign conventions (surplus < 0 = shortfall, PV positive), weights summing to 1, and cash-flow timing. Every random draw takes a config seed (`simulation.yaml: seed 2026`, nested seed 20310, sensitivity seed 2026).

## Advanced risk (`src/advanced_risk.py`, `advanced-risk` command)

```bash
python -m src.cli advanced-risk --demo
```

Evidence only, over the configured portfolio (`config/portfolio.csv`); all assumptions in `config/advanced_risk.yaml`. Four jobs: `tail_diagnostics` (skew, excess kurtosis, historical vs Gaussian vs Cornish-Fisher VaR, Calmar via `risk_metrics`), `fit_garch11` (MLE fit + 21-day vol forecast beside trailing vol; needs >= 500 daily obs), `black_litterman` (reverse-optimised prior from the configured weights as an equilibrium **proxy, not market-cap weights**, blended with team-supplied views), `mean_cvar_frontier` / `michaud_frontier` (constrained frontiers as curves, never a pick).

- **Black-Litterman views are team inputs and each needs provenance** (`source`, `as_of`, confidence in (0,1]); none ship in config (`views: []`). Don't invent views or cite J.P. Morgan LTCMA numbers without reading the source.
- Optimisation constraints (`max_position_weight` 0.45, `sleeve_tolerance` 0.10) are **placeholders until the IPS is final** — team decision.
- Included in `report --full` under configured-portfolio scope; also runnable separately. Tests: `tests/test_advanced_risk.py`.

## Conventions

- Report sections follow **FACT / CALCULATION / ASSUMPTION / TEAM DECISION** (plus DATA QUALITY) — keep that structure when adding report content so provenance stays legible.
- `Reporter.report()`/`.table()`/`.savefig()`/`.document()` are the only sanctioned way to emit files into an output dir; call `.finish()` once at the end of a command to produce the manifest.
- Demo mode (`--demo`) must never leak live/verified override values — see `test_verified_live_overrides_are_excluded_in_demo`.
- `zip()` over same-length sequences needs `strict=True` (ruff `B905` is enabled).
- Don't change the `v2` cache-key in `YahooProvider` without updating the tests that pin it.

## Commands

```bash
# install (editable + dev deps)
pip install -e ".[dev]"

# run tests / lint
python -m pytest
ruff check

# CLI, e.g.
python -m src.cli report --file mystocks.txt --full
python -m src.cli walk-forward --demo --refit --formation-years 2 --test-months 6
python -m src.cli walk-forward --demo --rebalance Q
python -m src.cli portfolio --candidate VT --demo
```

If the environment's Python lacks deps (PyYAML, scipy, etc.), use a scratch venv rather than touching system/pyenv python:

```bash
python3 -m venv /tmp/wit-venv && /tmp/wit-venv/bin/pip install -r requirements-lock.txt
```

## Notes

- `config/` holds all tunable inputs (`portfolio.csv` weights, `strategy.yaml`, `scoring.yaml` incl. `stock_rules`/`pass_fail`, `tickers.csv`, `overrides.yaml`, `verified_fund_data.yaml`, `wins_analytics.yaml`, plus the Gao `gates`/`scoring_model`/`liabilities`/`simulation` yamls). Changing behavior should usually mean changing config, not hardcoding in `src/`.
- `graphify-out/`, `data_cache/`, `reports/` are generated — don't hand-edit; clean up scratch report runs after manual testing.
- Tests: `tests/test_system.py` (CLI/report/provider), `test_formulas.py`, `test_walk_forward.py`, `test_wins_analytics.py`, and one `tests/test_gao_*.py`/`test_gates.py`/`test_liabilities.py`/`test_nested_sim.py`/`test_scoring_model.py`/`test_trading_note.py` per Gao module. All run offline via `--demo` or monkeypatched providers.

## Unified results regression coverage

`tests/test_unified_results.py` covers retained null/zero/false values, separate original/Gao scopes, omitted metrics, per-ticker errors, explicit skipped analyses, selected-universe Gao scoring, current-manifest-only component ingestion, component failure reporting and escaped HTML. Compact summaries still omit all-empty columns, but `unified_results.csv` never does. CALCULATION and DATA QUALITY source trees are preserved in the parent manifest under `settings.unified_source_reports`, together with execution status. Raw price histories and individual Monte Carlo paths remain separate audit artifacts, not millions of rows in the human summary. No research thresholds, simulated assumptions or portfolio weights were changed by this integration.
