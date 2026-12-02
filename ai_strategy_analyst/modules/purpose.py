"""Purpose ladder, strategy levels, and Fréry's three dimensions."""
from __future__ import annotations

LADDER = (
    ("why", "raison d'être"),
    ("what", "vision"),
    ("how", "mission"),
    ("what to expect", "objectives"),
)
LEVELS = ("corporate", "business", "functional", "network")


def score_purpose(extracted: dict, evidence: dict) -> dict:
    statements = []
    supplied = extracted.get("statements") or {}
    for key, label in LADDER:
        row = supplied.get(key) or {}
        ev = evidence.get(row.get("evidence_id"))
        if ev is None:
            statements.append({
                "rung": key, "label": label, "text": "insufficient evidence", "evidence_id": "",
                "quote": "", "level": row.get("level", "corporate"),
                "stated_vs_evidenced": "insufficient evidence", "support_evidence_id": "",
            })
            continue
        support = row.get("support_evidence_id")
        statements.append({
            "rung": key,
            "label": label,
            "text": row.get("text") or "insufficient evidence",
            "evidence_id": ev.id,
            "quote": ev.quote,
            "level": row.get("level", "corporate"),
            "stated_vs_evidenced": "evidenced" if support else "stated only",
            "support_evidence_id": support or "",
        })
    return {
        "statements": statements,
        "levels_present": sorted({s["level"] for s in statements}),
        "frery": extracted.get("frery") or {},
        "strategy_line": extracted.get("strategy_line") or (
            "insufficient evidence" if not any(s.get("evidence_id") for s in statements) else ""
        ),
        "status": "insufficient evidence" if not any(s.get("evidence_id") for s in statements) else "scored",
    }
