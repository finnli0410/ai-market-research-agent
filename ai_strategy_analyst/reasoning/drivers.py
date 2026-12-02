"""R2. Pivotal drivers and a causal chain that ends in an economic quantity."""
from __future__ import annotations

ECONOMIC_QUANTITIES = {"price", "volume", "unit cost", "capital intensity", "value split", "margin"}


def select_drivers(candidates: list[dict]) -> tuple[list[dict], list[dict]]:
    """Keep the top 2–3 by impact × uncertainty. Drop the rest, and drop a third that is under half the leader."""
    ranked = sorted(candidates, key=lambda c: (c["impact"] * c["uncertainty"], c["impact"]), reverse=True)
    if not ranked:
        return [], []
    kept = ranked[:3]
    if len(kept) == 3:
        leader = kept[0]["impact"] * kept[0]["uncertainty"]
        third = kept[2]["impact"] * kept[2]["uncertainty"]
        if third < leader / 2:
            kept = kept[:2]
    if len(ranked) >= 2 and len(kept) < 2:
        kept = ranked[:2]
    kept_names = {c["name"] for c in kept}
    dropped = []
    for c in ranked:
        if c["name"] in kept_names:
            continue
        product = c["impact"] * c["uncertainty"]
        dropped.append({**c, "why_dropped": f"impact × uncertainty = {product}, outside the top drivers"})
    return kept, dropped


def chain_problems(links: list[dict], sensitivity_done: bool) -> list[str]:
    problems = []
    if not links:
        return ["no causal chain"]
    critical = [lk for lk in links if lk.get("critical", True)]
    if any(lk.get("status") == "assumed" for lk in critical) and not sensitivity_done:
        problems.append("an assumed link sits on the critical path without a sensitivity run")
    if not any(lk.get("ksf") for lk in links):
        problems.append("the chain names no KSF")
    last = links[-1]
    if last.get("economic_quantity") not in ECONOMIC_QUANTITIES:
        problems.append("the last node is not an economic quantity")
    for lk in links:
        if not lk.get("evidence_ids") and lk.get("status") != "assumed":
            problems.append(f"link '{lk.get('driver', '')}' has no evidence id")
        if lk.get("status") not in {"observed", "inferred", "assumed"}:
            problems.append("link status must be observed, inferred, or assumed")
    return problems


def counterfactuals(drivers: list[dict], thesis: str) -> list[dict]:
    """Remove each driver and restate the effect on the thesis."""
    rows = []
    for driver in drivers:
        rows.append({
            "removed": driver["name"],
            "effect_on_thesis": (
                f"Without {driver['name']}, the thesis ({thesis[:140]}) loses the mechanism "
                f"that runs through {driver.get('mechanism', 'this driver')}."
            ),
        })
    return rows


def score_drivers(pivotal: list[dict], chain: list[dict], thesis: str, sensitivity_done: bool) -> dict:
    kept, dropped = select_drivers(pivotal)
    kept_names = {d["name"] for d in kept}
    used = [lk for lk in chain if lk.get("driver") in kept_names] or chain
    return {
        "kept": kept,
        "dropped": dropped,
        "chain": used,
        "problems": chain_problems(used, sensitivity_done),
        "counterfactuals": counterfactuals(kept, thesis),
    }
