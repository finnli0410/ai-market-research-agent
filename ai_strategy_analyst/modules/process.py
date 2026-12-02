"""Deliberate versus emergent moves, and the planning style."""
from __future__ import annotations

STYLES = (
    "strategic planning",
    "strategic control",
    "financial control",
    "logical incrementalism",
    "political processes",
)


def score_process(extracted: dict, evidence: dict) -> dict:
    moves = []
    for raw in extracted.get("moves", []):
        ev = evidence[raw["evidence_id"]]
        kind = raw["kind"]
        if kind not in {"deliberate", "emergent", "unrealized"}:
            raise ValueError("a move is deliberate, emergent, or unrealized")
        moves.append({
            "name": raw["name"],
            "kind": kind,
            "year": raw.get("year"),
            "evidence_id": ev.id,
            "quote": ev.quote,
        })
    style = extracted.get("style", "")
    return {
        "moves": moves,
        "style": style,
        "style_known": style in STYLES,
        "environment_fit": extracted.get("environment_fit", ""),
        "evidence_ids": [m["evidence_id"] for m in moves],
    }
