"""Integration coverage for missing/omitted results, not merely table styling."""
import json
from argparse import Namespace
from pathlib import Path

import pandas as pd

from src import cli, unified
from src.cli import main
from src.reporting import Reporter

ROOT = Path(__file__).resolve().parents[1]


def test_all_calculations_keep_missing_zero_false_and_nested_checks():
    sections = {
        "FACT": {"ticker": "VT"},
        "CALCULATION": {
            "sortino": 1.2, "var": 0, "total_score": None, "funded": False,
            "gates": [{"value": None, "status": "UNKNOWN", "reason": "Fee unverified"}],
        },
        "DATA QUALITY": {"warnings": ["No verified fee"]},
    }
    frame = unified.results_frame([("original", sections, "VT_report.json", None)])
    by_metric = frame.set_index("metric")
    assert by_metric.loc["sortino", "value"] == 1.2
    assert by_metric.loc["var", "value"] == 0
    assert by_metric.loc["funded", "value"] is False
    assert by_metric.loc["total_score", "status"] == "UNAVAILABLE"
    assert by_metric.loc["gates[0].value", "status"] == "UNKNOWN"
    assert by_metric.loc["gates[0].value", "detail"] == "Fee unverified"
    assert (frame.scope == "VT").all()


def test_different_engines_and_scopes_do_not_overwrite_each_other():
    frame = unified.results_frame([
        ("original", {"CALCULATION": {"total_score": .7}}, "one.json", "VT"),
        ("gao", {"CALCULATION": {"total_score": .4}}, "two.json", "VT"),
        ("funding", {"CALCULATION": [{"strategy": "grow", "success": .9}]}, "three.json", "funding"),
    ])
    assert list(frame[frame.metric == "total_score"].value) == [.7, .4]
    assert frame.loc[frame.metric == "[0].success", "scope"].iloc[0] == "grow"


def test_report_exposes_omitted_metrics_and_explicit_skips(tmp_path):
    assert main(["report", "AAPL", "VT", "--demo", "--root", str(ROOT), "--output", str(tmp_path)]) == 0
    frame = pd.read_csv(tmp_path / "unified_results.csv", keep_default_na=False)
    for metric in ("metrics.sortino", "metrics.var", "metrics.cvar", "metrics.rsi14", "metrics.volatility_change"):
        assert metric in frame.metric.values
    assert ((frame.metric == "metrics.expense_ratio") & (frame.value != "")).any()
    unavailable = frame[(frame.scope == "VT") & (frame.metric == "metrics.client_alignment")]
    assert unavailable.status.tolist() == ["UNAVAILABLE"]
    assert frame[frame.analysis == "Fama-French regression"].status.tolist() == ["SKIPPED"]
    assert frame[frame.analysis == "Trading note"].status.tolist() == ["SKIPPED"]
    text = (tmp_path / "unified_report.md").read_text()
    assert "## All tests and results" in text and "metrics.sortino" in text
    page = (tmp_path / "unified_report.html").read_text()
    assert "id=table-filter" in page and "UNAVAILABLE" in page
    manifest = json.loads(next(tmp_path.glob("manifest_*.json")).read_text())
    assert "unified_results.csv" in manifest["outputs"]
    assert "VT_report.json" in manifest["settings"]["unified_source_reports"]


def test_invalid_only_run_still_has_a_results_table(tmp_path):
    assert main(["report", "BAD!!", "--demo", "--root", str(ROOT), "--output", str(tmp_path)]) == 1
    frame = pd.read_csv(tmp_path / "unified_results.csv")
    error = frame[frame.status == "ERROR"]
    assert error.scope.tolist() == ["BAD!!"]
    assert "Invalid ticker" in error.detail.iloc[0]


def test_components_read_only_new_manifest_outputs(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "FULL_COMPONENTS", [("Test model", "model", ["model"])])
    stale = tmp_path / "components" / "model"
    stale.mkdir(parents=True)
    (stale / "stale.md").write_text("STALE DATA MUST NOT APPEAR")

    def fake_main(argv):
        out = Path(argv[argv.index("--output") + 1])
        r = Reporter(out, ROOT, "test", {})
        r.report("fresh", "Fresh", {"CALCULATION": {"funded": .95}})
        # A file NOT listed in the new manifest must be excluded too.
        (out / "unlisted.md").write_text("UNLISTED")
        r.finish()
        return 0

    monkeypatch.setattr(cli, "main", fake_main)
    args = Namespace(root=ROOT, demo=True, refresh=False, overrides=None)
    docs, evidence, status = cli.run_components(args, tmp_path, [])
    assert len(docs) == len(evidence) == len(status) == 1
    assert "STALE" not in docs[0][1] and "UNLISTED" not in docs[0][1]
    assert status[0]["status"] == "COMPLETE"
    assert evidence[0][1]["CALCULATION"]["funded"] == .95


def test_failed_component_is_visible_and_does_not_import_old_results(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "FULL_COMPONENTS", [("Broken", "model", ["model"])])
    monkeypatch.setattr(cli, "main", lambda argv: 2)
    args = Namespace(root=ROOT, demo=True, refresh=False, overrides=None)
    notes = []
    docs, evidence, status = cli.run_components(args, tmp_path, notes)
    assert not docs and not evidence
    assert status[0]["status"] == "ERROR" and notes


def test_full_report_contains_gao_and_advanced_results_for_selected_universe(tmp_path):
    assert main(["report", "AAPL", "VT", "--full", "--demo", "--root", str(ROOT), "--output", str(tmp_path)]) == 0
    frame = pd.read_csv(tmp_path / "unified_results.csv")
    for prefix in ("gao_gates/", "gao_score/", "gao_sim/", "advanced_risk/"):
        assert frame.analysis.str.startswith(prefix).any(), prefix
    manifest = json.loads(next(tmp_path.glob("manifest_*.json")).read_text())
    reports = manifest["settings"]["unified_source_reports"]
    scoring = next(v for k, v in reports.items() if k.endswith("gao_scoring_report.json"))
    scores = scoring["CALCULATION"]["scores"]
    assert {row["ticker"] for rows in scores.values() for row in rows} == {"AAPL", "VT"}
    assert not (ROOT / "trade_log").exists()


def test_html_table_escapes_text_without_loading_outside_images(tmp_path):
    frame = pd.DataFrame([unified.status_row("<script>alert(1)</script>", "ERROR", "line1\n| bad")])
    text = "# Report\n\n" + unified.md_table(frame)
    page = unified.to_html(text, tmp_path)
    assert "<script>alert(1)</script>" not in page
    assert "&lt;script&gt;" in page
    assert "<td class=fail>ERROR</td>" in page
