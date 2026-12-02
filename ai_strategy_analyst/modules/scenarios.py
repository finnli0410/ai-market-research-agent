"""Forecast type and named scenarios when uncertainty is high."""
from __future__ import annotations


def forecast_type(uncertainty: int) -> str:
    """[CONVENTION] 1–2 projection, 3 range, 4–5 alternative futures."""
    if uncertainty <= 2:
        return "projection"
    if uncertainty == 3:
        return "range"
    return "alternative futures"


def score_scenarios(extracted: dict, evidence: dict, pivotal: list[dict]) -> dict:
    if not pivotal:
        return {"forecast": "insufficient evidence", "scenarios": [], "robust": [], "contingent": []}
    top_uncertainty = max(int(p["uncertainty"]) for p in pivotal[:2])
    kind = extracted.get("forecast_override") or forecast_type(top_uncertainty)
    scenarios = list(extracted.get("scenarios") or [])
    if kind != "alternative futures":
        scenarios = []
    option_survival = extracted.get("option_survival") or {}
    n = len(scenarios)
    robust, contingent = [], []
    for name, survived in option_survival.items():
        if n and len(survived) >= n:
            robust.append(name)
        else:
            contingent.append({"option": name, "survives": list(survived)})
    return {
        "forecast": kind,
        "uncertainty": top_uncertainty,
        "drivers": [p["name"] for p in pivotal[:2]],
        "scenarios": scenarios,
        "robust": robust,
        "contingent": contingent,
    }
