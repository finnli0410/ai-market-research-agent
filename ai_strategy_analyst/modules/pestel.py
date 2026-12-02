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
    for name in FACTORS:
        row = extracted["factors"][name]
        factors.append({
            "factor": name,
            "claim": row["claim"],
            "evidence_ids": list(row.get("evidence_ids") or []),
            "signal": row.get("signal", ""),
        })
    candidates = []
    for row in extracted.get("candidates", []):
        impact = evidence[row["impact_evidence_id"]]
        uncertainty = evidence[row["uncertainty_evidence_id"]]
        candidates.append({
            "name": row["name"],
            "factor": row["factor"],
            "impact": int(impact.value),
            "uncertainty": int(uncertainty.value),
            "time_to_effect": int(evidence[row["time_evidence_id"]].value) if row.get("time_evidence_id") else None,
            "direction": row.get("direction", ""),
            "effect_on_structure": row.get("effect_on_structure", ""),
            "effect_on_company": row.get("effect_on_company", ""),
            "evidence_ids": [impact.id, uncertainty.id] + list(row.get("evidence_ids") or []),
            "score": int(impact.value) * int(uncertainty.value),
        })
    kept, dropped = select_pivotal(candidates)
    return {"factors": factors, "pivotal": kept, "dropped": dropped}
