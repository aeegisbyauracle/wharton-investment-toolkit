"""Run python -m src.cli --help from the repository root."""

import argparse
import contextlib
import io
import json
import hashlib
from datetime import UTC, datetime
import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import (
    config,
    etf_analysis,
    gao_cli,
    portfolio_analysis,
    ranking,
    scoring,
    scoring_model,
    stock_analysis,
    unified,
)
from .advanced_risk import (
    black_litterman,
    build_constraints,
    calmar_ratio,
    evaluate_portfolio,
    fit_garch11,
    load_advanced_config,
    mean_cvar_frontier,
    michaud_frontier,
    tail_diagnostics,
)
from .data_provider import (
    DemoProvider,
    YahooProvider,
    read_overrides,
    ticker_name,
    with_overrides,
)
from .monte_carlo import pledge, simulate
from .reporting import Reporter, clean, distribution_chart, equity_curve_chart, heatmap
from .reserve_model import model_tables, reserve, reserve_schedule
from .risk_metrics import allocation
from .stress_testing import stress
from .walk_forward import refit_walk_forward
from .walk_forward import simulate as walk_forward_simulate
from .wins_analytics import (
    bond_sleeve_profile,
    current_weights,
    drift_and_trades,
    euler_risk_contributions,
    factor_regression,
    fetch_fama_french_factors,
    ledoit_wolf_shrinkage,
    load_wins_config,
    monthly_portfolio_returns,
    parse_wins_export,
    strategic_role_notes,
    weekly_returns,
)


def parser():
    p = argparse.ArgumentParser(
        description="Transparent investment evidence. No automatic investment decisions. See assumptions.md for methodology."
    )
    sub = p.add_subparsers(dest="command", required=True)
    for name in (
        "stock",
        "etf",
        "screen",
        "portfolio",
        "correlations",
        "compare",
        "model",
        "monte-carlo",
        "stress",
        "frontier",
        "pledge",
        "walk-forward",
        "wins-analytics",
        "report",
        *gao_cli.GAO_COMMANDS,
        "advanced-risk",
    ):
        s = sub.add_parser(name)
        s.add_argument(
            "--root",
            type=Path,
            default=Path.cwd(),
            help="Repository/configuration root",
        )
        s.add_argument("--output", type=Path)
        s.add_argument(
            "--demo",
            action="store_true",
            help="Use synthetic test data; never evidence",
        )
        s.add_argument("--refresh", action="store_true")
        s.add_argument("--overrides", type=Path)
        gao_cli.add_arguments(name, s)
        if name in ("stock", "etf"):
            s.add_argument("ticker")
        if name in ("etf", "report"):
            s.add_argument("--role", choices=["core", "satellite", "bond"], default="core")
        if name == "report":
            s.add_argument("tickers", nargs="*", help="Tickers to analyse, e.g. AAPL MSFT VT")
            s.add_argument(
                "--file",
                type=Path,
                help="Ticker list: CSV with a ticker column, or text split on commas/whitespace",
            )
            s.add_argument(
                "--skip-factors",
                action="store_true",
                help="Skip the Fama-French factor regression (needs a Ken French download)",
            )
            s.add_argument(
                "--full",
                action="store_true",
                help="Also append the portfolio-wide analyses (portfolio, correlations, "
                "walk-forward, funding models, Gao gates/scores/simulations and advanced risk)",
            )
        if name == "screen":
            s.add_argument("file", type=Path)
        if name == "portfolio":
            s.add_argument("--candidate")
            s.add_argument("--weight", type=float)
        if name == "compare":
            s.add_argument("tickers", nargs="+")
        if name in ("monte-carlo", "pledge"):
            s.add_argument("--simulations", type=int)
            s.add_argument("--seed", type=int)
        if name == "pledge":
            s.add_argument(
                "--value",
                type=float,
                required=True,
                help="Observed portfolio at beginning of 2031",
            )
        if name == "walk-forward":
            s.add_argument(
                "--rebalance",
                choices=["M", "Q", "Y"],
                default="Q",
                help="Calendar rebalance frequency: monthly, quarterly, or annual",
            )
            s.add_argument(
                "--start-value",
                type=float,
                default=10000.0,
                help="Dollar amount allocated to target weights at the start of the window",
            )
            s.add_argument(
                "--refit",
                action="store_true",
                help="Re-optimize minimum-variance weights on a rolling formation "
                "window and hold out-of-sample through each test fold, instead of "
                "rebalancing to fixed configured weights",
            )
            s.add_argument(
                "--formation-years",
                type=int,
                default=2,
                help="--refit only: trailing formation window length in years",
            )
            s.add_argument(
                "--test-months",
                type=int,
                default=6,
                help="--refit only: out-of-sample test window length in months",
            )
        if name == "model":
            s.add_argument(
                "--ladder-yields",
                type=Path,
                help="CSV with year,yield for every payment year; assumed spot yields",
            )
        if name == "wins-analytics":
            s.add_argument(
                "--holdings", type=Path, required=True, help="WInS holdings CSV export"
            )
            s.add_argument(
                "--transactions", type=Path, help="WInS transactions CSV export (optional)"
            )
            s.add_argument(
                "--skip-factors",
                action="store_true",
                help="Skip the Fama-French factor regression (no network download)",
            )
    return p


class Research:
    def __init__(self, args, s, sc, report):
        self.args = args
        self.s = s
        self.sc = sc
        self.report = report
        self.data = {}
        self.provider = (
            DemoProvider()
            if args.demo
            else YahooProvider(
                args.root / "data_cache",
                s["research"]["cache_hours"],
                s["research"]["lookback_years"],
            )
        )
        user_overrides = read_overrides(args.overrides or args.root / "config/overrides.yaml")
        if args.demo and user_overrides:
            raise ValueError("Do not mix real manual overrides with synthetic demo data")
        self.overrides = (
            {} if args.demo else read_overrides(args.root / "config/verified_fund_data.yaml")
        )
        for ticker, fields in user_overrides.items():
            self.overrides.setdefault(ticker, {}).update(fields)
        self.pf = config.portfolio(args.root / "config/portfolio.csv")
        self.security_sections = {}

    def get(self, ticker):
        ticker = ticker_name(ticker)
        if ticker not in self.data:
            data = with_overrides(self.provider.get(ticker, self.args.refresh), self.overrides)
            if data.facts.get("currency") != "USD":
                raise ValueError(
                    f"{ticker}: USD quote currency not verified; FX conversion required"
                )
            self.data[ticker] = data
            self.report.sources.append({"ticker": ticker, **data.provenance})
            self.report.table(ticker + "_prices", data.prices.rename_axis("date").reset_index())
        return self.data[ticker]

    def fit(self, candidate=None, weight=None):
        tickers = list(self.pf.ticker)
        if candidate:
            tickers = list(dict.fromkeys(tickers + [ticker_name(candidate)]))
        data = {t: self.get(t) for t in tickers}
        # Uniform configured window for all portfolio analyses.
        from dataclasses import replace

        end = min(d.prices.index.max() for d in data.values())
        start = end - pd.DateOffset(years=self.s["research"]["lookback_years"])
        data = {t: replace(d, prices=d.prices.loc[start:end]) for t, d in data.items()}
        return portfolio_analysis.analyze(
            data,
            dict(zip(self.pf.ticker, self.pf.weight, strict=True)),
            self.s["model"]["risk_free_rate"],
            candidate,
            self.s["research"]["candidate_weight"] if weight is None else weight,
            self.s["research"]["min_observations"],
        )

    def walk_forward(self, rebalance, start_value):
        tickers = list(self.pf.ticker)
        data = {t: self.get(t) for t in tickers}
        from dataclasses import replace

        end = min(d.prices.index.max() for d in data.values())
        start = end - pd.DateOffset(years=self.s["research"]["lookback_years"])
        data = {t: replace(d, prices=d.prices.loc[start:end]) for t, d in data.items()}
        return walk_forward_simulate(
            data,
            dict(zip(self.pf.ticker, self.pf.weight, strict=True)),
            self.s["model"]["risk_free_rate"],
            rebalance,
            start_value,
            self.s["research"]["min_observations"],
        )

    def refit_walk_forward(self, formation_years, test_months, start_value):
        tickers = list(self.pf.ticker)
        data = {t: self.get(t) for t in tickers}
        from dataclasses import replace

        end = min(d.prices.index.max() for d in data.values())
        start = end - pd.DateOffset(years=self.s["research"]["lookback_years"])
        data = {t: replace(d, prices=d.prices.loc[start:end]) for t, d in data.items()}
        return refit_walk_forward(
            data,
            tickers,
            self.s["model"]["risk_free_rate"],
            formation_years,
            test_months,
            start_value,
            self.s["research"]["min_observations"],
        )

    def wins_analytics(self, holdings_path, transactions_path, skip_factors):
        wc = load_wins_config(self.args.root)
        holdings, transactions = parse_wins_export(holdings_path, transactions_path)
        cur_w, total_value = current_weights(holdings)
        target_w = pd.Series(dict(zip(self.pf.ticker, self.pf.weight, strict=True)))

        trades = drift_and_trades(
            cur_w, target_w, total_value, wc["wins_csv"]["drift_threshold"]
        )

        tickers = list(dict.fromkeys(list(cur_w.index) + list(self.pf.ticker)))
        data = {t: self.get(t) for t in tickers}

        warnings = []
        risk_df, portfolio_vol, shrinkage_delta = None, None, None
        try:
            weekly = weekly_returns(data, tickers, wc["risk"]["lookback_weeks"])
            if len(weekly) < wc["risk"]["min_observations"]:
                raise ValueError(f"Only {len(weekly)} weekly observations; need {wc['risk']['min_observations']}")
            shrunk, shrinkage_delta, _ = ledoit_wolf_shrinkage(weekly)
            risk_df, portfolio_vol = euler_risk_contributions(cur_w, shrunk)
        except Exception as exc:
            warnings.append("Risk contribution unavailable: " + str(exc))

        factor_result = None
        if skip_factors:
            warnings.append("Factor regression skipped (--skip-factors)")
        else:
            try:
                factors = fetch_fama_french_factors(
                    self.args.root / "data_cache",
                    wc["factors"]["five_factor_url"],
                    wc["factors"]["momentum_url"],
                    wc["factors"]["cache_hours"],
                )
                lookback = factors.index.max() - wc["factors"]["lookback_months"] + 1
                factors = factors[factors.index >= lookback]
                portfolio_monthly = monthly_portfolio_returns(data, target_w.to_dict())
                factor_result = factor_regression(
                    portfolio_monthly, factors, wc["factors"]["min_observations"]
                )
            except Exception as exc:
                warnings.append("Factor regression unavailable: " + str(exc))

        bond_tickers = list(self.pf.loc[self.pf.role == "bond", "ticker"])
        bond_profile = None
        if bond_tickers:
            try:
                bond_profile = bond_sleeve_profile(holdings, bond_tickers, data, self.s)
            except Exception as exc:
                warnings.append("Bond sleeve profile unavailable: " + str(exc))

        notes = strategic_role_notes(
            trades,
            risk_df if risk_df is not None else pd.DataFrame(columns=["ticker", "pct_of_risk"]),
            bond_tickers,
            factor_result,
            bond_profile,
        )

        return {
            "config": wc,
            "holdings": holdings,
            "transactions": transactions,
            "total_value": total_value,
            "current_weights": cur_w,
            "trades": trades,
            "risk_contributions": risk_df,
            "portfolio_vol": portfolio_vol,
            "shrinkage_delta": shrinkage_delta,
            "factor_result": factor_result,
            "bond_profile": bond_profile,
            "notes": notes,
            "warnings": warnings,
        }

    def advanced_risk(self):
        ac = load_advanced_config(self.args.root)
        tickers = list(self.pf.ticker)
        target_w = pd.Series(dict(zip(self.pf.ticker, self.pf.weight, strict=True)))
        data = {t: self.get(t) for t in tickers}
        conf = self.s["research"]["var_confidence"]
        warnings = []

        # Portfolio daily returns (constant target weights, daily rebalanced) for tail/GARCH.
        prices = pd.concat({t: data[t].prices.adjusted for t in tickers}, axis=1).dropna()
        daily = prices.pct_change(fill_method=None).dropna()
        port_daily = daily @ target_w.reindex(tickers).to_numpy()
        growth = (1 + port_daily).cumprod()
        years = (growth.index[-1] - growth.index[0]).days / 365.25
        cagr = float(growth.iloc[-1] ** (1 / years) - 1) if years > 0 else None
        max_dd = float((growth / growth.cummax() - 1).min())
        tail = tail_diagnostics(port_daily, conf, self.s["research"]["min_observations"])
        tail["calmar"] = calmar_ratio(cagr, max_dd)
        tail["cagr"], tail["max_drawdown"] = cagr, max_dd
        garch = fit_garch11(
            port_daily,
            ac["garch"]["horizon_days"],
            min_observations=ac["garch"]["min_observations"],
        )
        if garch["omega"] is None:
            warnings.append("GARCH skipped: too few daily observations")

        weekly = weekly_returns(data, tickers, ac["data"]["lookback_weeks"])
        if len(weekly) < ac["data"]["min_observations"]:
            raise ValueError(
                f"Only {len(weekly)} weekly observations; need {ac['data']['min_observations']}"
            )
        shrunk, delta, _ = ledoit_wolf_shrinkage(weekly)
        cov_annual = shrunk * 52

        bl = ac["black_litterman"]
        mkt = bl["market_weights"]
        mkt_w = (pd.Series(mkt) if mkt else target_w).reindex(tickers, fill_value=0.0)
        mkt_w = mkt_w / mkt_w.sum()
        mu_post, pi, view_table = black_litterman(
            cov_annual, mkt_w.to_numpy(), bl["views"] or [], bl["tau"], bl["risk_aversion"]
        )
        if not bl["views"]:
            warnings.append(
                "No Black-Litterman views configured: posterior equals market-implied returns"
            )
        returns_table = pd.DataFrame(
            {"ticker": tickers, "implied_return": pi, "posterior_return": mu_post}
        )

        opt = ac["optimization"]
        constraints = build_constraints(self.pf, opt["max_position_weight"], opt["sleeve_tolerance"])
        cvar_frontier = michaud = michaud_n = current = None
        try:
            cvar_frontier = mean_cvar_frontier(
                weekly,
                mu_post,
                self.pf,
                constraints,
                opt["cvar_confidence"],
                opt["frontier_points"],
            )
            current = evaluate_portfolio(weekly, target_w, mu_post, opt["cvar_confidence"])
        except Exception as exc:
            warnings.append("Mean-CVaR frontier unavailable: " + str(exc))
        try:
            mi = opt["michaud"]
            michaud, michaud_n = michaud_frontier(
                mu_post,
                cov_annual,
                len(weekly),
                self.pf,
                constraints,
                mi["resamples"],
                mi["frontier_points"],
                mi["seed"],
            )
        except Exception as exc:
            warnings.append("Michaud frontier unavailable: " + str(exc))

        return {
            "config": ac,
            "tail": tail,
            "garch": garch,
            "shrinkage_delta": delta,
            "returns_table": returns_table,
            "view_table": view_table,
            "cvar_frontier": cvar_frontier,
            "current": current,
            "michaud": michaud,
            "michaud_resamples": michaud_n,
            "constraints": {
                "max_position_weight": opt["max_position_weight"],
                "sleeves": [
                    {"role": r, "min": lo, "max": hi} for r, _, lo, hi in constraints[2]
                ],
            },
            "weekly_observations": len(weekly),
            "warnings": warnings,
        }

    def security(self, ticker, kind, role="core"):
        if kind not in ("stock", "etf"):
            raise ValueError("kind must be stock or etf")
        data = self.get(ticker)
        warnings = list(data.warnings)
        benchmark = None
        try:
            benchmark = self.get(self.s["research"]["benchmark"]).prices.adjusted
        except Exception as exc:
            warnings.append("Benchmark unavailable: " + str(exc))
        if kind == "stock":
            metrics = stock_analysis.analyze(
                data, benchmark, self.s["research"], self.s["model"]["risk_free_rate"]
            )
            rules = scoring.rules(metrics, self.sc["stock_rules"])
        else:
            metrics, rules = etf_analysis.analyze(
                data,
                benchmark,
                self.s["research"],
                self.s["model"]["risk_free_rate"],
                role,
                self.sc,
            )
        fit = None
        try:
            fit = self.fit(data.ticker)
            metrics.update(
                {
                    k: fit[k]
                    for k in (
                        "volatility_change",
                        "portfolio_correlation",
                        "average_correlation",
                        "candidate_component_volatility",
                        "diversification_change",
                        "sharpe_change",
                    )
                }
            )
        except Exception as exc:
            warnings.append("Portfolio fit unavailable: " + str(exc))
            metrics["volatility_change"] = None
        score = scoring.score(metrics, self.sc[kind])
        sections = {
            "FACT": {
                "ticker": data.ticker,
                "kind": kind,
                "provenance": data.provenance,
                "provider_fields": data.facts,
            },
            "CALCULATION": {
                "metrics": metrics,
                "strategy_rules": rules,
                "score": score,
                "portfolio_fit": fit,
            },
            "ASSUMPTION": {
                "risk_free": self.s["model"]["risk_free_rate"],
                "research": self.s["research"],
                "score_anchors": self.sc[kind],
                "methodology": "assumptions.md; historical daily risk, total-return prices, no automatic buy/sell signals",
            },
            "TEAM DECISION": {
                "role": role,
                "portfolio_status": "Configured weights; initial file is the draft example, verify actual positions",
                "decision": "Pending team judgment",
            },
            "DATA QUALITY": {
                "missing_metrics": [k for k, v in metrics.items() if v is None],
                "warnings": warnings,
            },
        }
        self.security_sections[data.ticker] = sections
        self.report.report(
            data.ticker + "_report",
            data.ticker + (" • SYNTHETIC DEMO" if self.args.demo else " research"),
            sections,
        )
        row = {
            "ticker": data.ticker,
            "kind": kind,
            "role": role,
            "status": "OK",
            **scoring.verdict(rules, self.sc["pass_fail"]["max_failed_rules"]),
            "total_score": score["total"],
            "observed_score": score["observed_score"],
            "score_coverage": score["coverage"],
            **{k: v for k, v in metrics.items() if not isinstance(v, (dict, list))},
            **{name + "_score": part["score"] for name, part in score["categories"].items()},
            **{r["rule"]: r["status"] for r in rules},
            "failed_rules": "; ".join(r["rule"] for r in rules if r["status"] == "FAIL"),
            "unknown_rules": "; ".join(
                r["rule"] for r in rules if r["status"] in ("UNKNOWN", "UNDEFINED")
            ),
            "missing_metrics": "; ".join(k for k, v in metrics.items() if v is None),
            "yahoo_expense_ratio_raw_unverified": data.facts.get("provider_expense_ratio_raw"),
            "source": data.provenance["source"],
            "retrieved_at": data.provenance["retrieved_at"],
            "manual_metrics": "; ".join(data.provenance.get("manual_values", {})),
            "warnings": "; ".join(warnings),
        }
        return row


def report_tickers(args):
    """Tickers from the command line and/or --file, de-duplicated."""
    raw = list(args.tickers)
    if args.file:
        file = args.file if args.file.is_absolute() else args.root / args.file
        text = file.read_text()
        first = text.splitlines()[0].lower() if text.strip() else ""
        if "ticker" in first.replace(" ", "").split(","):
            raw += pd.read_csv(file).iloc[:, :].pipe(
                lambda df: df[[c for c in df.columns if c.strip().lower() == "ticker"][0]]
            ).dropna().astype(str).tolist()
        else:
            raw += [t for t in re.split(r"[,\s]+", text) if t]
    # Validation happens per ticker in the report loop so one typo becomes an ERROR row.
    tickers = list(dict.fromkeys(t.upper().strip() for t in raw if t.strip()))
    if not tickers:
        raise ValueError("Give at least one ticker, e.g. report AAPL MSFT VT, or --file list.txt")
    return tickers


def detect_kind(research, ticker, catalogue, role):
    """stock/etf from config/tickers.csv when listed there, otherwise from Yahoo's quote type."""
    if ticker in catalogue.index:
        return catalogue.loc[ticker, "kind"], catalogue.loc[ticker, "role"]
    quote_type = str(research.get(ticker).facts.get("quote_type") or "").upper()
    if not quote_type and not research.args.demo:
        import yfinance as yf

        # Caches written before quote_type was recorded lack it; ask Yahoo directly.
        quote_type = str((yf.Ticker(ticker).get_info() or {}).get("quoteType") or "").upper()
    if quote_type in ("ETF", "MUTUALFUND"):
        return "etf", role
    if quote_type == "EQUITY" or research.args.demo:
        return "stock", "core"
    raise ValueError(f"{ticker}: unsupported or unknown Yahoo quote type {quote_type!r}")


FULL_COMPONENTS = [
    ("Configured portfolio analysis", "portfolio", ["portfolio"]),
    ("Configured portfolio correlations", "correlations", ["correlations"]),
    ("Walk-forward: fixed weights, quarterly rebalance", "walk_forward", ["walk-forward"]),
    ("Walk-forward: rolling re-fit", "walk_forward_refit", ["walk-forward", "--refit"]),
    ("Funding model", "model", ["model"]),
    ("Stress scenarios", "stress", ["stress"]),
    ("Monte Carlo", "monte_carlo", ["monte-carlo"]),
    ("Allocation frontier", "frontier", ["frontier"]),
    ("Gao ETF gates (selected tickers)", "gao_gates", ["gao-gates"]),
    ("Gao percentile scores (selected universe)", "gao_score", ["gao-score"]),
    ("Gao liability, bootstrap, nested and stress models", "gao_sim", ["gao-sim", "--stage", "all"]),
    ("Advanced risk (configured portfolio)", "advanced_risk", ["advanced-risk"]),
]


def run_components(args, out, notes, roster=None):
    """Read only hash-verified outputs of THIS invocation, never stale folder globs."""
    documents, evidence, executions = [], [], []
    common = ["--root", str(args.root)]
    common += ["--demo"] if args.demo else []
    common += ["--refresh"] if args.refresh else []
    common += ["--overrides", str(args.overrides)] if args.overrides else []
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%f")
    for title, slug, command in FULL_COMPONENTS:
        folder = out / "components" / stamp / slug
        extra = []
        if command[0] in ("gao-gates", "gao-score"):
            if roster is None:
                executions.append(unified.status_row(title, "SKIPPED", "No successfully analysed tickers"))
                continue
            extra = ["--tickers-file", str(roster.resolve())]
        stderr = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
            code = main(command + common + extra + ["--output", str(folder)])
        if code:
            reason = f"Exit {code}: {stderr.getvalue().strip()}"
            notes.append(f"Component '{title}' failed: {reason}")
            executions.append(unified.status_row(title, "ERROR", reason))
            continue
        manifests = list(folder.glob("manifest_*.json"))
        if len(manifests) != 1:
            executions.append(unified.status_row(title, "ERROR", "Missing unique current-run manifest"))
            continue
        manifest = json.loads(manifests[0].read_text())
        pages = []
        # Gao commands regenerate per-security reports as inputs. The parent already
        # contains those values; include the new engine outputs only, not duplicates.
        ticker_stems = set()
        if slug in ("gao_gates", "gao_score"):
            for name in manifest["outputs"]:
                if name.endswith(".json"):
                    payload = json.loads((folder / name).read_text())
                    if payload.get("FACT", {}).get("ticker"):
                        ticker_stems.add(Path(name).stem)
        for name, digest in manifest["outputs"].items():
            path = folder / name
            if not path.resolve().is_relative_to(folder.resolve()):
                raise ValueError("Component output outside its directory")
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError(f"Component output hash mismatch: {path}")
            if path.stem in ticker_stems:
                continue
            if path.suffix == ".json":
                sections = json.loads(path.read_text())
                if "CALCULATION" in sections:
                    scope = "selected ticker universe" if slug in ("gao_gates", "gao_score") else title
                    evidence.append((slug + "/" + path.stem, sections, path.relative_to(out).as_posix(), scope))
            elif path.suffix == ".md":
                pages.append(path.read_text())
        executions.append(unified.status_row(title, "COMPLETE", "Current-run manifest verified"))
        documents.append((title, "\n".join(pages)))
    return documents, evidence, executions


def basket_analytics(research, report, tickers, skip_factors):
    """Ledoit-Wolf shrunk covariance, Euler risk contributions and Fama-French regression for
    an equal-weight basket of the given tickers; returns (title, markdown)."""
    wc = load_wins_config(research.args.root)
    data = {t: research.get(t) for t in tickers}
    warnings, calc = [], {}
    # One short-history listing would otherwise cap the common window for the whole basket.
    need_days = (
        max(wc["risk"]["min_observations"] * 5, wc["factors"]["min_observations"] * 21) + 10
    )
    short = [t for t in tickers if len(data[t].prices) < need_days]
    if short and len(tickers) - len(short) >= 2:
        warnings.append(
            f"Excluded from the equal-weight basket (history under {need_days} trading days, too "
            "short for the covariance/factor windows): "
            + ", ".join(f"{t} ({len(data[t].prices)}d)" for t in short)
        )
        tickers = [t for t in tickers if t not in short]
        data = {t: data[t] for t in tickers}
    weights = pd.Series(1 / len(tickers), index=tickers)
    try:
        weekly = weekly_returns(data, tickers, wc["risk"]["lookback_weeks"])
        if len(weekly) < wc["risk"]["min_observations"]:
            raise ValueError(
                f"Only {len(weekly)} weekly observations; need {wc['risk']['min_observations']}"
            )
        shrunk, delta, _ = ledoit_wolf_shrinkage(weekly)
        risk_df, vol = euler_risk_contributions(weights, shrunk)
        report.table("unified_basket_risk_contributions", risk_df)
        report.table("unified_basket_shrunk_covariance", shrunk.rename_axis("ticker").reset_index())
        calc.update(
            {
                "weekly_observations": len(weekly),
                "ledoit_wolf_shrinkage_delta": delta,
                "basket_volatility_annualized": vol,
                "risk_contributions": risk_df.to_dict("records"),
            }
        )
    except Exception as exc:
        warnings.append("Risk contribution unavailable: " + str(exc))
    if skip_factors or research.args.demo:
        warnings.append("Factor regression skipped (demo data or --skip-factors)")
    else:
        try:
            factors = fetch_fama_french_factors(
                research.args.root / "data_cache",
                wc["factors"]["five_factor_url"],
                wc["factors"]["momentum_url"],
                wc["factors"]["cache_hours"],
            )
            factors = factors[factors.index >= factors.index.max() - wc["factors"]["lookback_months"] + 1]
            monthly = monthly_portfolio_returns(data, weights.to_dict())
            calc["factor_regression"] = factor_regression(
                monthly, factors, wc["factors"]["min_observations"]
            )
        except Exception as exc:
            warnings.append("Factor regression unavailable: " + str(exc))
    sections = {
        "FACT": {"sources": [d.provenance for d in data.values()]},
        "CALCULATION": calc,
        "ASSUMPTION": {
            "weights": "EQUAL WEIGHT across the analysed tickers; not your actual holdings",
            "config": wc,
            "methodology": "Ledoit-Wolf shrinkage of the weekly covariance (not a forecast); "
            "monthly Fama-French 5-factor + momentum regression, a separate series.",
        },
        "TEAM DECISION": {"decision": "Pending team judgment"},
        "DATA QUALITY": {"warnings": warnings},
    }
    report.report("unified_basket_analytics", "Basket risk and factor analytics", sections)
    body = "".join(
        f"### {name}\n\n" + unified.section_table(clean(content))
        for name, content in sections.items()
    )
    return "Basket risk and factor analytics (equal weight)", body, warnings


def correlation_outputs(research, report, s, tickers, prefix=""):
    """Write the correlation tables, heatmap and report; return the computed pieces."""
    data = {ticker_name(t): research.get(t) for t in dict.fromkeys(tickers)}
    r = portfolio_analysis.aligned_returns(data, s["research"]["min_observations"])
    r = r.loc[
        r.index >= r.index.max() - pd.DateOffset(years=s["research"]["lookback_years"])
    ]
    if len(r) < s["research"]["min_observations"]:
        raise ValueError("Insufficient common window")
    matrix = r.corr()
    pairs = []
    for i, a in enumerate(matrix.columns):
        for b in matrix.columns[i + 1 :]:
            pairs.append(
                {
                    "first": a,
                    "second": b,
                    "correlation": matrix.loc[a, b],
                    "potential_duplication": bool(
                        matrix.loc[a, b] > s["research"]["correlation_threshold"]
                    ),
                    **portfolio_analysis.overlap(data[a], data[b]),
                }
            )
    report.table(
        prefix + "correlation_matrix", matrix.rename_axis("ticker").reset_index()
    )
    report.table(prefix + "correlated_pairs", pd.DataFrame(pairs))
    report.savefig(prefix + "correlation_heatmap", heatmap(matrix))
    report.report(
        prefix + "correlation_report",
        "Candidate comparison",
        {
            "FACT": {"sources": report.sources},
            "CALCULATION": {
                "pairs": pairs,
                "observations": len(r),
                "start": str(r.index.min()),
                "end": str(r.index.max()),
            },
            "ASSUMPTION": {"threshold": s["research"]["correlation_threshold"]},
            "TEAM DECISION": {
                "interpretation": "High correlation flags potential duplication to investigate; partial holdings overlap is a lower bound"
            },
        },
    )
    return {
        "matrix": matrix,
        "pairs": pairs,
        "observations": len(r),
        "start": str(r.index.min()),
        "end": str(r.index.max()),
    }


def main(argv=None):
    args = parser().parse_args(argv)
    args.root = args.root.resolve()
    try:
        s, sc = config.load(args.root)
        research_command = args.command in (
            "stock",
            "etf",
            "screen",
            "portfolio",
            "correlations",
            "compare",
            "walk-forward",
            "wins-analytics",
            "report",
            *gao_cli.RESEARCH_COMMANDS,
            "advanced-risk",
        )
        out = args.output or args.root / "reports" / (
            "demo" if args.demo else "live" if research_command else "models"
        )
        report = Reporter(
            out,
            args.root,
            " ".join(sys.argv if argv is None else argv),
            {"strategy": s, "scoring": sc},
        )
        if args.command in gao_cli.GAO_COMMANDS:
            code = gao_cli.run(
                args, report, Research(args, s, sc, report) if research_command else None
            )
            report.finish()
            print(f"Reports: {report.out.resolve()}")
            return code
        if research_command:
            research = Research(args, s, sc, report)
            if args.command in ("stock", "etf"):
                row = research.security(args.ticker, args.command, getattr(args, "role", "core"))
                print(
                    f"{row['ticker']}: total score={row['total_score']}; coverage={row['score_coverage']:.0%}; failed rules={row['failed_rules']}"
                )
            elif args.command == "screen":
                file = args.file if args.file.is_absolute() else args.root / args.file
                tickers = pd.read_csv(file)
                rows = []
                for r in tickers.itertuples():
                    try:
                        rows.append(research.security(r.ticker, r.kind, r.role))
                    except Exception as exc:
                        rows.append(
                            {
                                "ticker": r.ticker,
                                "kind": r.kind,
                                "status": "ERROR",
                                "error": str(exc),
                            }
                        )
                report.table("screening_results", pd.DataFrame(rows))
                report.report(
                    "screening_summary",
                    "Screening run",
                    {
                        "FACT": {"rows": len(rows), "sources": report.sources},
                        "CALCULATION": {"errors": [r for r in rows if r["status"] == "ERROR"]},
                        "ASSUMPTION": {"config": "See manifest"},
                        "TEAM DECISION": {
                            "decision": "Review errors, missing metrics and rule failures before comparing scores"
                        },
                    },
                )
                print(
                    f"Screened {len(rows)} securities; {sum(r['status'] == 'ERROR' for r in rows)} errors"
                )
            elif args.command == "report":
                tickers = report_tickers(args)
                catalogue = pd.read_csv(args.root / "config/tickers.csv").set_index("ticker")
                rows, notes = [], []
                executions, component_evidence = [], []
                for ticker in tickers:
                    try:
                        kind, role = detect_kind(research, ticker, catalogue, args.role)
                        rows.append(research.security(ticker, kind, role))
                    except Exception as exc:
                        rows.append(
                            {"ticker": ticker, "kind": None, "status": "ERROR", "error": str(exc)}
                        )
                good = [r["ticker"] for r in rows if r["status"] == "OK"]
                correlation = None
                if len(good) >= 2:
                    try:
                        correlation = correlation_outputs(research, report, s, good, "unified_")
                    except Exception as exc:
                        notes.append(f"Correlation section unavailable: {exc}")
                        executions.append(unified.status_row("Correlation", "ERROR", str(exc)))
                components = []
                if len(good) >= 2:
                    try:
                        title, body, basket_warnings = basket_analytics(
                            research, report, good, args.skip_factors
                        )
                        components.append((title, body))
                        notes += basket_warnings
                    except Exception as exc:
                        notes.append(f"Basket analytics unavailable: {exc}")
                        executions.append(unified.status_row("Basket analytics", "ERROR", str(exc)))
                if len(good) < 2:
                    executions.append(unified.status_row("Correlation / basket analytics", "SKIPPED", "Requires at least two successful tickers"))
                if args.skip_factors or args.demo:
                    executions.append(unified.status_row("Fama-French regression", "SKIPPED", "Demo mode or --skip-factors", "equal-weight basket"))
                if args.full:
                    roster = None
                    if good:
                        roster_rows = []
                        for row in rows:
                            if row["status"] != "OK":
                                continue
                            subtype = catalogue.loc[row["ticker"], "subtype"] if "subtype" in catalogue and row["ticker"] in catalogue.index else None
                            roster_rows.append({"ticker": row["ticker"], "kind": row["kind"], "role": row["role"], "subtype": subtype})
                        report.table("unified_tickers", pd.DataFrame(roster_rows))
                        roster = report.out / "unified_tickers.csv"
                    docs, component_evidence, component_status = run_components(args, report.out, notes, roster)
                    components += docs
                    executions += component_status
                else:
                    executions += [unified.status_row(title, "SKIPPED", "Use --full to run this analysis") for title, _, _ in FULL_COMPONENTS]
                executions += [
                    unified.status_row("WInS export analytics", "SKIPPED", "Requires a holdings export; run wins-analytics --holdings FILE"),
                    unified.status_row("Conditional 2031 pledge", "SKIPPED", "Requires an observed 2031 value; run pledge --value VALUE"),
                    unified.status_row("Trading note", "SKIPPED", "Requires human trade details and rationale; no note or trade is invented"),
                ]
                executions += [unified.status_row("Security analysis", "ERROR", r["error"], r["ticker"]) for r in rows if r["status"] == "ERROR"]
                evidence = [(name, sections, name + ".json", "equal-weight basket" if name == "unified_basket_analytics" else None)
                            for name, sections in report.sections.items()] + component_evidence
                all_results = unified.results_frame(evidence, executions)
                report.table("unified_results", all_results)
                # Preserve source provenance and assumptions alongside the consolidated values in the manifest/archive.
                report.settings["unified_source_reports"] = {source: sections for _, sections, source, _ in evidence}
                report.settings["unified_execution_status"] = executions
                summary = pd.DataFrame(rows)
                lead = [c for c in unified.SUMMARY_COLUMNS[:6] if c in summary.columns]
                report.table(
                    "unified_summary", summary[lead + [c for c in summary.columns if c not in lead]]
                )
                for kind, table in unified.kind_frames(summary).items():
                    report.table(f"unified_summary_{kind}s", table)
                thresholds = [("stock", k, v) for k, v in sc["stock_rules"].items()] + [
                    (f"etf {role}", k, v)
                    for role, limits in sc["etf_rules"].items()
                    for k, v in limits.items()
                ]
                meta = {
                    "max_failed_rules": sc["pass_fail"]["max_failed_rules"],
                    "thresholds": thresholds,
                    "title": "Unified research report"
                    + (" • SYNTHETIC DEMO" if args.demo else ""),
                    "tickers": tickers,
                    "demo": args.demo,
                    "source": "synthetic demo" if args.demo else "Yahoo Finance via yfinance",
                    "heatmap": "unified_correlation_heatmap.png",
                    "notes": notes,
                }
                text = unified.build_markdown(
                    rows, research.security_sections, correlation, components, meta, all_results
                )
                report.document("unified_report", text, unified.to_html(text, report.out))
                model_cfg = scoring_model.load_model(args.root)
                rank_cfg = ranking.load_config(args.root)
                sectors = {
                    t: d.facts.get("sector") for t, d in research.data.items() if t in good
                }
                groups = {
                    "stock": ranking.rank_stocks(rows, sectors, model_cfg, rank_cfg),
                    **ranking.rank_etfs(
                        rows,
                        {t: d.facts for t, d in research.data.items() if t in good},
                        model_cfg,
                        rank_cfg,
                    ),
                }
                groups = {k: v for k, v in groups.items() if len(v)}
                if groups:
                    report.table("investment_ranking", ranking.combined_table(groups))
                    rank_text = ranking.build_markdown(
                        groups,
                        research.security_sections,
                        components if args.full else [],
                        {
                            "demo": args.demo,
                            "source": meta["source"],
                            "ranking_as_of": rank_cfg["as_of"],
                            "category_weights": model_cfg["stock_weights"],
                            "etf_growth_weights": model_cfg["etf_growth_weights"],
                            "etf_bond_weights": model_cfg["etf_bond_weights"],
                            "min_total_score": rank_cfg["eligibility"]["min_total_score"],
                            "max_names": rank_cfg["eligibility"]["max_names"],
                            "max_position": rank_cfg["weights"]["max_position"],
                            "etf_min_score": rank_cfg["etf"]["min_observed_score"],
                            "etf_min_coverage": rank_cfg["etf"]["min_coverage_for_weight"],
                            "etf_max_names": rank_cfg["etf"]["max_names"],
                            "etf_max_position": rank_cfg["etf"]["max_position"],
                        },
                    )
                    report.document(
                        "investment_ranking", rank_text, unified.to_html(rank_text, report.out)
                    )
                print(
                    f"Unified report: {len(good)} analysed, {len(rows) - len(good)} errors"
                    + (f"; {len(components)} portfolio components" if args.full else "")
                )
            elif args.command == "portfolio":
                fit = research.fit(
                    ticker_name(args.candidate) if args.candidate else None, args.weight
                )
                report.report(
                    "portfolio_report",
                    "Portfolio analysis",
                    {
                        "FACT": {"sources": report.sources},
                        "CALCULATION": fit,
                        "ASSUMPTION": {
                            "funding": "Candidate purchase funded by proportional sales; daily constant-weight historical comparison",
                            "expected_volatility": "Historical covariance estimate, not a forecast",
                        },
                        "TEAM DECISION": {"configured_portfolio": research.pf.to_dict("records")},
                    },
                )
            elif args.command == "advanced-risk":
                result = research.advanced_risk()
                report.table("advanced_expected_returns", result["returns_table"])
                if len(result["view_table"]):
                    report.table("advanced_bl_views", result["view_table"])
                if result["cvar_frontier"] is not None:
                    report.table("advanced_mean_cvar_frontier", result["cvar_frontier"])
                if result["michaud"] is not None:
                    report.table("advanced_michaud_frontier", result["michaud"])
                report.report(
                    "advanced_risk_report",
                    "Advanced risk and return assumptions",
                    {
                        "FACT": {
                            "sources": report.sources,
                            "weekly_observations": result["weekly_observations"],
                        },
                        "CALCULATION": {
                            "tail_diagnostics": result["tail"],
                            "garch11": result["garch"],
                            "ledoit_wolf_shrinkage_delta": result["shrinkage_delta"],
                            "black_litterman": result["returns_table"].to_dict("records"),
                            "configured_portfolio_on_cvar_basis": result["current"],
                            "mean_cvar_frontier": (
                                None
                                if result["cvar_frontier"] is None
                                else result["cvar_frontier"].to_dict("records")
                            ),
                            "michaud_frontier": (
                                None
                                if result["michaud"] is None
                                else result["michaud"].to_dict("records")
                            ),
                            "michaud_resamples_used": result["michaud_resamples"],
                        },
                        "ASSUMPTION": {
                            "config": result["config"],
                            "constraints": result["constraints"],
                            "methodology": "Tail stats on daily returns of constant target weights; GARCH(1,1) "
                            "Gaussian QMLE, forecast is a model output not a prediction; Black-Litterman prior "
                            "is reverse-optimized from the configured portfolio weights as an equilibrium PROXY "
                            "(not market-cap weights) using a Ledoit-Wolf weekly covariance; frontiers use "
                            "historical weekly scenarios re-centred on the posterior returns. Position cap and "
                            "sleeve bounds are PLACEHOLDERS until the IPS is final.",
                        },
                        "TEAM DECISION": {
                            "decision": "Frontiers are evidence curves, not recommendations. Pending team judgment",
                            "configured_portfolio": research.pf.to_dict("records"),
                        },
                        "DATA QUALITY": {"warnings": result["warnings"]},
                    },
                )
                print(
                    f"Advanced risk: CF VaR={result['tail']['cornish_fisher_var']}, "
                    f"GARCH forecast vol={result['garch']['forecast_vol']}, "
                    f"calmar={result['tail']['calmar']}"
                )
            elif args.command == "wins-analytics":
                result = research.wins_analytics(
                    args.holdings, args.transactions, args.skip_factors
                )
                report.table(
                    "wins_current_weights",
                    result["current_weights"].rename("weight").rename_axis("ticker").reset_index(),
                )
                report.table("wins_trades", result["trades"])
                report.table("wins_strategic_notes", result["notes"])
                if result["risk_contributions"] is not None:
                    report.table("wins_risk_contributions", result["risk_contributions"])
                if result["bond_profile"] is not None:
                    report.table("wins_bond_sleeve", result["bond_profile"]["holdings"])
                report.report(
                    "wins_analytics_report",
                    "WInS holdings analytics",
                    {
                        "FACT": {
                            "sources": report.sources,
                            "total_value": result["total_value"],
                            "holding_count": len(result["holdings"]),
                        },
                        "CALCULATION": {
                            "trades": result["trades"].to_dict("records"),
                            "portfolio_volatility": result["portfolio_vol"],
                            "ledoit_wolf_shrinkage_delta": result["shrinkage_delta"],
                            "factor_regression": result["factor_result"],
                            "bond_sleeve": {
                                k: v
                                for k, v in (result["bond_profile"] or {}).items()
                                if k != "holdings"
                            },
                            "strategic_role_notes": result["notes"].to_dict("records"),
                        },
                        "ASSUMPTION": {
                            "config": result["config"],
                            "target_portfolio": research.pf.to_dict("records"),
                            "methodology": "Current weights from the WInS export at its own prices; target weights "
                            "from config/portfolio.csv; risk from a Ledoit-Wolf shrunk weekly covariance (not a "
                            "forecast); factor regression is monthly, separate data from the weekly risk series; "
                            "strategic-role notes are DRAFT text, not Trading Notes language.",
                        },
                        "TEAM DECISION": {"decision": "Pending team judgment"},
                        "DATA QUALITY": {"warnings": result["warnings"]},
                    },
                )
                print(
                    f"WInS analytics: {len(result['trades'])} ticker rows, "
                    f"{(result['trades'].action != 'HOLD').sum()} trades flagged, "
                    f"portfolio vol={result['portfolio_vol']}"
                )
            elif args.command == "walk-forward" and args.refit:
                result = research.refit_walk_forward(
                    args.formation_years, args.test_months, args.start_value
                )
                equity = result["equity_curve"].rename("equity").to_frame()
                report.table(
                    "walk_forward_refit_equity_curve", equity.rename_axis("date").reset_index()
                )
                report.table("walk_forward_refit_folds", pd.DataFrame(result["folds"]))
                report.savefig(
                    "walk_forward_refit_equity_curve",
                    equity_curve_chart(equity, result["fold_test_dates"]),
                )
                report.report(
                    "walk_forward_refit_report",
                    "Walk-forward re-fit portfolio simulation",
                    {
                        "FACT": {
                            "sources": report.sources,
                            "period_start": result["period_start"],
                            "period_end": result["period_end"],
                            "fold_count": len(result["folds"]),
                        },
                        "CALCULATION": {
                            "summary": result["summary"],
                            "folds": result["folds"],
                            "weight_turnover": result["weight_turnover"],
                            "average_weight_turnover": result["average_weight_turnover"],
                        },
                        "ASSUMPTION": {
                            "formation_years": result["formation_years"],
                            "test_months": result["test_months"],
                            "methodology": "Each fold re-optimizes minimum-variance weights on a trailing formation window using only data strictly before that fold's test window, holds those weights through the test window with no mid-window rebalancing, then rolls forward; capital compounds across folds. Out-of-sample by construction — the optimizer never sees the data it is tested on.",
                            "risk_free_rate": s["model"]["risk_free_rate"],
                        },
                        "TEAM DECISION": {
                            "configured_portfolio": research.pf.to_dict("records"),
                            "decision": "Pending team judgment",
                        },
                    },
                )
                summ = result["summary"]
                print(
                    f"Walk-forward refit {result['period_start']}..{result['period_end']} "
                    f"({len(result['folds'])} folds): CAGR={summ['cagr']:.2%} "
                    f"final=${summ['final_value']:,.0f} avg turnover="
                    f"{result['average_weight_turnover']:.0%}"
                    if result["average_weight_turnover"] is not None
                    else ""
                )
            elif args.command == "walk-forward":
                result = research.walk_forward(args.rebalance, args.start_value)
                equity = result["equity_curve"]
                report.table(
                    "walk_forward_equity_curve", equity.rename_axis("date").reset_index()
                )
                report.savefig(
                    "walk_forward_equity_curve",
                    equity_curve_chart(equity, result["rebalance_dates"]),
                )
                report.report(
                    "walk_forward_report",
                    "Walk-forward portfolio simulation",
                    {
                        "FACT": {
                            "sources": report.sources,
                            "period_start": result["period_start"],
                            "period_end": result["period_end"],
                            "observations": result["observations"],
                        },
                        "CALCULATION": {
                            "summary": result["summary"],
                            "rebalance_frequency": result["rebalance_frequency"],
                            "rebalance_count": len(result["rebalance_dates"]),
                            "rebalance_dates": result["rebalance_dates"],
                        },
                        "ASSUMPTION": {
                            "weights": result["weights"],
                            "methodology": "Target weights allocated at window start; portfolio drifts with realized daily returns and resets to target weights at each calendar rebalance date. No forecast, no automatic buy/sell signal — mechanical calendar rebalancing against historical market data only.",
                            "risk_free_rate": s["model"]["risk_free_rate"],
                        },
                        "TEAM DECISION": {
                            "configured_portfolio": research.pf.to_dict("records"),
                            "decision": "Pending team judgment",
                        },
                    },
                )
                reb = result["summary"]["rebalanced"]
                bh = result["summary"]["buy_and_hold"]
                print(
                    f"Walk-forward {result['period_start']}..{result['period_end']}: "
                    f"rebalanced CAGR={reb['cagr']:.2%} final=${reb['final_value']:,.0f}; "
                    f"buy-and-hold CAGR={bh['cagr']:.2%} final=${bh['final_value']:,.0f}"
                )
            else:
                tickers = (
                    args.tickers
                    if args.command == "compare"
                    else pd.read_csv(args.root / "config/tickers.csv").ticker.tolist()
                )
                prefix = "comparison_" if args.command == "compare" else ""
                if args.command == "compare":
                    catalogue = pd.read_csv(args.root / "config/tickers.csv").set_index("ticker")
                    comparison_rows = []
                    for ticker in dict.fromkeys(ticker_name(t) for t in tickers):
                        if ticker not in catalogue.index:
                            raise ValueError(
                                f"Add {ticker} with kind and role to config/tickers.csv before comparing"
                            )
                        entry = catalogue.loc[ticker]
                        comparison_rows.append(
                            research.security(ticker, entry["kind"], entry["role"])
                        )
                    report.table("comparison_results", pd.DataFrame(comparison_rows))
                correlation_outputs(research, report, s, tickers, prefix)
        else:
            c, m = s["case"], s["model"]
            required = reserve(s)
            facts = {
                "source": "Supplied Gao Case Study pages 2–4",
                "retrieval_date": "2026-10-10 (local supplied files)",
                "case": c,
                "missing_metrics": "No live market yield curve; all forward yields are assumptions",
            }
            decision = {
                "strategies": s["strategies"],
                "cushion": m["cushion"],
                "funding_certainty_target": m["funding_certainty_target"],
            }
            assumptions = {
                **m,
                "methodology": "assumptions.md; beginning-year flows; no WInS gains; six growth periods",
            }
            if args.command == "model":
                reserves, fv, inflation = model_tables(s)
                report.table("reserve_sensitivity", reserves)
                report.table("future_value", fv)
                report.table("inflation", inflation)
                spot = None
                if args.ladder_yields:
                    spot_frame = pd.read_csv(args.ladder_yields).set_index("year")
                    expected = list(
                        range(c["payment_start"], c["payment_start"] + c["payment_count"])
                    )
                    if spot_frame.index.duplicated().any() or set(spot_frame.index) != set(
                        expected
                    ):
                        raise ValueError("Ladder CSV must contain every payment year exactly once")
                    spot = spot_frame.loc[expected, "yield"].to_numpy()
                    assumptions["manually_supplied_ladder_yields"] = {
                        "source_file": str(args.ladder_yields),
                        "rows": spot_frame.reset_index().to_dict("records"),
                        "status": "Assumed spot yields; not verified executable quotes",
                    }
                ladder = reserve_schedule(
                    m["reserve_yield"],
                    c["annual_payment"],
                    c["payment_count"],
                    c["payment_start"],
                    spot,
                )
                report.table("treasury_ladder", ladder)
                for rate in m["reserve_yields"]:
                    report.table(
                        f"payment_schedule_{rate:.3f}",
                        reserve_schedule(
                            rate,
                            c["annual_payment"],
                            c["payment_count"],
                            c["payment_start"],
                        ),
                    )
                draft_pv = {0.03: 439305, 0.04: 421767, 0.05: 405391}
                audit = [
                    {
                        "yield": r,
                        "draft": v,
                        "recalculated": reserve(s, r),
                        "difference": reserve(s, r) - v,
                    }
                    for r, v in draft_pv.items()
                ]
                report.report(
                    "funding_model",
                    "Laura's operating reserve and growth model",
                    {
                        "FACT": facts,
                        "CALCULATION": {
                            "reserve_sensitivity": reserves.to_dict("records"),
                            "future_values": fv.to_dict("records"),
                            "draft_reserve_audit": audit,
                            "ladder_cost": float(ladder.present_value.sum()),
                        },
                        "ASSUMPTION": assumptions,
                        "TEAM DECISION": decision,
                    },
                )
                fig, ax = plt.subplots()
                ax.bar(
                    reserves["yield"].map(lambda x: f"{x:.0%}"),
                    reserves.required_reserve / 1000,
                    color="#176b70",
                )
                ax.set(
                    xlabel="Assumed reserve yield",
                    ylabel="Reserve ($ thousands)",
                    title="Ten beginning-year $50,000 payments • first payment immediate",
                )
                report.savefig("reserve_sensitivity", fig)
                print(reserves.to_string(index=False))
            elif args.command == "monte-carlo":
                summary, paths = simulate(s, args.simulations, args.seed)
                report.table("monte_carlo_summary", summary)
                for name, frame in paths.items():
                    report.table("simulation_paths_" + name, frame)
                report.savefig(
                    "funding_distribution",
                    distribution_chart(paths, required, m["cushion"]),
                )
                assumptions.update(
                    simulations=args.simulations or m["simulations"],
                    seed=m["seed"] if args.seed is None else args.seed,
                )
                audit = []
                for name, median, success, facility in [
                    ("glide", 615000, 0.961, 143000),
                    ("constant_60_40", 626000, 0.951, 155000),
                    ("high_equity", 654000, 0.904, 182000),
                ]:
                    if name in summary.strategy.values:
                        row = summary.set_index("strategy").loc[name]
                        audit.append(
                            {
                                "strategy": name,
                                "median_difference_from_draft": row.portfolio_p50 - median,
                                "reserve_probability_difference_from_draft": row.reserve_success
                                - success,
                                "facility_median_difference_from_draft": row.facility_p50
                                - facility,
                            }
                        )
                report.report(
                    "monte_carlo_report",
                    "Funding reliability under model assumptions",
                    {
                        "FACT": facts,
                        "CALCULATION": {
                            "summary": summary.to_dict("records"),
                            "draft_audit": audit,
                        },
                        "ASSUMPTION": assumptions,
                        "TEAM DECISION": decision,
                    },
                )
                print(
                    summary[
                        [
                            "strategy",
                            "portfolio_p50",
                            "reserve_success",
                            "reserve_cushion_success",
                            "facility_p50",
                        ]
                    ].to_string(index=False)
                )
            elif args.command == "pledge":
                frame = pledge(s, args.value, args.simulations, args.seed)
                report.table("pledge_ranges", frame)
                assumptions.update(
                    simulations=args.simulations or m["simulations"],
                    seed=m["seed"] if args.seed is None else args.seed,
                )
                report.report(
                    "pledge_report",
                    "Conditional 2031 communication evidence",
                    {
                        "FACT": facts,
                        "CALCULATION": frame.to_dict("records"),
                        "ASSUMPTION": assumptions,
                        "TEAM DECISION": {
                            "range_rule": "Rounded lower quantile to rounded upper quantile; interval coverage differs from floor confidence",
                            **decision,
                        },
                    },
                )
                print(frame.to_string(index=False))
            elif args.command == "stress":
                frame = stress(s)
                report.table("stress_tests", frame)
                report.report(
                    "stress_report",
                    "Stylized late shock scenarios",
                    {
                        "FACT": facts,
                        "CALCULATION": frame.to_dict("records"),
                        "ASSUMPTION": {
                            "shocks": s["stress"],
                            "warning": "Draft illustrative shocks, NOT verified historical replay; strategy-specific expected path before/after shock",
                            **assumptions,
                        },
                        "TEAM DECISION": decision,
                    },
                )
                print(frame[frame.worst_tested_year].to_string(index=False))
            elif args.command == "frontier":
                rows = [
                    allocation(
                        w,
                        **{
                            k: m[k]
                            for k in (
                                "stock_return",
                                "bond_return",
                                "stock_volatility",
                                "bond_volatility",
                                "correlation",
                                "risk_free_rate",
                            )
                        },
                    )
                    for w in np.linspace(0, 1, 11)
                ]
                # Liability probabilities alongside static risk/return, using constant allocations.
                from copy import deepcopy

                trial = deepcopy(s)
                years = list(next(iter(s["strategies"].values())))
                trial["strategies"] = {
                    f"{i * 10}% equity": {y: i / 10 for y in years} for i in range(11)
                }
                sims, _ = simulate(trial)
                for i, row in enumerate(rows):
                    row.update(
                        reserve_success=float(sims.iloc[i].reserve_success),
                        reserve_cushion_success=float(sims.iloc[i].reserve_cushion_success),
                    )
                frame = pd.DataFrame(rows)
                report.table("allocation_frontier", frame)
                fig, ax = plt.subplots()
                ax.plot(frame.volatility * 100, frame.expected_return * 100, color="#176b70")
                for row in rows:
                    ax.annotate(
                        f"{row['stock_weight']:.0%}",
                        (row["volatility"] * 100, row["expected_return"] * 100),
                        xytext=(4, 4),
                        textcoords="offset points",
                        fontsize=8,
                    )
                ax.set(
                    xlabel="Annual volatility (%)",
                    ylabel="Expected annual return (%)",
                    title="Two-asset opportunity set • labels show equity weights",
                )
                report.savefig("allocation_frontier", fig)
                report.report(
                    "frontier_report",
                    "Allocation trade-offs",
                    {
                        "FACT": facts,
                        "CALCULATION": rows,
                        "ASSUMPTION": assumptions,
                        "TEAM DECISION": {
                            "interpretation": "Highest Sharpe is not automatically suitable. Compare reserve funding probability and flexibility; opportunity set includes dominated allocations."
                        },
                    },
                )
        report.finish()
        print(f"Reports: {report.out.resolve()}")
        return (
            1
            if args.command in ("screen", "report") and (
                any(r["status"] == "ERROR" for r in rows)
                or (args.command == "report" and any(r["status"] == "ERROR" for r in executions))
            )
            else 0
        )
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
