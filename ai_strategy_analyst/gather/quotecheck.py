"""Quote and number checks used by the verification gate."""
from __future__ import annotations

from ..context import ComputedNumber, Evidence
from ..textutil import norm_ws


def quote_in_text(quote: str, text: str) -> bool:
    if not quote or not text:
        return False
    return norm_ws(quote) in norm_ws(text)


def recompute(number: ComputedNumber, evidence: dict[str, Evidence]) -> float:
    op = number.op
    inputs = number.inputs

    def val(key: str) -> float:
        return float(evidence[inputs[key]].value)

    if op == "identity":
        return float(evidence[inputs["id"]].value)
    if op == "sub":
        return val("a") - val("b")
    if op == "div":
        return val("a") / val("b")
    if op == "cagr":
        start, end = val("start"), val("end")
        years = float(inputs["years"])
        if start <= 0 or years <= 0:
            raise ValueError("CAGR needs a positive base and a positive year span")
        return (end / start) ** (1 / years) - 1
    if op == "mean":
        values = [float(v) for v in inputs["values"]]
        return sum(values) / len(values)
    if op == "hhi":
        ids = inputs.get("evidence_ids") or []
        shares = [float(evidence[i].value) for i in ids] if ids else [float(v) for v in inputs["shares"]]
        return float(sum(s * s for s in shares))
    if op == "attract":
        vals = [float(v) for v in inputs["values"]]
        return 6 - (sum(vals) / len(vals))
    if op == "force":
        from ..modules.industry import RULES
        parts = [RULES[inputs["force"]][item["name"]](evidence[item["evidence_id"]].value)
                 for item in inputs["indicators"]]
        return sum(parts) / len(parts)
    if op == "ratio_of_growth":
        return val("a") / val("b")
    if op == "firm_share":
        wtp, price, cost = val("wtp"), val("price"), val("cost")
        created = wtp - cost
        return 0.0 if created == 0 else (price - cost) / created
    if op == "pp_gap":
        return (val("a") - val("b")) * (100 if inputs.get("scale") == "fraction_to_pp" else 1)
    raise ValueError(f"unknown computed op {op}")


def numbers_match(reported: float, derived: float, tol: float = 1e-6) -> bool:
    scale = max(abs(reported), abs(derived), 1.0)
    return abs(reported - derived) <= tol * scale
