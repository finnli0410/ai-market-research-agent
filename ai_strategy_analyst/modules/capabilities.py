"""Resources and capabilities: threshold versus distinctive, VRIO, value chain, drift."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class VrioTest:
    passed: bool
    evidence: str
    sources: tuple[str, ...]


# Old name kept on the compatibility shim.
Evidence = VrioTest


def vrio(valuable: VrioTest, rare: VrioTest, inimitable: VrioTest, organized: VrioTest) -> str:
    """Barney VRIO implication, evaluated in order. Each test needs a cited source."""
    for test in (valuable, rare, inimitable, organized):
        if not test.sources:
            raise ValueError("every VRIO test needs at least one source")
    if not valuable.passed:
        return "competitive disadvantage"
    if not rare.passed:
        return "competitive parity"
    if not inimitable.passed:
        return "temporary competitive advantage"
    if not organized.passed:
        return "unexploited competitive advantage"
    return "sustained competitive advantage"


ECONOMIC = {
    "competitive disadvantage": "below normal",
    "competitive parity": "normal",
    "temporary competitive advantage": "above normal",
    "unexploited competitive advantage": "above normal if organised; currently unrealised",
    "sustained competitive advantage": "above normal",
}


def implication_label(raw: str) -> str:
    if raw == "unexploited competitive advantage":
        return raw + " (Barney; not on the slide)"
    return raw


def capability_tag(implication: str) -> str:
    if implication in {
        "temporary competitive advantage",
        "unexploited competitive advantage",
        "sustained competitive advantage",
    }:
        return "distinctive"
    if implication == "competitive disadvantage":
        return "gap"
    return "threshold"


def vrio_record(name: str, valuable: VrioTest, rare: VrioTest, inimitable: VrioTest,
                organized: VrioTest, level: str, as_of: str, vs: list[str]) -> dict:
    raw = vrio(valuable, rare, inimitable, organized)
    return {
        "name": name,
        "level": level,
        "as_of": as_of,
        "vs": list(vs),
        "valuable": valuable.passed,
        "rare": rare.passed,
        "inimitable": inimitable.passed,
        "organized": organized.passed,
        "implication": implication_label(raw),
        "implication_raw": raw,
        "economic_performance": ECONOMIC[raw],
        "tag": capability_tag(raw),
        "evidence_ids": sorted({s for t in (valuable, rare, inimitable, organized) for s in t.sources}),
        "valid_level": level == "capability" and bool(as_of) and bool(vs),
    }


def score_capabilities(extracted: dict, evidence: dict) -> dict:
    records = []
    for cap in extracted.get("capabilities", []):
        def test(key: str) -> VrioTest:
            block = cap.get(key) or {}
            ev = evidence.get(block.get("evidence_id"))
            if ev is None:
                raise KeyError(key)
            return VrioTest(bool(block.get("passed")), ev.quote, (ev.id,))

        try:
            rec = vrio_record(
                cap["name"], test("valuable"), test("rare"), test("inimitable"), test("organized"),
                cap.get("level", ""), cap.get("as_of", ""), list(cap.get("vs") or []),
            )
            rec["can_rebuild"] = cap.get("can_rebuild")
            rec["rebuild_evidence_id"] = cap.get("rebuild_evidence_id", "")
            rec["activity"] = cap.get("activity", "")
        except (KeyError, TypeError, ValueError):
            rec = {
                "name": cap.get("name") or "unnamed capability",
                "status": "insufficient evidence",
                "tag": "insufficient evidence",
                "implication": "insufficient evidence",
                "economic_performance": "insufficient evidence",
                "level": cap.get("level") or "",
                "as_of": cap.get("as_of") or "",
                "vs": list(cap.get("vs") or []),
                "evidence_ids": [],
                "valid_level": True,
            }
        records.append(rec)
    drift = extracted.get("drift") or {}
    return {
        "capabilities": records,
        "value_chain": extracted.get("value_chain") or [],
        "drift": {
            "flag": drift.get("flag", "insufficient evidence"),
            "evidence_ids": list(drift.get("evidence_ids") or []),
        },
        "as_of": extracted.get("as_of", ""),
    }
