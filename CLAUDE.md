# CLAUDE.md

Guidance for Claude Code working in this repo.

## What this is

Transparent research/evidence toolkit for the Laura Gao investment case (Wharton competition). **No automatic buy/sell decisions** — every command produces evidence (reports, tables, charts) for a human to read, never a trade signal. That line is load-bearing; don't add anything that "recommends" or "decides" on its own. Pass/fail is a mechanical threshold screen over team-editable config, not a recommendation.

## Module map (`src/`)

| Module | Purpose |
|---|---|
| `cli.py` | argparse entry point (`wharton` console script / `python -m src.cli`). `Research` class holds shared per-run state (portfolio, overrides, settings, `security_sections`). Each subcommand branch in `main()` builds report sections via `Reporter`. Also holds `report_tickers`, `detect_kind`, `basket_analytics`, `run_components`, `correlation_outputs` (shared by `compare`/`correlations`/`report`). |
| `unified.py` | Presentation only for the `report` command: `build_markdown()`, `to_html()`, `kind_frames()` (stock/ETF table split, drops all-empty columns). Never scores or ranks. |
| `config.py` | Loads `config/*.{csv,yaml}`, validates (e.g. weights must sum to 1). |
| `data_provider.py` | `DemoProvider` (deterministic synthetic data, no network — used in tests/`--demo`) and `YahooProvider` (live `yfinance`, no API key, disk-cached under `data_cache/`, `refresh=True` bypasses cache; stores `quote_type`/`name` facts). `read_overrides`/`with_overrides` apply manual fact overrides with required provenance (`source`, `as_of`). |
| `reporting.py` | `Reporter`: writes `.json`/`.md`/`.csv`/`.png`/combined docs, then `finish()` hashes every output + config file into a `manifest_<timestamp>.json` and freezes an immutable copy of code+config+outputs under `<output>/runs/<timestamp>/`. Treat manifests as the audit trail — don't bypass `Reporter` to write report files directly. |
| `risk_metrics.py` | Vol/Sharpe/Sortino/max-drawdown (`metrics()`), portfolio allocation helpers. |
| `portfolio_analysis.py`, `etf_analysis.py`, `stock_analysis.py`, `scoring.py`, `stress_testing.py`, `reserve_model.py`, `monte_carlo.py`, `technicals.py` | Per-domain analysis called from the matching CLI subcommand. `scoring.py` has `score()`, `rules()` and `verdict()` (PASS/FAIL/INCOMPLETE). |
| `walk_forward.py` | Two walk-forward backtest modes (see below). |
| `wins_analytics.py` | Holdings drift/trade suggestions, Ledoit-Wolf shrunk covariance, Euler risk contributions, Fama-French factor regression — `wins-analytics` subcommand; the risk/factor functions are also reused by `report`. |

## Unified report (`report` command) — the main entry point

```bash
python -m src.cli report AAPL MSFT VT                # tickers on the command line
python -m src.cli report --file mystocks.txt --full  # list from a file + all portfolio-wide analyses
python -m src.cli report AAPL VT --demo              # synthetic data, no network
python -m src.cli report AAPL VT --skip-factors      # skip the Ken French download
```

One run writes, under `reports/live/` (or `reports/demo/`):

- `unified_report.md` and a self-contained `unified_report.html` (heatmap embedded; FAIL rows red, INCOMPLETE cells amber).
- `unified_summary.csv` (everything), `unified_summary_stocks.csv`, `unified_summary_etfs.csv` (only columns that have values for that kind).
- Per-ticker `<T>_report.{md,json,csv}`, price CSVs, correlation matrix/pairs/heatmap, `unified_basket_*` files, manifest + `runs/` archive.

Document sections: Summary (stock and ETF tables, pass/fail grid, thresholds) → Correlation/overlap → Security detail per ticker → Basket risk and factor analytics → (with `--full`) configured portfolio, its correlations, walk-forward fixed, walk-forward re-fit, funding model, stress, Monte Carlo, frontier. `--full` runs each of those commands into `<output>/components/<name>/` (each leaves its own manifest) and splices their `.md` in.

Behavior to know:

- **Kind detection:** `config/tickers.csv` wins; otherwise Yahoo `quoteType` (`EQUITY` → stock; `ETF`/`MUTUALFUND` → etf). Caches written before `quote_type` existed trigger a lightweight `get_info()` lookup. Demo mode treats unknown tickers as stocks.
- **Errors per ticker, not per run:** invalid, delisted or non-USD tickers (`research.get` rejects non-USD) become `status=ERROR` rows; the run continues; exit code 1 if any errored (same as `screen`).
- **Basket analytics** is an **equal-weight** basket of the analysed tickers (ASSUMPTION, not holdings): Ledoit-Wolf weekly covariance, Euler risk contributions, monthly FF5+momentum regression (skipped in demo / `--skip-factors`).
- **Pass/fail:** `scoring.verdict()` — FAIL when failed tests > `pass_fail.max_failed_rules` (default 0); INCOMPLETE when nothing failed but some test is UNKNOWN/UNDEFINED; else PASS. Stock thresholds live in `config/scoring.yaml: stock_rules` and are **placeholders the team has not set**; ETF thresholds are `etf_rules` per role.
- **ETF fees:** `expense_ratio` is only filled from verified overrides (`config/verified_fund_data.yaml`). Yahoo's raw field has unreliable units, so it is shown only as `yahoo_expense_ratio_raw_unverified` (reference, never scored). Consequence: most ETFs are INCOMPLETE and ETF `total_score` is blank (`observed_score` + `score_coverage` still show). Don't "fix" this by guessing units without the team's say-so.
- **Security:** `to_html()` only embeds `.png` files that resolve inside the run's output dir; user strings are flattened with `one_line()` before entering markdown. Keep both if you touch the renderer.
- Yahoo via `yfinance` is unofficial and may throttle/break; reruns reuse the 24h cache.

## Other subcommands

`stock`, `etf`, `screen <csv>`, `portfolio [--candidate T --weight W]`, `correlations`, `compare T1 T2 …` (tickers must be in `config/tickers.csv`), `model`, `monte-carlo`, `stress`, `frontier`, `pledge --value V`, `walk-forward`, `wins-analytics --holdings file.csv` (needs a WInS export; not part of `report`). `report` is the superset for ticker lists; `wins-analytics` and `pledge` remain separate.

## Walk-forward (`src/walk_forward.py`)

Ported/adapted from the `PairsTradingStrategy` walk-forward engine (`flextradeinterns` repo), reshaped for this toolkit's long-only ETF/stock domain:

- `simulate()` — fixed target weights from `config/portfolio.csv`, drifting daily, resetting to target on calendar boundaries (`M`/`Q`/`Y`, pandas `PeriodIndex` freq — **use `"Y"` not `"A"`**, this pandas version rejects `"A"`). Parallel buy-and-hold path for comparison. `--rebalance`/`--start-value` flags.
- `refit_walk_forward()` — real walk-forward: rolling formation window (`--formation-years`, default 2) re-fits long-only minimum-variance weights (`min_variance_weights`, scipy SLSQP — **must pass analytic `jac=`**, finite-difference gradients silently "converge" at the equal-weight start without moving), held fixed through the following test window (`--test-months`, default 6), folds compound capital forward into one stitched equity curve. `make_folds()` guarantees formation strictly precedes test (no lookahead). Weight turnover between folds (L1 distance) is the overfitting diagnostic, analogous to the pairs-strategy's Jaccard pair-overlap.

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
pytest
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

- `config/` holds all tunable inputs (`portfolio.csv` weights, `strategy.yaml`, `scoring.yaml` incl. `stock_rules`/`pass_fail`, `tickers.csv`, `overrides.yaml`, `verified_fund_data.yaml`, `wins_analytics.yaml`). Changing behavior should usually mean changing config, not hardcoding in `src/`.
- `graphify-out/`, `data_cache/`, `reports/` are generated — don't hand-edit; clean up scratch report runs after manual testing.
- Tests: `tests/test_system.py` (CLI/report/provider), `test_formulas.py`, `test_walk_forward.py`, `test_wins_analytics.py`. All run offline via `--demo` or monkeypatched providers.
