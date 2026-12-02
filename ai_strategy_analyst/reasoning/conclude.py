"""R7. Every section ends in a five-part conclusion. Recommendations stay few."""
from __future__ import annotations

from ..context import Conclusion
from ..textutil import has_decision_verb


def validate_conclusion(c: Conclusion) -> list[str]:
    problems = []
    if not any(ch.isdigit() for ch in c.evidence):
        problems.append("no number")
    if not has_decision_verb(c.answer + " " + c.action):
        problems.append("no decision verb")
    if not c.what_would_change.strip():
        problems.append("no what-would-change-it")
    if not c.evidence_ids and "insufficient evidence" not in (c.evidence or "").lower():
        problems.append("no cited evidence")
    if not c.mechanism.strip():
        problems.append("no mechanism")
    return problems


def make_conclusion(**kwargs) -> tuple[Conclusion, list[str]]:
    c = Conclusion(**kwargs)
    return c, validate_conclusion(c)


def recommendation_problems(rec: dict) -> list[str]:
    missing = [k for k in ("action", "owner", "kpi", "kpi_target", "kpi_date", "impact", "prerequisite", "risk", "trigger")
               if not rec.get(k)]
    return [f"missing {k}" for k in missing]


def cap_recommendations(recs: list[dict], limit: int = 4) -> tuple[list[dict], list[dict]]:
    return recs[:limit], recs[limit:]
