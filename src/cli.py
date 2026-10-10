"""Run python -m src.cli --help from the repository root."""

import argparse
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import config, etf_analysis, portfolio_analysis, scoring, stock_analysis
from .data_provider import (
    DemoProvider,
    YahooProvider,
    read_overrides,
    ticker_name,
    with_overrides,
)
from .monte_carlo import pledge, simulate
from .reporting import Reporter, distribution_chart, heatmap
from .reserve_model import model_tables, reserve, reserve_schedule
from .risk_metrics import allocation
from .stress_testing import stress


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
        if name in ("stock", "etf"):
            s.add_argument("ticker")
        if name == "etf":
            s.add_argument("--role", choices=["core", "satellite", "bond"], default="core")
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
        if name == "model":
            s.add_argument(
                "--ladder-yields",
                type=Path,
                help="CSV with year,yield for every payment year; assumed spot yields",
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
            rules = []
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
            "source": data.provenance["source"],
            "retrieved_at": data.provenance["retrieved_at"],
            "manual_metrics": "; ".join(data.provenance.get("manual_values", {})),
            "warnings": "; ".join(warnings),
        }
        return row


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
        return 1 if args.command == "screen" and any(r["status"] == "ERROR" for r in rows) else 0
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
