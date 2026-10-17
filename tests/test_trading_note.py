from pathlib import Path

import pytest

from src.trading_note import build_note, config_hashes, note_sections, verify_note

ROOT = Path(__file__).resolve().parents[1]


def make(**over):
    args = dict(
        ticker="VT", side="buy", quantity=100, price=120.5, sleeve="core",
        rationale="Broad global equity core; passes all gates.",
        scores={"total_score": 71.2, "categories": {"cost": 80.0}},
        gate_result={"overall": "PASS", "gates": [{"gate": "aum", "status": "PASS"}]},
        root=ROOT, traded_at="2026-10-20T14:00:00+00:00",
    )
    args.update(over)
    return build_note(**args)


def test_note_snapshots_all_required_fields():
    n = make()
    assert n["trade"]["side"] == "BUY" and n["trade"]["notional"] == pytest.approx(12050)
    assert n["sleeve"] == "core" and n["rationale"]
    assert n["scores_at_trade_time"]["total_score"] == 71.2
    assert n["gate_results_at_trade_time"]["overall"] == "PASS"
    assert set(n["config_sha256"]) >= {"gates.yaml", "scoring_model.yaml"}
    assert verify_note(n)


def test_snapshot_is_isolated_from_later_mutation():
    scores = {"total_score": 71.2}
    n = make(scores=scores)
    scores["total_score"] = 5.0
    assert n["scores_at_trade_time"]["total_score"] == 71.2
    assert verify_note(n)


def test_tampering_is_detected():
    n = make()
    n["scores_at_trade_time"]["total_score"] = 99.0
    assert not verify_note(n)


def test_deterministic_hash_for_same_inputs():
    assert make()["snapshot_sha256"] == make()["snapshot_sha256"]
    assert make()["snapshot_sha256"] != make(quantity=101)["snapshot_sha256"]


@pytest.mark.parametrize(
    "bad,match",
    [
        ({"rationale": "  "}, "rationale"),
        ({"side": "hold"}, "side"),
        ({"sleeve": "yolo"}, "sleeve"),
        ({"quantity": 0}, "positive"),
        ({"reflection": "word " * 101}, "100 words"),
    ],
)
def test_validation(bad, match):
    with pytest.raises(ValueError, match=match):
        make(**bad)


def test_sections_follow_house_structure():
    s = note_sections(make())
    assert list(s) == ["FACT", "CALCULATION", "ASSUMPTION", "TEAM DECISION"]
    assert s["TEAM DECISION"]["rationale"] == "Broad global equity core; passes all gates."
    assert config_hashes(ROOT)
