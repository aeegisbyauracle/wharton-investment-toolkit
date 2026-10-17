"""CLI handlers for the Gao engine: gao-gates, gao-score, gao-sim, trading-note.

All output goes through Reporter (FACT / CALCULATION / ASSUMPTION / TEAM DECISION sections).
Nothing here recommends a trade.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from . import gates as gates_mod
from . import scoring_model as sm
from .gao_sim import build_engine, compare_strategies, historical_returns, surplus_chart
from .gao_stress import run_stress, stress_chart
from .liabilities import defeasance_table, payment_schedule, pv, Curve
from .nested_sim import run_nested, tradeoff_chart
from .trading_note import build_note, note_sections

GAO_COMMANDS = ("gao-gates", "gao-score", "gao-sim", "trading-note")
RESEARCH_COMMANDS = ("gao-gates", "gao-score", "trading-note")
DECISION = {"decision": "Pending team judgment; evidence only, no automatic buy/sell decision"}


def add_arguments(name, s):
    if name == "gao-gates":
        s.add_argument("--tickers-file", type=Path, default=Path("config/tickers.csv"))
    if name == "gao-score":
        s.add_argument("--tickers-file", type=Path, default=Path("config/tickers.csv"))
    if name == "gao-sim":
        s.add_argument(
            "--stage",
            choices=["liabilities", "mc", "nested", "stress", "all"],
            default="all",
        )
        s.add_argument("--simulations", type=int)
    if name == "trading-note":
        s.add_argument("ticker")
        s.add_argument("--kind", choices=["stock", "etf"], default="etf")
        s.add_argument("--side", choices=["buy", "sell"], required=True)
        s.add_argument("--quantity", type=float, required=True)
        s.add_argument("--price", type=float, required=True)
        s.add_argument("--sleeve", choices=["core", "satellite", "bond", "stock"], required=True)
        s.add_argument("--rationale", required=True, help="Your words; never generated")
        s.add_argument("--reflection", help="<=100 words")
        s.add_argument("--daily-volume", type=float)
        s.add_argument("--security-type", choices=["common_stock", "etf", "adr", "other"])
        s.add_argument("--tickers-file", type=Path, default=Path("config/tickers.csv"))
        s.add_argument("--record-trade", action="store_true", help="Increment the 200-trade counter")


def _num(x):
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else np.nan


def _roster(research, root, tickers_file):
    path = tickers_file if tickers_file.is_absolute() else root / tickers_file
    return pd.read_csv(path)


def collect(research, roster):
    """Run security() per ticker; returns {ticker: (kind, role, subtype, row, facts)}."""
    out = {}
    for r in roster.itertuples():
        row = research.security(r.ticker, r.kind, r.role)
        facts = research.get(r.ticker).facts
        out[r.ticker] = (r.kind, r.role, getattr(r, "subtype", None), row, facts)
    return out


def gate_inputs(ticker, role, subtype, row):
    return {
        "ticker": ticker,
        "asset_class": "bond" if role == "bond" else "equity",
        "subtype": subtype if isinstance(subtype, str) else None,
        "expense_ratio": row.get("expense_ratio"),
        "aum": row.get("aum"),
        "history_years": row.get("history_years"),
        "top10_concentration": row.get("top10_concentration"),
        "as_of": str(row.get("retrieved_at", ""))[:10] or None,
    }


def score_universe(collected, cfg, as_of):
    stocks, growth, bonds = [], [], []
    for t, (kind, role, _sub, row, facts) in collected.items():
        if kind == "stock":
            stocks.append(
                {
                    "ticker": t,
                    "sector": facts.get("sector"),
                    "roe": _num(row.get("return_on_equity")),
                    "profit_margin": _num(row.get("profit_margin")),
                    "debt_to_equity": _num(row.get("debt_equity")),
                    "fcf_yield": _num(row.get("fcf_yield")),
                    "forward_pe": _num(row.get("forward_pe")),
                    "volatility": _num(row.get("volatility")),
                    "vol_change": _num(row.get("volatility_change")),
                    "price_to_sma200": _num(row.get("price_to_sma200")),
                }
            )
        else:
            rec = {
                "ticker": t,
                "expense_ratio": _num(row.get("expense_ratio")),
                "top10_concentration": _num(row.get("top10_concentration")),
                "volatility": _num(row.get("volatility")),
                "aum": _num(row.get("aum")),
                "vol_change": _num(row.get("volatility_change")),
                "client_alignment": _num(row.get("client_alignment")),
                "maturity_years": _num(facts.get("weighted_avg_maturity")),
            }
            (bonds if role == "bond" else growth).append(rec)
    out = {}
    if stocks:
        out["stock"] = sm.score_stocks(pd.DataFrame(stocks), cfg)
    if growth:
        out["etf_growth"] = sm.score_etfs(pd.DataFrame(growth), cfg, "growth", as_of)
    if bonds:
        out["etf_bond"] = sm.score_etfs(pd.DataFrame(bonds), cfg, "bond", as_of)
    return out


WEIGHT_KEY = {"stock": "stock_weights", "etf_growth": "etf_growth_weights", "etf_bond": "etf_bond_weights"}


def run_gates(args, report, research):
    cfg = gates_mod.load_gates(args.root)
    collected = collect(research, _roster(research, args.root, args.tickers_file))
    results, rows = [], []
    for t, (kind, role, sub, row, _f) in collected.items():
        if kind != "etf":
            continue
        res = gates_mod.etf_gates(gate_inputs(t, role, sub, row), cfg)
        results.append(res)
        rows.append({"ticker": t, "overall": res["overall"], **{g["gate"]: g["status"] for g in res["gates"]}})
    report.table("etf_gate_results", pd.DataFrame(rows))
    report.report(
        "etf_gates_report",
        "ETF hard gates",
        {
            "FACT": {"config_as_of": cfg["as_of"], "sources": report.sources},
            "CALCULATION": {"results": results},
            "ASSUMPTION": {"gates": cfg["etf_gates"], "source": cfg["source"]},
            "TEAM DECISION": DECISION,
        },
    )
    print(pd.DataFrame(rows).to_string(index=False))
    return 0


def run_score(args, report, research):
    cfg = sm.load_model(args.root)
    collected = collect(research, _roster(research, args.root, args.tickers_file))
    as_of = cfg["as_of"]
    scored = score_universe(collected, cfg, as_of)
    sens_cfg = cfg["sensitivity"]
    sensitivity = {}
    for name, frame in scored.items():
        report.table(f"gao_scores_{name}", frame)
        cats = [c + "_score" for c in cfg[WEIGHT_KEY[name]]]
        if len(frame) >= 2:
            cat_frame = frame.set_index("ticker")[cats].rename(columns=lambda c: c[: -len("_score")])
            sens = sm.weight_sensitivity(
                cat_frame, cfg[WEIGHT_KEY[name]], sens_cfg["seed"], sens_cfg["draws"],
                sens_cfg["concentration"], sens_cfg["top_n"],
            )
            report.table(f"gao_weight_sensitivity_{name}", sens)
            sensitivity[name] = sens.to_dict("records")
        else:
            sensitivity[name] = "fewer than 2 securities; sensitivity not meaningful"
    report.report(
        "gao_scoring_report",
        "Percentile-rank scoring and weight sensitivity",
        {
            "FACT": {"config_as_of": as_of, "sources": report.sources},
            "CALCULATION": {
                "scores": {k: v.to_dict("records") for k, v in scored.items()},
                "top_n_frequency_under_dirichlet_weights": sensitivity,
            },
            "ASSUMPTION": {
                "method": cfg["method"],
                "weights": {k: cfg[v] for k, v in WEIGHT_KEY.items()},
                "sensitivity": sens_cfg,
                "note": "Weights are team preferences; ranks are within sector; NaN never zero-filled.",
            },
            "TEAM DECISION": DECISION,
        },
    )
    for name, frame in scored.items():
        print(name, frame[["ticker", "total_score", "coverage"]].to_string(index=False))
    return 0


def run_sim(args, report):
    engine = build_engine(args.root)
    if args.simulations:
        engine.sim["simulations"] = args.simulations
    stage, sim, liab = args.stage, engine.sim, engine.liab
    facts = {
        "simulation_as_of": sim["as_of"],
        "curve_as_of": liab["curve"]["as_of"],
        "curve_source": liab["curve"]["source"],
        "seed": sim["seed"],
    }
    assumptions = {"simulation": sim, "liabilities": liab}
    sched = payment_schedule(liab)
    if stage in ("liabilities", "all"):
        base = Curve.from_config(liab)
        table = defeasance_table(liab, range(sim["start_year"], sim["end_year"] + 1))
        flat = pd.DataFrame(
            [
                {"flat_rate": r, "pv_at_2033": pv(sched, Curve.flat(r), 2033),
                 "pv_at_2033_real": pv(sched, Curve.flat(r), 2033) / (1 + liab["inflation_rates"][0]) ** 7}
                for r in (0.02, 0.03, 0.04, 0.05)
            ]
        )
        report.table("liability_schedule", sched)
        report.table("liability_defeasance_cost", table)
        report.table("liability_pv_flat_curves", flat)
        report.report(
            "liability_report",
            "Liability engine: annuity-due reserve and Treasury defeasance cost",
            {
                "FACT": {**facts, "schedule": sched.to_dict("records")},
                "CALCULATION": {
                    "pv_start_2033_on_config_forward_curve": pv(sched, base.forward_spot(6), 2033),
                    "defeasance_cost_by_purchase_year": table.to_dict("records"),
                    "pv_flat_curves": flat.to_dict("records"),
                },
                "ASSUMPTION": assumptions,
                "TEAM DECISION": DECISION,
            },
        )
        print(table.round(0).to_string(index=False))
    if stage in ("mc", "nested", "all"):
        hist = historical_returns(args.root, sim, args.demo)
        facts.update(history_as_of=hist.attrs["as_of"], history_source=hist.attrs["source"],
                     history_months=len(hist))
    if stage in ("mc", "all"):
        res = compare_strategies(engine, hist)
        report.table("mc_strategy_comparison", res["table"])
        report.savefig("mc_surplus_distribution", surplus_chart(res["grow"], res["lock"]))
        report.report(
            "mc_report",
            "Monte Carlo 2027-2033: lock early vs grow then buy reserve",
            {
                "FACT": facts,
                "CALCULATION": res["table"].to_dict("records"),
                "ASSUMPTION": {**assumptions, "method": "Joint circular block bootstrap of monthly returns; stochastic 2033 curve = forward curve + bootstrapped 10y yield level + random-walk slope; surplus = free assets after reserve; shortfall = negative surplus; lock strategy's reserve cost is the unlocked remainder"},
                "TEAM DECISION": DECISION,
            },
        )
        print(res["table"][["strategy", "p_all_10_funded", "expected_shortfall_unconditional", "surplus_p50"]].round(3).to_string(index=False))
    if stage in ("nested", "all"):
        nres = run_nested(engine, hist)
        report.table("nested_states_2031", nres["states"])
        report.table("nested_tradeoff", nres["tradeoff"])
        report.savefig("nested_tradeoff", tradeoff_chart(nres["tradeoff"], sim["nested"]["cushion"]))
        report.report(
            "nested_report",
            "Nested simulation from 2031: facility contribution vs flexibility buffer",
            {
                "FACT": facts,
                "CALCULATION": {"summary": nres["summary"], "tradeoff": nres["tradeoff"].to_dict("records")},
                "ASSUMPTION": {**assumptions, "rule": nres["summary"]["rule"]},
                "TEAM DECISION": DECISION,
            },
        )
        print(nres["summary"])
    if stage in ("stress", "all"):
        st = run_stress(engine)
        report.table("stress_gao", st)
        report.savefig("stress_gao", stress_chart(st))
        report.report(
            "stress_gao_report",
            "Stress tests: 2008-style crash, 2% yields, 2022-style drawdown",
            {
                "FACT": facts,
                "CALCULATION": st.to_dict("records"),
                "ASSUMPTION": {**assumptions, "warning": "Stylized shocks, not verified historical replays"},
                "TEAM DECISION": DECISION,
            },
        )
        print(st[["scenario", "strategy", "surplus_nominal"]].round(0).to_string(index=False))
    return 0


def run_note(args, report, research):
    cfg = sm.load_model(args.root)
    gcfg = gates_mod.load_gates(args.root)
    roster = _roster(research, args.root, args.tickers_file)
    if args.ticker not in set(roster.ticker):
        raise ValueError(f"{args.ticker} must be in the tickers file so it is scored in context")
    collected = collect(research, roster)
    scored = score_universe(collected, cfg, cfg["as_of"])
    kind, role, sub, row, facts = collected[args.ticker]
    frame = scored["stock" if kind == "stock" else "etf_bond" if role == "bond" else "etf_growth"]
    scores = frame[frame.ticker == args.ticker].iloc[0].to_dict()
    gate_res = (
        gates_mod.etf_gates(gate_inputs(args.ticker, role, sub, row), gcfg)
        if kind == "etf"
        else {"overall": "NOT_APPLICABLE", "reason": "ETF gates apply to ETFs only"}
    )
    counter = gates_mod.TradeCounter(args.root / "trade_log" / "trade_counter.json")
    order = {
        "ticker": args.ticker,
        "shares": args.quantity,
        "price": args.price,
        "daily_volume": args.daily_volume,
        "security_type": args.security_type or ("etf" if kind == "etf" else "common_stock"),
        "currency": facts.get("currency") or "USD",
    }
    wins = gates_mod.wins_check(order, gcfg, counter.count)
    note = build_note(
        ticker=args.ticker, side=args.side, quantity=args.quantity, price=args.price,
        sleeve=args.sleeve, rationale=args.rationale, scores=scores, gate_result=gate_res,
        wins_result=wins, root=args.root, reflection=args.reflection,
    )
    report.report(f"trading_note_{args.ticker}", f"Trading note: {args.side.upper()} {args.ticker}",
                  note_sections(note))
    if args.record_trade:
        counter.record(cfg["as_of"])
    print(f"Note hash {note['snapshot_sha256'][:16]}; gates={gate_res['overall']}; WInS={wins['overall']}")
    return 0


def run(args, report, research):
    if args.command == "gao-gates":
        return run_gates(args, report, research)
    if args.command == "gao-score":
        return run_score(args, report, research)
    if args.command == "trading-note":
        return run_note(args, report, research)
    return run_sim(args, report)
