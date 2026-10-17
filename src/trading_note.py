"""Trading-note snapshot: freezes scores, gate results, sleeve and rationale at trade time.

The note records ONLY what the human supplies (trade details, rationale) plus the engine's
outputs at that moment; it never invents a trade, a rationale or a recommendation. The snapshot
is hashed so later edits to scores/config cannot silently rewrite what was known at trade time.
"""

import copy
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

SLEEVES = ("core", "satellite", "bond", "stock")
SIDES = ("BUY", "SELL")
CONFIG_FILES = ("gates.yaml", "scoring_model.yaml", "liabilities.yaml", "simulation.yaml")
REFLECTION_WORD_LIMIT = 100  # competition: reflection <= 100 words per executed note


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def config_hashes(root):
    out = {}
    for name in CONFIG_FILES:
        p = Path(root) / "config" / name
        if p.exists():
            out[name] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def build_note(
    *,
    ticker,
    side,
    quantity,
    price,
    sleeve,
    rationale,
    scores,
    gate_result,
    wins_result=None,
    root=".",
    reflection=None,
    traded_at=None,
):
    side = str(side).upper()
    if side not in SIDES:
        raise ValueError(f"side must be one of {SIDES}")
    if sleeve not in SLEEVES:
        raise ValueError(f"sleeve must be one of {SLEEVES}")
    if not str(rationale).strip():
        raise ValueError("rationale is required: the toolkit never writes one for you")
    if quantity <= 0 or price <= 0:
        raise ValueError("quantity and price must be positive")
    if reflection is not None and len(reflection.split()) > REFLECTION_WORD_LIMIT:
        raise ValueError(f"reflection exceeds {REFLECTION_WORD_LIMIT} words")
    stamp = traded_at or datetime.now(UTC).isoformat()
    snapshot = copy.deepcopy(  # frozen: later mutation of the inputs cannot change the note
        {
            "trade": {
                "ticker": ticker,
                "side": side,
                "quantity": quantity,
                "price": price,
                "notional": quantity * price,
                "traded_at": stamp,
            },
            "sleeve": sleeve,
            "rationale": rationale.strip(),
            "reflection": reflection,
            "scores_at_trade_time": scores,
            "gate_results_at_trade_time": gate_result,
            "wins_check_at_trade_time": wins_result,
            "config_sha256": config_hashes(root),
        }
    )
    note = {**snapshot, "snapshot_sha256": hashlib.sha256(_canonical(snapshot).encode()).hexdigest()}
    return note


def verify_note(note):
    """True if the note's contents still match its hash."""
    body = {k: v for k, v in note.items() if k != "snapshot_sha256"}
    return hashlib.sha256(_canonical(body).encode()).hexdigest() == note.get("snapshot_sha256")


def note_sections(note):
    """FACT / CALCULATION / ASSUMPTION / TEAM DECISION layout for Reporter.report."""
    return {
        "FACT": {
            "trade": note["trade"],
            "sleeve": note["sleeve"],
            "gate_results_at_trade_time": note["gate_results_at_trade_time"],
            "wins_check_at_trade_time": note["wins_check_at_trade_time"],
            "config_sha256": note["config_sha256"],
        },
        "CALCULATION": {"scores_at_trade_time": note["scores_at_trade_time"]},
        "ASSUMPTION": {
            "scope": "Scores and gates are evidence from the toolkit at trade time, not advice.",
            "snapshot_sha256": note["snapshot_sha256"],
        },
        "TEAM DECISION": {
            "rationale": note["rationale"],
            "reflection": note["reflection"],
            "decision": "Made and recorded by the team; toolkit did not generate it",
        },
    }
