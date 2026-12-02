"""Stated versus actual CSR. The tool records the gap and does not judge motive."""
from __future__ import annotations

HUMAN_JUDGEMENT = (
    "Whether this gap is ambition-outpacing-delivery or deliberate greenwashing "
    "is a human judgement. The tool does not decide it."
)


def _csr_gap(stated, actual) -> bool:
    if actual is None:
        return True
    if stated is None or stated.value is None:
        return False
    return stated.value != actual.value


def trend(values: list[tuple[int, float]]) -> str:
    """[CONVENTION] Need at least three yearly points."""
    if len(values) < 3:
        return "insufficient evidence"
    ordered = [v for _, v in sorted(values)]
    if ordered[-1] < ordered[0]:
        return "down"
    if ordered[-1] > ordered[0]:
        return "up"
    return "flat"


def score_csr(extracted: dict, evidence: dict) -> dict:
    claims = []
    for raw in extracted.get("claims", []):
        stated = evidence.get(raw.get("stated_evidence_id")) if raw.get("stated_evidence_id") else None
        actual = evidence.get(raw.get("actual_evidence_id")) if raw.get("actual_evidence_id") else None
        series = []
        for point in raw.get("series") or []:
            ev = evidence.get(point.get("evidence_id"))
            if ev is None or not isinstance(ev.value, (int, float)):
                continue
            series.append((int(point["year"]), float(ev.value), ev.id))
        claims.append({
            "claim": raw["claim"],
            "stated": None if stated is None else stated.value,
            "stated_evidence_id": stated.id if stated else "",
            "actual": None if actual is None else actual.value,
            "actual_evidence_id": actual.id if actual else "",
            "status": "stated and actual" if actual is not None else "stated only",
            "trend": trend([(y, v) for y, v, _ in series]),
            "series": [{"year": y, "value": v, "evidence_id": i} for y, v, i in series],
            "judgement": HUMAN_JUDGEMENT if _csr_gap(stated, actual) else "",
        })
    return {
        "claims": claims,
        "materiality": extracted.get("materiality") or [],
        "channels": extracted.get("channels") or [],
        "csr_capability": extracted.get("csr_capability") or {},
        "embedded": extracted.get("embedded", "needs human judgement"),
        "human_judgement": HUMAN_JUDGEMENT,
    }
