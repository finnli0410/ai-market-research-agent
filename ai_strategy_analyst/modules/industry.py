"""Industry structure: six forces, life cycle, KSF, strategic groups, HHI as a supplement.

Scoring moved here from the original strategy.py. Public authorities are the sixth force.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from statistics import mean
from typing import Literal

Level = Literal["low", "medium", "high"]

FORCES = (
    "rivalry", "new_entrants", "buyer_power", "supplier_power",
    "substitutes", "public_authorities",
)

FORCE_LABELS = {
    "rivalry": "Competitive rivalry",
    "new_entrants": "Threat of new entrants",
    "buyer_power": "Buyer power",
    "supplier_power": "Supplier power",
    "substitutes": "Threat of substitutes",
    "public_authorities": "Public authorities",
}

# Slide KSF responses to a strong force (S2 sl.18).
KSF_BY_FORCE = {
    "supplier_power": ["develop other sources of procurement", "vertical integration"],
    "buyer_power": ["brand", "distribution", "vertical integration"],
    "substitutes": ["quality/price balance", "loyalty", "innovation"],
    "new_entrants": ["loyalty", "know-how protection"],
    "public_authorities": ["lobbying"],
    "rivalry": ["innovation", "loyalty", "fixed-cost reduction", "rare resources"],
}

GENERIC_AXES = {
    "price", "quality", "size", "innovation", "cost", "differentiation",
    "value", "growth", "scale",
}

# Rivalry labels that fit each life-cycle stage. Used only as a consistency check.
STAGE_RIVALRY = {
    "development": {"weak"},
    "growth": {"weak", "average"},
    "shake-out": {"average", "strong", "very strong"},
    "maturity": {"average", "strong", "very strong"},
    "decline": {"strong", "very strong"},
}


@dataclass(frozen=True)
class Indicator:
    name: str
    value: float | str
    sources: tuple[str, ...]
    unit: str = ""


def _band(x: float, cuts: tuple[float, float, float, float], reverse: bool = False) -> int:
    s = 1 + sum(x > c for c in cuts)
    return 6 - s if reverse else s


RULES = {
    "rivalry": {
        "hhi": lambda v: _band(v, (1000, 1800, 3000, 5000), reverse=True),
        "market_growth_pct": lambda v: _band(v, (0, 5, 10, 20), reverse=True),
    },
    "new_entrants": {
        "capex_to_revenue_pct": lambda v: _band(v, (5, 10, 20, 30), reverse=True),
        "switching_costs": lambda v: {"low": 5, "medium": 3, "high": 1}[v],
    },
    "buyer_power": {
        "top_customer_share_pct": lambda v: _band(v, (5, 10, 20, 30)),
        "switching_costs": lambda v: {"low": 5, "medium": 3, "high": 1}[v],
    },
    "supplier_power": {
        "supplier_hhi": lambda v: _band(v, (1000, 1800, 3000, 5000)),
    },
    "substitutes": {
        "substitute_price_performance": lambda v: {"worse": 1, "similar": 3, "better": 5}[v],
    },
    # [CONVENTION] The slides name the force and give no indicator formula.
    "public_authorities": {
        "regulatory_intensity": lambda v: {"low": 1, "medium": 3, "high": 4, "very_high": 5}[v],
        "compliance_cost_pct": lambda v: _band(v, (1, 3, 6, 10)),
    },
}


def hhi(shares_pct: list[float]) -> float:
    """Herfindahl-Hirschman index on percentage shares (0–10,000).

    With only the top-k shares known, this is a lower bound.
    """
    if any(s < 0 for s in shares_pct) or sum(shares_pct) > 100.0001:
        raise ValueError("shares must be non-negative and sum to <= 100")
    return float(sum(s * s for s in shares_pct))


def hhi_band(h: float) -> str:
    """Supplementary only. US DOJ/FTC Merger Guidelines (2023). Not a course rule."""
    return "highly concentrated" if h > 1800 else "moderately concentrated" if h >= 1000 else "unconcentrated"


def cr(shares_pct: list[float], k: int = 4) -> float:
    return float(sum(sorted(shares_pct, reverse=True)[:k]))


def force_label(score: float) -> str:
    if score <= 2.5:
        return "weak"
    if score < 3.5:
        return "average"
    if score >= 4.5:
        return "very strong"
    return "strong"


def legacy_rating(score: float) -> str:
    """Original repo words, kept for one release: low / medium / high."""
    return "low" if score < 2.5 else "medium" if score < 3.5 else "high"


@dataclass
class ForceScore:
    force: str
    score: float | None
    rating: str
    evidence: list[tuple[Indicator, int]] = field(default_factory=list)
    legacy_rating: str = ""

    @property
    def sources(self) -> list[str]:
        return sorted({s for ind, _ in self.evidence for s in ind.sources})


def score_force(force: str, indicators: list[Indicator]) -> ForceScore:
    rules = RULES[force]
    ev = [(i, rules[i.name](i.value)) for i in indicators if i.name in rules]
    if not ev:
        return ForceScore(force, None, "insufficient evidence")
    s = mean(x for _, x in ev)
    rounded = round(s, 2)
    return ForceScore(force, rounded, force_label(rounded), ev, legacy_rating(rounded))


def industry_attractiveness(scores: list[ForceScore]) -> float | None:
    """1 (unattractive) .. 5 (attractive) = 6 − mean force strength over forces with evidence."""
    known = [f.score for f in scores if f.score is not None]
    return round(6 - mean(known), 2) if known else None


def attractiveness_label(score: float | None) -> str:
    if score is None:
        return "insufficient evidence"
    return "attractive" if score >= 3.5 else "unattractive"


def infer_life_cycle(growth_pct: float, net_entry: str, rivalry_label: str | None = None) -> str:
    """[CONVENTION] See conventions.py. net_entry is 'net entry', 'net exit', or 'balanced'."""
    if growth_pct >= 20 and net_entry == "net entry" and rivalry_label == "weak":
        return "development"
    if growth_pct >= 8:
        return "growth"
    if growth_pct < 0:
        return "decline"
    if net_entry == "net exit":
        return "shake-out"
    return "maturity"


def life_cycle_consistent(stage: str, rivalry_label: str | None) -> bool:
    if stage not in STAGE_RIVALRY or not rivalry_label or rivalry_label == "insufficient evidence":
        return False
    return rivalry_label in STAGE_RIVALRY[stage]


def ksf_for_strong_forces(scores: list[ForceScore]) -> list[dict]:
    rows = []
    for fs in scores:
        if fs.rating in {"strong", "very strong"}:
            rows.append({
                "force": fs.force,
                "label": fs.rating,
                "ksf": list(KSF_BY_FORCE[fs.force]),
                "evidence_ids": list(fs.sources),
            })
    return rows


def axes_are_generic(axis_x: str, axis_y: str) -> bool:
    def generic(axis: str) -> bool:
        token = axis.strip().lower()
        return token in GENERIC_AXES
    return generic(axis_x) or generic(axis_y)


def score_industry(extracted: dict, evidence: dict) -> dict:
    """Turn extracted indicator ids into force scores, KSF, life cycle, and groups."""
    by_force: dict[str, list[Indicator]] = {f: [] for f in FORCES}
    for ind in extracted.get("indicators") or []:
        force, name = ind.get("force"), ind.get("name")
        if force not in RULES or name not in RULES.get(force, {}):
            continue
        ev = evidence.get(ind.get("evidence_id"))
        if ev is None or ev.value is None:
            continue
        try:
            by_force[force].append(Indicator(name, ev.value, (ev.id,), ev.unit))
        except (KeyError, TypeError, ValueError):
            continue
    scores = [score_force(f, by_force[f]) for f in FORCES]
    attract = industry_attractiveness(scores)
    rivalry = next(s for s in scores if s.force == "rivalry")
    growth_ev = evidence.get(extracted.get("growth_evidence_id"))
    if growth_ev is not None and isinstance(growth_ev.value, (int, float)) and extracted.get("net_entry"):
        stage = infer_life_cycle(float(growth_ev.value), extracted["net_entry"], rivalry.rating)
        growth_pct = float(growth_ev.value)
        growth_id = growth_ev.id
    else:
        stage = "insufficient evidence"
        growth_pct = None
        growth_id = ""
    shares = []
    share_ids = []
    for row in extracted.get("shares") or []:
        ev = evidence.get(row.get("evidence_id"))
        if ev is None or not isinstance(ev.value, (int, float)):
            continue
        shares.append(float(ev.value))
        share_ids.append(ev.id)
    hhi_value = hhi(shares) if shares else None
    market_definition = extracted.get("market_definition") or {}
    if isinstance(market_definition, str):
        market_definition = {"definition": market_definition, "missing_players": [], "checked_missing_players": False}
    axes = extracted.get("axes") or {}
    if isinstance(axes, str):
        axes = {}
    return {
        "forces": [
            {
                "force": fs.force,
                "title": FORCE_LABELS[fs.force],
                "score": fs.score,
                "label": fs.rating,
                "evidence_ids": fs.sources,
                "as_of": extracted.get("as_of", ""),
                "indicators": [
                    {"name": ind.name, "value": ind.value, "unit": ind.unit,
                     "score": sc, "evidence_ids": list(ind.sources)}
                    for ind, sc in fs.evidence
                ],
            }
            for fs in scores
        ],
        "attractiveness": attract,
        "attractiveness_label": attractiveness_label(attract),
        "life_cycle": stage,
        "life_cycle_consistent": life_cycle_consistent(stage, rivalry.rating),
        "rivalry_label": rivalry.rating,
        "ksf": ksf_for_strong_forces(scores),
        "axes": {
            "x": axes.get("x", ""),
            "y": axes.get("y", ""),
            "generic": axes_are_generic(axes.get("x", ""), axes.get("y", "")),
            "evidence_ids": list(axes.get("evidence_ids") or []),
        },
        "groups": extracted.get("groups") or [],
        "market_definition": market_definition,
        "hhi": {
            "value": hhi_value,
            "band": hhi_band(hhi_value) if hhi_value is not None else None,
            "supplementary": True,
            "evidence_ids": share_ids,
            "lower_bound": True,
        },
        "as_of": extracted.get("as_of", ""),
        "latest_annual_report_year": extracted.get("latest_annual_report_year"),
        "growth_pct": growth_pct,
        "growth_evidence_id": growth_id,
        "net_entry": extracted.get("net_entry") or "insufficient evidence",
        "net_entry_evidence_id": extracted.get("net_entry_evidence_id", ""),
    }
