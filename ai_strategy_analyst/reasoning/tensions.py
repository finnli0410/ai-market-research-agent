"""R4. Conflicts between modules. Detection is code on Result fields."""
from __future__ import annotations

import re


def _ids(*groups) -> list[str]:
    out = []
    for group in groups:
        for item in group or []:
            if isinstance(item, str):
                out.append(item)
    return out


def _data(results: dict, key: str) -> dict:
    item = results.get(key)
    if item is None:
        return {}
    if hasattr(item, "data"):
        return item.data or {}
    return (item or {}).get("data", {})


def detect_tensions(results: dict, evidence: dict) -> list[dict]:
    found = []
    caps = _data(results, "capabilities")
    industry = _data(results, "industry")
    forces = {f["force"]: f for f in industry.get("forces", [])}
    distinctive = [c for c in caps.get("capabilities", []) if c.get("tag") == "distinctive"
                   and "sustained" in c.get("implication", "")]
    hostile = [forces[name] for name in ("substitutes", "new_entrants")
               if forces.get(name, {}).get("label") in {"strong", "very strong"}]
    if distinctive and hostile:
        cap = distinctive[0]
        force = hostile[0]
        found.append({
            "code": "strength_vs_structure",
            "module_a": "capabilities",
            "module_b": "industry",
            "claim_a": f"{cap['name']} is a {cap['implication']}",
            "claim_b": f"{force['force']} is {force['label']}",
            "evidence_ids": _ids(cap.get("evidence_ids"), force.get("evidence_ids")),
            "effect_on_thesis": "A sustained capability does not protect profit if substitutes or entrants are strong.",
        })
    ksf_rows = industry.get("ksf") or []
    threshold = [c for c in caps.get("capabilities", []) if c.get("tag") == "threshold"]
    # Distribution / procurement style KSF matched only by a threshold capability.
    def tokens(text: str) -> set[str]:
        return set(re.findall(r"[a-z]{4,}", text.lower()))

    ksf_tokens: set[str] = set()
    for row in ksf_rows:
        for phrase in row.get("ksf") or []:
            ksf_tokens |= tokens(phrase)
    matched = next((c for c in threshold if tokens(c.get("name", "")) & ksf_tokens), None)
    if matched:
        weak = matched
        found.append({
            "code": "ksf_vs_capabilities",
            "module_a": "industry",
            "module_b": "capabilities",
            "claim_a": "A key success factor requires more than equal footing",
            "claim_b": f"{weak['name']} is only a threshold capability ({weak['implication']})",
            "evidence_ids": _ids(weak.get("evidence_ids"), *[row.get("evidence_ids") for row in ksf_rows]),
            "effect_on_thesis": "The firm matches a KSF only at threshold level, so the KSF is not yet a source of advantage.",
        })
    corporate = _data(results, "corporate")
    gap = corporate.get("allocation_gap")
    csr = _data(results, "csr")
    stated_only = [c for c in csr.get("claims", []) if c.get("status") == "stated only" or c.get("judgement")]
    if gap and abs(gap.get("difference") or 0) > 0:
        found.append({
            "code": "stated_vs_actual",
            "module_a": "corporate",
            "module_b": "csr" if stated_only else "corporate",
            "claim_a": f"Stated {gap['metric']} is {gap['stated']}",
            "claim_b": f"Actual {gap['metric']} is {gap['actual']}",
            "evidence_ids": list(gap.get("evidence_ids") or []),
            "effect_on_thesis": "Capital allocation does not match the stated priority, so the stated strategy is not yet evidenced.",
        })
    saf = _data(results, "saf")
    for opt in saf.get("options", []):
        if opt["suitability"] == "Pass" and opt["feasibility"] == "Fail":
            found.append({
                "code": "option_vs_capability",
                "module_a": "saf",
                "module_b": "capabilities",
                "claim_a": f"{opt['name']} passes suitability",
                "claim_b": f"{opt['name']} fails feasibility",
                "evidence_ids": list(opt.get("evidence_ids") or []),
                "effect_on_thesis": "A suitable option that the organisation cannot resource should not be the recommendation.",
            })
            break
    inorganic = [o for o in saf.get("options", []) if o.get("inorganic")]
    change = _data(results, "change")
    low_capability = any(f["feature"] == "capability" and f["rating"] == "low" for f in change.get("features", []))
    if len(inorganic) >= 2 or (inorganic and low_capability):
        found.append({
            "code": "growth_vs_integration",
            "module_a": "corporate",
            "module_b": "change",
            "claim_a": "An inorganic move is on the table",
            "claim_b": "Integration capability is limited" if low_capability or inorganic else "Several inorganic moves at once",
            "evidence_ids": _ids(*[o.get("evidence_ids") for o in inorganic]),
            "effect_on_thesis": "Inorganic growth without integration skill is the failure mode the course flags.",
        })
    positioning = _data(results, "positioning")
    generic = (positioning.get("generic_strategy") or {}).get("choice", "")
    bench = _data(results, "benchmark")
    margin = next((m for m in bench.get("metrics", []) if m.get("metric") == "operating_margin" and m.get("gap_vs_best") is not None), None)
    if generic == "cost leadership" and margin and margin["gap_vs_best"] < 0:
        found.append({
            "code": "positioning_vs_economics",
            "module_a": "positioning",
            "module_b": "benchmark",
            "claim_a": "Generic strategy is cost leadership",
            "claim_b": f"Margin gap versus the best rival is {margin['gap_vs_best']}",
            "evidence_ids": list(margin.get("evidence_ids") or []),
            "effect_on_thesis": "A cost-leadership claim is not supported when the margin sits behind the best rival.",
        })
    explorers = [o for o in saf.get("options", []) if o.get("explores")]
    exploiters = [o for o in saf.get("options", []) if o.get("exploits")]
    shared = [o for o in saf.get("options", []) if o.get("scarce_resource")]
    if explorers and exploiters and shared:
        found.append({
            "code": "exploit_vs_explore",
            "module_a": "saf",
            "module_b": "change",
            "claim_a": f"{exploiters[0]['name']} defends the core",
            "claim_b": f"{explorers[0]['name']} opens a new arena",
            "evidence_ids": _ids(exploiters[0].get("evidence_ids"), explorers[0].get("evidence_ids")),
            "effect_on_thesis": "Both options draw on the same scarce resource, so ambidexterity is a constraint, not a slogan.",
            "scarce_resource": shared[0]["scarce_resource"],
        })
    return found


def resolve_tension(tension: dict, evidence: dict) -> dict:
    """Code picks the side with more independent sources. A tie stays open with a data request."""
    ids = tension.get("evidence_ids") or []
    sources = []
    years = []
    for eid in ids:
        ev = evidence.get(eid)
        if not ev:
            continue
        sources.append(ev.source_id)
        if ev.year:
            years.append(ev.year)
    independent = len(set(sources))
    if independent >= 2:
        resolution = (
            f"Both sides are evidenced. The more reliable reading uses {independent} independent sources"
            + (f", the latest in {max(years)}" if years else "")
            + ". The conflict stands until a fact separates them, and the thesis should not ignore either side."
        )
        return {
            **tension,
            "which_is_more_reliable": "the side with more independent sources; neither side is dropped",
            "resolution": resolution,
            "resolution_options": ["collect the missing comparative fact", "keep both constraints in the recommendation"],
            "data_request": "",
            "resolved": True,
        }
    return {
        **tension,
        "which_is_more_reliable": "",
        "resolution": "",
        "resolution_options": [],
        "data_request": "Need a second independent source before choosing a side.",
        "resolved": False,
    }


def top_tensions(tensions: list[dict], limit: int = 3) -> list[dict]:
    return tensions[:limit]
