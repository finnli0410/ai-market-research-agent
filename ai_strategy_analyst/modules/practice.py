"""Who decides, and the implementation block on each recommendation."""
from __future__ import annotations

ACTORS = (
    "leaders",
    "strategy department",
    "middle managers",
    "external strategists",
)


def score_practice(extracted: dict, evidence: dict) -> dict:
    actors = []
    for raw in extracted.get("actors", []):
        ev = evidence.get(raw.get("evidence_id"))
        if ev is None:
            continue
        actors.append({
            "actor": raw["actor"],
            "role": raw["role"],
            "evidence_id": ev.id,
        })
    return {
        "actors": actors,
        "methods": extracted.get("methods") or [],
        "bias_risks": extracted.get("bias_risks") or [],
        "issue_selling": extracted.get("issue_selling") or "",
        "implementation": extracted.get("implementation") or [],
        "tool_role": (
            "This tool is a strategic method: analysis plus hypothesis testing. "
            "It is not the decision-maker."
        ),
    }
