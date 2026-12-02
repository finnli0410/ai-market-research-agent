"""Ansoff, parenting, BCG, and the buy / ally / do-it-yourself lookup."""
from __future__ import annotations

BCG_LIMITS = (
    "imprecision",
    "external financing ignored",
    "volume-share bias",
    "oversimplification and no synergies",
)

# S6 sl.14, urgency × uncertainty × soft/hard resources. Order of criteria is fixed.
DEVELOPMENT_METHOD = {
    ("high", "high", "soft"): "Ally",
    ("high", "high", "hard"): "Ally/partial buy",
    ("high", "low", "soft"): "Ally/partial buy",
    ("high", "low", "hard"): "Buy",
    ("low", "high", "soft"): "Ally/DIY",
    ("low", "high", "hard"): "Ally/partial buy",
    ("low", "low", "soft"): "Ally/DIY",
    ("low", "low", "hard"): "DIY/buy",
}

INTEGRATION = {
    ("high", "low"): "preservation",
    ("high", "high"): "symbiosis",
    ("low", "high"): "absorption",
    ("low", "low"): "intensive care",
}

ANSOFF = {
    ("existing", "existing"): "market penetration",
    ("new", "existing"): "products and services development",
    ("existing", "new"): "market development",
    ("new", "new"): "unrelated diversification",
}

QUESTIONABLE_DIVERSIFICATION = ("risk spreading", "reacting to decline", "managers' ambitions")

DD_CATEGORIES = (
    "financial", "legal", "operational", "commercial", "hr", "ip", "it",
    "cybersecurity", "esg", "tax",
)
HBR_MA_CHECKS = (
    "core asset and full rights, not only a licence",
    "every shareholder engaged early",
    "culture and chemistry assessed",
)
PMI_PHASES = ("preparation", "day one", "first 30 days", "days 30–90", "post 90")


def ansoff(product: str, market: str) -> str:
    return ANSOFF[(product, market)]


def bcg_quadrant(relative_share: float, business_growth_pct: float, market_growth_pct: float) -> str:
    """[CONVENTION] High share means relative share ≥ 1. High growth means growth ≥ the market."""
    high_share = relative_share >= 1
    high_growth = business_growth_pct >= market_growth_pct
    if high_share and high_growth:
        return "star"
    if high_share and not high_growth:
        return "cash cow"
    if high_growth:
        return "question mark"
    return "dog"


BCG_ACTION = {
    "star": "invest",
    "question mark": "observe",
    "cash cow": "fund the rest of the portfolio",
    "dog": "dispose",
}


def development_method(urgency: str, uncertainty: str, resources: str) -> str:
    key = (urgency.lower(), uncertainty.lower(), resources.lower())
    if key not in DEVELOPMENT_METHOD:
        raise ValueError("urgency and uncertainty must be high or low; resources must be soft or hard")
    return DEVELOPMENT_METHOD[key]


def integration_style(autonomy: str, knowledge_transfer: str) -> str:
    return INTEGRATION[(autonomy.lower(), knowledge_transfer.lower())]


def score_corporate(extracted: dict, evidence: dict) -> dict:
    moves = []
    for move in extracted.get("moves", []):
        if move.get("product") not in {"existing", "new"} or move.get("market") not in {"existing", "new"}:
            moves.append({**move, "name": move.get("name") or "insufficient evidence",
                          "ansoff": "insufficient evidence", "questionable_motive": False})
            continue
        moves.append({
            **move,
            "ansoff": ansoff(move["product"], move["market"]),
            "questionable_motive": move.get("motive") in QUESTIONABLE_DIVERSIFICATION,
        })
    portfolio = []
    for unit in extracted.get("portfolio", []):
      try:
        if unit.get("revenue_now_evidence_id"):
            from ..reasoning.benchmark import cagr
            now = evidence[unit["revenue_now_evidence_id"]]
            then = evidence[unit["revenue_then_evidence_id"]]
            share = evidence[unit["share_evidence_id"]]
            best = evidence[unit["best_share_evidence_id"]]
            market_g = evidence[unit["market_growth_evidence_id"]]
            growth_pct = cagr(float(then.value), float(now.value), float(unit["years"])) * 100
            relative = float(share.value) / float(best.value)
            ids = [now.id, then.id, share.id, best.id, market_g.id]
            market_growth_pct = float(market_g.value)
        else:
            rel = evidence[unit["relative_share_evidence_id"]]
            growth = evidence[unit["growth_evidence_id"]]
            market_g = evidence[unit["market_growth_evidence_id"]]
            growth_pct = float(growth.value)
            relative = float(rel.value)
            market_growth_pct = float(market_g.value)
            ids = [rel.id, growth.id, market_g.id]
        quadrant = bcg_quadrant(relative, growth_pct, market_growth_pct)
        portfolio.append({
            "sbu": unit["sbu"],
            "relative_share": relative,
            "growth_pct": growth_pct,
            "market_growth_pct": market_growth_pct,
            "quadrant": quadrant,
            "action": BCG_ACTION[quadrant],
            "evidence_ids": ids,
        })
      except (KeyError, TypeError, ValueError, ZeroDivisionError):
        continue
    method = extracted.get("development") or {}
    recommended = None
    if method:
        try:
            recommended = development_method(method["urgency"], method["uncertainty"], method["resources"])
        except (KeyError, ValueError, TypeError):
            recommended = "insufficient evidence"
    stated = extracted.get("stated_allocation") or {}
    actual = extracted.get("actual_allocation") or {}
    gap = None
    if stated.get("evidence_id") in evidence and actual.get("evidence_id") in evidence:
        s_ev, a_ev = evidence[stated["evidence_id"]], evidence[actual["evidence_id"]]
        if isinstance(s_ev.value, (int, float)) and isinstance(a_ev.value, (int, float)):
            gap = {
                "metric": stated.get("metric", "r_and_d_pct"),
                "stated": float(s_ev.value),
                "actual": float(a_ev.value),
                "difference": float(s_ev.value) - float(a_ev.value),
                "evidence_ids": [s_ev.id, a_ev.id],
            }
    return {
        "moves": moves,
        "portfolio": portfolio,
        "bcg_limits": list(BCG_LIMITS),
        "parenting": extracted.get("parenting") or {},
        "synergy": extracted.get("synergy") or {},
        "development": {**method, "recommendation": recommended} if method else {},
        "allocation_gap": gap,
        "vertical": extracted.get("vertical") or {},
        "innovation": extracted.get("innovation") or {},
        "integration": extracted.get("integration") or {},
        "alliances": extracted.get("alliances") or [],
        "ma_option": extracted.get("ma_option") or {},
    }
