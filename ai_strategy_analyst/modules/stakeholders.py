"""Power × attention map and CSR stance ladder."""
from __future__ import annotations

QUADRANTS = {
    ("high", "high"): ("key players", "actively cultivate"),
    ("high", "low"): ("sleeping giants", "keep satisfied"),
    ("low", "high"): ("gadflies", "keep informed"),
    ("low", "low"): ("irrelevants", "require least effort"),
}

STANCES = (
    "laissez-faire",
    "enlightened self-interest",
    "forum for stakeholder interaction",
    "shaper of society",
)
STANCE_ROWS = ("rationale", "leadership", "management", "mode", "relationships")


def quadrant(power: str, attention: str) -> tuple[str, str]:
    return QUADRANTS[(power.lower(), attention.lower())]


def classify_stance(row_stances: dict[str, str]) -> dict:
    """Need the same stance on at least 3 of the 5 rows. Otherwise insufficient evidence."""
    counts: dict[str, int] = {}
    for row in STANCE_ROWS:
        label = (row_stances.get(row) or "").lower()
        if label:
            counts[label] = counts.get(label, 0) + 1
    if not counts:
        return {"stance": "insufficient evidence", "matched_rows": 0}
    best = max(counts, key=counts.get)
    if counts[best] >= 3:
        return {"stance": best, "matched_rows": counts[best]}
    return {"stance": "insufficient evidence", "matched_rows": counts[best]}


def score_stakeholders(extracted: dict, evidence: dict) -> dict:
    people = []
    for row in extracted.get("stakeholders", []):
        try:
            label, action = quadrant(row["power"], row["attention"])
        except (KeyError, TypeError, ValueError):
            continue
        people.append({
            "name": row["name"],
            "power": row["power"].lower(),
            "attention": row["attention"].lower(),
            "quadrant": label,
            "action": action,
            "evidence_ids": list(row.get("evidence_ids") or []),
            "interest": row.get("interest", ""),
        })
    stance_rows = {}
    for row_name, block in (extracted.get("stance_rows") or {}).items():
        if not isinstance(block, dict) or not block.get("stance"):
            continue
        stance_rows[row_name] = {
            "stance": block["stance"],
            "evidence_id": block.get("evidence_id", ""),
        }
    classified = classify_stance({k: v["stance"] for k, v in stance_rows.items()})
    ranked = sorted(people, key=lambda p: (p["power"] != "high", p["attention"] != "high", p["name"]))
    return {
        "stakeholders": people,
        "top3": [p["name"] for p in ranked[:3]],
        "stance_rows": stance_rows,
        "stance": classified["stance"],
        "stance_matched_rows": classified["matched_rows"],
        "governance": extracted.get("governance") or {},
    }
