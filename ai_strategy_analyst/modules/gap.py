"""Gap versus objectives, versus the company's own past, and versus comparables."""
from __future__ import annotations


def gap_row(actual: float, reference: float) -> dict:
    return {"actual": actual, "reference": reference, "gap": actual - reference}


def score_gap(extracted: dict, evidence: dict) -> dict:
    rows = []
    for raw in extracted.get("metrics", []):
      try:
        series = []
        for point in raw.get("series", []):
            ev = evidence[point["evidence_id"]]
            series.append({"year": point["year"], "value": float(ev.value), "evidence_id": ev.id, "entity": point.get("entity", "")})
        actual_ev = evidence[raw["actual_evidence_id"]]
        objective = evidence[raw["objective_evidence_id"]] if raw.get("objective_evidence_id") else None
        past = evidence[raw["past_evidence_id"]] if raw.get("past_evidence_id") else None
        peer = evidence[raw["peer_evidence_id"]] if raw.get("peer_evidence_id") else None
        actual = float(actual_ev.value)
        rows.append({
            "metric": raw["metric"],
            "unit": raw.get("unit", actual_ev.unit),
            "actual": actual,
            "actual_evidence_id": actual_ev.id,
            "vs_objective": gap_row(actual, float(objective.value)) if objective else None,
            "vs_past": gap_row(actual, float(past.value)) if past else None,
            "vs_peer": gap_row(actual, float(peer.value)) if peer else None,
            "objective_evidence_id": objective.id if objective else "",
            "past_evidence_id": past.id if past else "",
            "peer_evidence_id": peer.id if peer else "",
            "series": series,
            "years": sorted({p["year"] for p in series}),
        })
      except (KeyError, TypeError, ValueError):
        continue
    return {"metrics": rows, "window_years": extracted.get("window_years", 5)}
