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
    supplied = extracted.get("features") or {}
    for name in FEATURES:
        row = supplied.get(name) or {}
        ev = evidence.get(row.get("evidence_id"))
        rating = (row.get("rating") or "").lower()
        if ev is None or rating not in {"high", "low"}:
            features.append({
                "feature": name, "rating": "insufficient evidence", "evidence_id": "", "quote": "",
            })
            continue
        features.append({
            "feature": name, "rating": rating, "evidence_id": ev.id, "quote": ev.quote,
        })
    by_name = {f["feature"]: f["rating"] for f in features}
    if by_name.get("capability") in {"high", "low"} and by_name.get("readiness") in {"high", "low"}:
        style = change_style(by_name["capability"], by_name["readiness"])
    else:
        style = "insufficient evidence"
    change_type = extracted.get("change_type") or "insufficient evidence"
    power = by_name.get("power") or "low"
    return {
        "features": features,
        "style": style,
        "change_type": change_type,
        "transformational_flag": (
            transformational_risk(change_type, style, power)
            if style in {"Persuasion", "Collaboration", "Direction", "Coaching"} and power in {"high", "low"}
            else False
        ),
        "status": "scored" if style != "insufficient evidence" else "insufficient evidence",
        "blockers": extracted.get("blockers") or [],
        "facilitators": extracted.get("facilitators") or [],
        "kotter": extracted.get("kotter") or [],
        "ambidexterity": extracted.get("ambidexterity") or {},
        "quick_win": extracted.get("quick_win", ""),
    }
