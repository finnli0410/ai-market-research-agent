"""Suitability, acceptability, feasibility. Rank by fails, then partials. Do not average."""
from __future__ import annotations

RATINGS = ("Pass", "Partial", "Fail")
FEASIBILITY_ROWS = ("organizational", "cultural", "technological", "sales", "financial")


def rollup_feasibility(rows: dict[str, str]) -> str:
    values = [rows[k] for k in FEASIBILITY_ROWS]
    if any(v == "Weak" for v in values):
        return "Fail"
    if all(v == "Strong" for v in values):
        return "Pass"
    return "Partial"


def _cleared(grade: str) -> bool:
    return grade in {"Pass", "Partial"}


def rank_options(options: list[dict]) -> list[dict]:
    def key(opt: dict) -> tuple:
        grades = (opt["suitability"], opt["acceptability"], opt["feasibility"])
        # Anything other than Pass or Partial, including "insufficient evidence", sorts with the fails.
        fails = sum(not _cleared(g) for g in grades)
        partials = sum(g == "Partial" for g in grades)
        return (fails, partials, opt["name"])
    return sorted(options, key=key)


def shortlist(ranked: list[dict], limit: int = 3) -> list[dict]:
    clean = [o for o in ranked if all(_cleared(o[k]) for k in ("suitability", "acceptability", "feasibility"))]
    return clean[:limit]


def _downgrade_without_evidence(grade: str, evidence_ids: list[str]) -> str:
    if grade in {"Pass", "Partial"} and not evidence_ids:
        return "Fail"
    return grade


def roce(ebit: float, capital: float) -> float:
    if capital == 0:
        raise ValueError("capital employed is zero")
    return ebit / capital


def payback_years(investment: float, annual_benefit: float) -> float:
    if annual_benefit <= 0:
        raise ValueError("payback needs a positive annual benefit")
    return investment / annual_benefit


def score_saf(extracted: dict, evidence: dict) -> dict:
    options = []
    for raw in extracted.get("options", []):
        suit_ids = list(raw.get("suitability_evidence_ids") or [])
        acc_ids = list(raw.get("acceptability_evidence_ids") or [])
        fea_ids = list(raw.get("feasibility_evidence_ids") or [])
        rows = dict(raw.get("feasibility_rows") or {})
        if rows and all(k in rows for k in FEASIBILITY_ROWS):
            feasibility = rollup_feasibility(rows)
        else:
            feasibility = raw.get("feasibility") or "insufficient evidence"
        feasibility = _downgrade_without_evidence(feasibility, fea_ids) if feasibility in {"Pass", "Partial", "Fail"} else feasibility
        suitability = raw.get("suitability") or "insufficient evidence"
        acceptability = raw.get("acceptability") or "insufficient evidence"
        suitability = _downgrade_without_evidence(suitability, suit_ids) if suitability in {"Pass", "Partial", "Fail"} else suitability
        acceptability = _downgrade_without_evidence(acceptability, acc_ids) if acceptability in {"Pass", "Partial", "Fail"} else acceptability
        numbers = {"roce": None, "payback": None, "npv": "insufficient evidence"}
        if raw.get("ebit_evidence_id") and raw.get("capital_evidence_id"):
            numbers["roce"] = roce(
                float(evidence[raw["ebit_evidence_id"]].value),
                float(evidence[raw["capital_evidence_id"]].value),
            )
            numbers["roce_evidence_ids"] = [raw["ebit_evidence_id"], raw["capital_evidence_id"]]
        if raw.get("investment_evidence_id") and raw.get("benefit_evidence_id"):
            numbers["payback"] = payback_years(
                float(evidence[raw["investment_evidence_id"]].value),
                float(evidence[raw["benefit_evidence_id"]].value),
            )
            numbers["payback_evidence_ids"] = [raw["investment_evidence_id"], raw["benefit_evidence_id"]]
        options.append({
            "name": raw["name"],
            "type": raw.get("type", ""),
            "method": raw.get("method", ""),
            "suitability": suitability,
            "acceptability": acceptability,
            "feasibility": feasibility,
            "feasibility_rows": rows,
            "suitability_evidence_ids": suit_ids,
            "acceptability_evidence_ids": acc_ids,
            "feasibility_evidence_ids": fea_ids,
            "upstream_ids": list(raw.get("upstream_ids") or []),
            "inorganic": bool(raw.get("inorganic")),
            "ma_checks": raw.get("ma_checks") or {},
            "exploits": bool(raw.get("exploits")),
            "explores": bool(raw.get("explores")),
            "scarce_resource": raw.get("scarce_resource", ""),
            "survives_scenarios": list(raw.get("survives_scenarios") or []),
            "numbers": numbers,
            "owner": raw.get("owner", ""),
            "kpi": raw.get("kpi", ""),
            "kpi_target": raw.get("kpi_target", ""),
            "kpi_date": raw.get("kpi_date", ""),
            "impact": raw.get("impact", ""),
            "risk": raw.get("risk", ""),
            "trigger": raw.get("trigger", ""),
            "evidence_ids": sorted(set(suit_ids + acc_ids + fea_ids)),
        })
    ranked = rank_options(options)
    return {
        "options": ranked,
        "shortlist": [o["name"] for o in shortlist(ranked)],
        "rejected": [o["name"] for o in ranked if o["name"] not in {s["name"] for s in shortlist(ranked)}],
    }
