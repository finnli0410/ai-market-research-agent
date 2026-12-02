"""PESTEL factors and pivotal variables, ranked by impact × uncertainty."""
from __future__ import annotations

FACTORS = ("political", "economic", "sociocultural", "technological", "environmental", "legal")
SIGNAL_TYPES = ("megatrend", "inflection point", "weak signal")


def select_pivotal(candidates: list[dict], limit: int = 6) -> tuple[list[dict], list[dict]]:
    """[CONVENTION] Keep at most 6, ranked by impact × uncertainty. Each needs a direction."""
    ranked = sorted(candidates, key=lambda c: c["impact"] * c["uncertainty"], reverse=True)
    kept = [c for c in ranked if c.get("direction")][:limit]
    kept_ids = {c["name"] for c in kept}
    dropped = [c for c in ranked if c["name"] not in kept_ids]
    return kept, dropped


def score_pestel(extracted: dict, evidence: dict) -> dict:
    factors = []
    supplied = extracted.get("factors") or {}
    for name in FACTORS:
        row = supplied.get(name) or {}
        factors.append({
            "factor": name,
            "claim": row.get("claim") or "insufficient evidence",
            "evidence_ids": [i for i in (row.get("evidence_ids") or []) if i in evidence],
            "signal": row.get("signal", ""),
        })
    candidates = []
    for row in extracted.get("candidates") or []:
        impact = evidence.get(row.get("impact_evidence_id"))
        uncertainty = evidence.get(row.get("uncertainty_evidence_id"))
        if impact is None or uncertainty is None:
            continue
        if not isinstance(impact.value, (int, float)) or not isinstance(uncertainty.value, (int, float)):
            continue
        candidates.append({
            "name": row["name"],
            "factor": row["factor"],
            "impact": int(impact.value),
            "uncertainty": int(uncertainty.value),
            "time_to_effect": (
                int(evidence[row["time_evidence_id"]].value)
                if row.get("time_evidence_id") in evidence and isinstance(evidence[row["time_evidence_id"]].value, (int, float))
                else None
            ),
            "direction": row.get("direction", ""),
            "effect_on_structure": row.get("effect_on_structure", ""),
            "effect_on_company": row.get("effect_on_company", ""),
            "evidence_ids": [impact.id, uncertainty.id] + list(row.get("evidence_ids") or []),
            "score": int(impact.value) * int(uncertainty.value),
        })
    kept, dropped = select_pivotal(candidates)
    return {"factors": factors, "pivotal": kept, "dropped": dropped}
