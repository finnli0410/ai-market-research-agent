"""R6. Red-team the recommendation and set the confidence level."""
from __future__ import annotations


def confidence_level(min_independent_on_critical_path: int, sensitivities_survive: bool,
                     disconfirming_material: bool) -> tuple[str, str]:
    fails = []
    if min_independent_on_critical_path < 2:
        fails.append("a critical-path link has fewer than two independent sources")
    if not sensitivities_survive:
        fails.append("the recommendation does not survive every sensitivity")
    if disconfirming_material:
        fails.append("the disconfirming search found material contrary evidence")
    if not fails:
        return "High", "Every critical-path link has at least two independent sources, sensitivities hold, and nothing material was found against the thesis."
    if len(fails) == 1:
        return "Medium", fails[0]
    return "Low", "; ".join(fails)


def sensitivity(company_growth: float, market_growth: float, feasibility: str,
                scale_score: int, scale_floor: int = 3) -> dict:
    """[CONVENTION] ±20% on growth and ±1 on a 1–5 scale. Break-even growth is market growth."""
    down = company_growth * 0.8
    up = company_growth * 1.2
    growth_survives = down >= market_growth
    scale_down = scale_score - 1
    scale_survives = scale_down >= scale_floor and feasibility != "Fail"
    # A Pass that is one step from Fail is modelled by scale_score == scale_floor.
    return {
        "growth_minus_20": down,
        "growth_plus_20": up,
        "market_growth": market_growth,
        "break_even_growth": market_growth,
        "growth_survives": growth_survives,
        "scale_minus_1": scale_down,
        "scale_survives": scale_survives,
        "survives": growth_survives and scale_survives,
        "flips_when": (
            f"Company growth at or below the market growth of {market_growth:.4f}, "
            f"or a one-step scale downgrade from {scale_score} through the floor of {scale_floor}."
        ),
    }


def saf_tie(options: list[dict]) -> bool:
    if len(options) < 2:
        return False
    a, b = options[0], options[1]
    return (a["suitability"], a["acceptability"], a["feasibility"]) == (
        b["suitability"], b["acceptability"], b["feasibility"])


def pre_mortem() -> list[dict]:
    return [
        {"cause": "A key stakeholder blocks the option", "mapped_to": "acceptability"},
        {"cause": "The scarce resource is already committed", "mapped_to": "feasibility"},
        {"cause": "The best rival matches the move within the year", "mapped_to": "competitor response"},
    ]


def independent_sources(evidence_ids: list[str], evidence: dict) -> int:
    return len({evidence[i].source_id for i in evidence_ids if i in evidence})
