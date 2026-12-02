"""Positioning, generic strategy, strategic clock, and value capture."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ValueSplit:
    created: float
    firm: float
    buyer: float
    firm_share: float


def value_split(wtp: float, price: float, cost: float) -> ValueSplit:
    """Brandenburger & Stuart (1996) value-based strategy, per unit."""
    if not cost <= price <= wtp:
        raise ValueError("requires cost <= price <= willingness to pay")
    created = wtp - cost
    return ValueSplit(created, price - cost, wtp - price, (price - cost) / created if created else 0.0)


def gross_margin_capture(revenue: float, cogs: float) -> float:
    """Observable lower-bound proxy for value captured by the firm: (price − cost) / price."""
    return (revenue - cogs) / revenue


def clock_zone(value: float, price: float) -> str:
    """[CONVENTION] Zones on a 1–5 value × 1–5 price clock."""
    if value <= 2 and price <= 2:
        return "epuration"
    if value >= 4 and price >= 4:
        return "sophistication"
    if value >= 4 and price <= 3:
        return "hybrid"
    if value <= 2 and price >= 4:
        return "economically unviable"
    return "contested middle"


def score_positioning(extracted: dict, evidence: dict) -> dict:
    clock = []
    for row in extracted.get("clock", []):
        value_ev = evidence.get(row.get("value_evidence_id"))
        price_ev = evidence.get(row.get("price_evidence_id"))
        if value_ev is None or price_ev is None:
            continue
        if not isinstance(value_ev.value, (int, float)) or not isinstance(price_ev.value, (int, float)):
            continue
        clock.append({
            "entity": row["entity"],
            "year": row.get("year"),
            "value": float(value_ev.value),
            "price": float(price_ev.value),
            "zone": clock_zone(float(value_ev.value), float(price_ev.value)),
            "evidence_ids": [value_ev.id, price_ev.id],
        })
    capture = None
    block = extracted.get("value_capture")
    if block and all(block.get(k) for k in ("wtp", "price", "cost")):
        try:
            wtp, price, cost = (evidence[block[k]] for k in ("wtp", "price", "cost"))
            split = value_split(float(wtp.value), float(price.value), float(cost.value))
        except (ValueError, KeyError, TypeError):
            capture = None
        else:
            capture = {
                "created": split.created, "firm": split.firm, "buyer": split.buyer,
                "firm_share": split.firm_share,
                "evidence_ids": [wtp.id, price.id, cost.id],
            }
    return {
        "sbus": extracted.get("sbus") or [],
        "generic_strategy": extracted.get("generic_strategy") or {},
        "errc": extracted.get("errc") or {},
        "clock": clock,
        "interactions": extracted.get("interactions") or [],
        "business_model": extracted.get("business_model") or {},
        "value_capture": capture,
        "platform": extracted.get("platform"),
    }
