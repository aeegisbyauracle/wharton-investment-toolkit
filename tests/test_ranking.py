from pathlib import Path

import pandas as pd
import pytest

from src import ranking, scoring_model
from src.cli import main

ROOT = Path(__file__).resolve().parents[1]


def stock_row(ticker, vol, roe, margin=0.1, de=0.5, fcf=0.05, fpe=15.0, dd=-0.2):
    return {
        "ticker": ticker,
        "kind": "stock",
        "status": "OK",
        "result": "PASS",
        "volatility": vol,
        "return_on_equity": roe,
        "profit_margin": margin,
        "debt_equity": de,
        "fcf_yield": fcf,
        "forward_pe": fpe,
        "volatility_change": 0.0,
        "price_to_sma200": 0.0,
        "max_drawdown": dd,
    }


def test_capped_weights_sum_to_one_and_respect_cap():
    w = ranking.capped_weights(pd.Series([10.0, 1.0, 1.0, 1.0, 1.0, 1.0]), 0.3)
    assert w.sum() == pytest.approx(1.0)
    assert w.max() <= 0.3 + 1e-9
    assert w.iloc[0] == pytest.approx(0.3)


def test_capped_weights_relaxes_infeasible_cap():
    w = ranking.capped_weights(pd.Series([3.0, 1.0]), 0.1)
    assert list(w.round(6)) == [0.5, 0.5]


def test_ranking_orders_by_score_and_weights_sum_to_100():
    rows = [stock_row(f"S{i}", 0.2 + 0.05 * i, 0.30 - 0.04 * i) for i in range(6)]
    rows.append({"ticker": "BAD", "kind": "stock", "status": "ERROR", "error": "x"})
    rows.append({"ticker": "VT", "kind": "etf", "status": "OK"})
    cfg = {
        "eligibility": {"min_total_score": 0, "max_names": 20},
        "weights": {"max_position": 0.5},
    }
    table = ranking.rank_stocks(rows, {}, scoring_model.load_model(ROOT), cfg)
    assert list(table["rank"]) == list(range(1, 7))
    assert "BAD" not in set(table.ticker) and "VT" not in set(table.ticker)
    assert table.gao_total_score.is_monotonic_decreasing
    assert table.ticker.iloc[0] == "S0"
    assert table.target_weight_pct.sum() == pytest.approx(100.0)


def test_below_minimum_score_gets_zero_weight():
    rows = [stock_row(f"S{i}", 0.2 + 0.05 * i, 0.30 - 0.04 * i) for i in range(6)]
    cfg = {
        "eligibility": {"min_total_score": 60, "max_names": 3},
        "weights": {"max_position": 1.0},
    }
    table = ranking.rank_stocks(rows, {}, scoring_model.load_model(ROOT), cfg)
    weighted = table[table.target_weight_pct > 0]
    assert len(weighted) <= 3
    assert (table[table.target_weight_pct == 0].weight_note.str.startswith("no weight")).all()


def test_report_writes_ranking_document_with_all_stock_data(tmp_path):
    args = ["report", "AAPL", "MSFT", "VT", "--demo", "--root", str(ROOT), "--output", str(tmp_path)]
    assert main(args) == 0
    csv = pd.read_csv(tmp_path / "investment_ranking.csv")
    stocks = csv[csv.group == "stock"]
    assert set(stocks.ticker) == {"AAPL", "MSFT"} and list(stocks["rank"]) == [1, 2]
    assert set(csv[csv.group.str.startswith("etf")].ticker) == {"VT"}
    assert {"target_weight_pct", "sma200", "sma50", "gao_total_score"} <= set(csv.columns)
    text = (tmp_path / "investment_ranking.md").read_text()
    assert "Rankings (strongest to weakest within each group)" in text and "sma200" in text
    assert "Not run. Add `--full`" in text
    assert (tmp_path / "investment_ranking.html").exists()


def test_full_report_includes_portfolio_wide_sections_in_ranking(tmp_path):
    args = ["report", "AAPL", "MSFT", "--full", "--demo", "--root", str(ROOT), "--output", str(tmp_path)]
    assert main(args) == 0
    text = (tmp_path / "investment_ranking.md").read_text()
    assert "Portfolio-wide analyses (not per security)" in text
    assert "Not run. Add `--full`" not in text


def etf_row(ticker, role, vol, aum=1e10, top10=0.3, fit=0.0, align=3.0):
    return {
        "ticker": ticker,
        "kind": "etf",
        "role": role,
        "status": "OK",
        "result": "INCOMPLETE",
        "volatility": vol,
        "aum": aum,
        "top10_concentration": top10,
        "volatility_change": fit,
        "client_alignment": align,
        "expense_ratio": None,
    }


ETF_CFG = {
    "etf": {
        "min_observed_score": 0,
        "min_coverage_for_weight": 0.5,
        "max_names": 10,
        "max_position": 0.6,
        "bond_name_pattern": "bond|treasur",
    }
}


def test_etfs_split_into_sleeves_and_rank_within_each():
    rows = [etf_row(f"G{i}", "core", 0.15 + 0.02 * i, aum=1e10 / (i + 1)) for i in range(4)]
    rows += [etf_row("NAMED", "core", 0.05), etf_row("TAGGED", "bond", 0.04)]
    facts = {"NAMED": {"name": "Acme Treasury Bond ETF"}}
    out = ranking.rank_etfs(rows, facts, scoring_model.load_model(ROOT), ETF_CFG)
    assert set(out) == {"etf_growth", "etf_bond"}
    assert set(out["etf_bond"].ticker) == {"NAMED", "TAGGED"}
    assert set(out["etf_growth"].ticker) == {f"G{i}" for i in range(4)}
    assert dict(zip(out["etf_bond"].ticker, out["etf_bond"].sleeve_basis, strict=True))[
        "NAMED"
    ].startswith("fund name")
    for table in out.values():
        assert list(table["rank"]) == list(range(1, len(table) + 1))
    assert out["etf_growth"].target_weight_pct.sum() == pytest.approx(100.0)
    # No maturity data: bonds are ranked but not weighted.
    assert out["etf_bond"].target_weight_pct.sum() == 0.0
    assert out["etf_bond"].weight_note.str.contains("maturity match unavailable").all()


def test_bond_etfs_are_weighted_once_maturity_is_supplied():
    rows = [etf_row("B1", "bond", 0.04), etf_row("B2", "bond", 0.06)]
    facts = {"B1": {"weighted_avg_maturity": 10.0}, "B2": {"weighted_avg_maturity": 8.0}}
    out = ranking.rank_etfs(rows, facts, scoring_model.load_model(ROOT), ETF_CFG)
    assert out["etf_bond"].target_weight_pct.sum() == pytest.approx(100.0)


def test_etf_with_too_little_coverage_is_ranked_but_not_weighted():
    rows = [etf_row("A", "core", 0.15), etf_row("B", "core", 0.2)]
    rows.append({**etf_row("C", "core", 0.25), "aum": None, "top10_concentration": None,
                 "volatility_change": None, "client_alignment": None})
    out = ranking.rank_etfs(rows, {}, scoring_model.load_model(ROOT), ETF_CFG)
    table = out["etf_growth"]
    assert table.ticker.iloc[-1] == "C"
    assert table.set_index("ticker").target_weight_pct["C"] == 0.0
    assert "withheld" in table.set_index("ticker").weight_note["C"]


def test_ranking_document_has_stock_and_etf_sections(tmp_path):
    args = ["report", "AAPL", "MSFT", "VT", "GOVT", "--demo", "--root", str(ROOT), "--output", str(tmp_path)]
    assert main(args) == 0
    text = (tmp_path / "investment_ranking.md").read_text()
    assert "Stocks (2)" in text and "Growth ETFs" in text and "Bond ETFs" in text
