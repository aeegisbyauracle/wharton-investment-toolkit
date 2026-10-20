import json
from pathlib import Path

from src.cli import main

ROOT = Path(__file__).resolve().parents[1]


def run(tmp_path, *argv):
    return main([*argv, "--root", str(ROOT), "--demo", "--output", str(tmp_path)])


def test_gao_sim_all_stages_write_reports_with_as_of(tmp_path):
    assert run(tmp_path, "gao-sim", "--stage", "all", "--simulations", "500") == 0
    for name in (
        "liability_defeasance_cost.csv",
        "mc_strategy_comparison.csv",
        "nested_tradeoff.png",
        "stress_gao.csv",
        "mc_report.json",
    ):
        assert (tmp_path / name).exists(), name
    report = json.loads((tmp_path / "mc_report.json").read_text())
    assert list(report) == ["FACT", "CALCULATION", "ASSUMPTION", "TEAM DECISION"]
    assert report["FACT"]["history_as_of"] and report["FACT"]["curve_as_of"]
    assert list(tmp_path.glob("manifest_*.json"))


def test_gates_and_trading_note_in_demo(tmp_path):
    assert run(tmp_path, "gao-gates") == 0
    assert (tmp_path / "etf_gate_results.csv").exists()
    code = run(
        tmp_path, "trading-note", "VT", "--side", "buy", "--quantity", "10", "--price", "100",
        "--sleeve", "core", "--rationale", "Human-written rationale", "--daily-volume", "1000000",
    )
    assert code == 0
    note = json.loads((tmp_path / "trading_note_VT.json").read_text())
    assert note["TEAM DECISION"]["rationale"] == "Human-written rationale"
    assert note["FACT"]["gate_results_at_trade_time"]["overall"] == "PASS"
    assert not (ROOT / "trade_log").exists()  # counter only written with --record-trade
