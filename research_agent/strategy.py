"""Backwards-compatible exports. Scoring now lives in ai_strategy_analyst.modules."""
from ai_strategy_analyst.modules.capabilities import VrioTest as Evidence
from ai_strategy_analyst.modules.capabilities import vrio
from ai_strategy_analyst.modules.industry import (
    FORCES, RULES, ForceScore, Indicator, cr, hhi, hhi_band, industry_attractiveness, score_force,
)
from ai_strategy_analyst.modules.positioning import ValueSplit, gross_margin_capture, value_split

__all__ = [
    "Evidence", "vrio", "FORCES", "RULES", "ForceScore", "Indicator", "cr", "hhi", "hhi_band",
    "industry_attractiveness", "score_force", "ValueSplit", "gross_margin_capture", "value_split",
]
