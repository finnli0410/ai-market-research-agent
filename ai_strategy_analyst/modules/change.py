"""Kaleidoscope, change style, Kotter coverage, ambidexterity."""
from __future__ import annotations

FEATURES = (
    "time", "scope", "preservation", "diversity",
    "capability", "capacity", "readiness", "power",
)

KOTTER = (
    "establish urgency",
    "form a powerful guiding coalition",
    "create a vision",
    "communicate the vision",
    "empower others to act on the vision",
    "create short-term wins",
    "consolidate gains",
    "institutionalise the new approaches",
)


def change_style(capability: str, readiness: str) -> str:
    cap = capability.lower()
    ready = readiness.lower()
    if cap == "high" and ready == "low":
        return "Persuasion"
    if cap == "high" and ready == "high":
        return "Collaboration"
    if cap == "low" and ready == "low":
        return "Direction"
    if cap == "low" and ready == "high":
        return "Coaching"
    raise ValueError("capability and readiness must be high or low")


def transformational_risk(change_type: str, style: str, power: str) -> bool:
    return change_type == "transformational" and style == "Direction" and power.lower() == "low"


def score_change(extracted: dict, evidence: dict) -> dict:
    features = []
    for name in FEATURES:
        row = extracted["features"][name]
        ev = evidence[row["evidence_id"]]
        features.append({
            "feature": name,
            "rating": row["rating"].lower(),
            "evidence_id": ev.id,
            "quote": ev.quote,
        })
    by_name = {f["feature"]: f["rating"] for f in features}
    style = change_style(by_name["capability"], by_name["readiness"])
    change_type = extracted["change_type"]
    return {
        "features": features,
        "style": style,
        "change_type": change_type,
        "transformational_flag": transformational_risk(change_type, style, by_name["power"]),
        "blockers": extracted.get("blockers") or [],
        "facilitators": extracted.get("facilitators") or [],
        "kotter": extracted.get("kotter") or [],
        "ambidexterity": extracted.get("ambidexterity") or {},
        "quick_win": extracted.get("quick_win", ""),
    }
