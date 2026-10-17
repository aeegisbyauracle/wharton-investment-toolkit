# CLAUDE.md

Guidance for Claude Code working in this repo.

## What this is

Transparent research/evidence toolkit for the Laura Gao investment case (Wharton competition). **No automatic buy/sell decisions** — every command produces evidence (reports, tables, charts) for a human to read, never a trade signal. That line is load-bearing; don't add anything that "recommends" or "decides" on its own.

## Module map (`src/`)

| Module | Purpose |
|---|---|
| `cli.py` | argparse entry point (`wharton` console script / `python -m src.cli`). `Research` class holds shared per-run state (portfolio, overrides, settings). Each subcommand branch in `main()` builds report sections via `Reporter`. |
| `config.py` | Loads `config/*.{csv,yaml}`, validates (e.g. weights must sum to 1). |
| `data_provider.py` | `DemoProvider` (deterministic synthetic data, no network — used in tests/`--demo`) and `YahooProvider` (live `yfinance`, disk-cached under `data_cache/`, `refresh=True` bypasses cache). `read_overrides`/`with_overrides` apply manual fact overrides with required provenance (`source`, `as_of`). |
| `reporting.py` | `Reporter`: writes `.json`/`.md`/`.csv`/`.png`, then `finish()` hashes every output + config file into a `manifest_<timestamp>.json` and freezes an immutable copy of code+config+outputs under `<output>/runs/<timestamp>/`. Treat manifests as the audit trail — don't bypass `Reporter` to write report files directly. |
| `risk_metrics.py` | Vol/Sharpe/Sortino/max-drawdown (`metrics()`), portfolio allocation helpers. |
| `portfolio_analysis.py`, `etf_analysis.py`, `stock_analysis.py`, `scoring.py`, `stress_testing.py`, `reserve_model.py`, `monte_carlo.py`, `technicals.py` | Per-domain analysis called from the matching CLI subcommand. |
| `walk_forward.py` | Two walk-forward backtest modes (see below). |
| `wins_analytics.py` | Holdings drift/trade suggestions, factor regression, risk contributions — `wins-analytics` subcommand. |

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

## Conventions

- Report sections follow **FACT / CALCULATION / ASSUMPTION / TEAM DECISION** — keep that structure when adding report content so provenance stays legible.
- `Reporter.report()`/`.table()`/`.savefig()` are the only sanctioned way to emit files into an output dir; call `.finish()` once at the end of a command to produce the manifest.
- Demo mode (`--demo`) must never leak live/verified override values — see `test_verified_live_overrides_are_excluded_in_demo`.
- `zip()` over same-length sequences needs `strict=True` (ruff `B905` is enabled).

## Commands

```bash
# install (editable + dev deps)
pip install -e ".[dev]"

# run tests
pytest

# lint
ruff check

# CLI, e.g.
python -m src.cli walk-forward --demo --refit --formation-years 2 --test-months 6
python -m src.cli walk-forward --demo --rebalance Q
python -m src.cli portfolio --candidate VT --demo
```

If the environment's Python lacks deps (PyYAML, scipy, etc.), use a scratch venv rather than touching system/pyenv python:

```bash
python3 -m venv /tmp/wit-venv && /tmp/wit-venv/bin/pip install -r requirements-lock.txt
```

## Notes

- `config/` holds all tunable inputs (`portfolio.csv` weights, `strategy.yaml`, `scoring.yaml`, `tickers.csv`, `overrides.yaml`, `wins_analytics.yaml`). Changing behavior should usually mean changing config, not hardcoding in `src/`.
- `graphify-out/`, `data_cache/`, `reports/` are generated — don't hand-edit; clean up scratch report runs after manual testing.
