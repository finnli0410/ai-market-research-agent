"""R5. Insights must beat a baseline summary on sign, ranking, beneficiary, or timing."""
from __future__ import annotations

DIFFERENCE = {"sign", "ranking", "beneficiary", "timing"}


def insight_problems(card: dict) -> list[str]:
    problems = []
    for key in ("finding", "mechanism", "so_what", "why_now", "change_my_mind"):
        if not card.get(key):
            problems.append(f"missing {key}")
    if not any(ch.isdigit() for ch in card.get("finding", "")):
        problems.append("finding has no number")
    if not card.get("comparator"):
        problems.append("finding has no named comparator")
    if card.get("difference") not in DIFFERENCE:
        problems.append("does not differ from the baseline")
    if not card.get("evidence_ids"):
        problems.append("no evidence ids")
    if card.get("confidence") not in {"High", "Medium", "Low"}:
        problems.append("confidence must be High, Medium, or Low")
    return problems


def keep_insights(candidates: list[dict], baseline: str) -> tuple[list[dict], list[dict]]:
    kept, discarded = [], []
    for card in candidates:
        problems = insight_problems(card)
        same = card.get("finding", "").strip() == baseline.strip()
        if same or "does not differ from the baseline" in problems or problems:
            discarded.append({**card, "problems": problems or ["matches the baseline"]})
        else:
            kept.append(card)
    return kept[:5], discarded
