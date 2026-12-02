"""Scoring rules are deterministic and do not call a model."""
import pytest

from ai_strategy_analyst.modules.capabilities import VrioTest, capability_tag, implication_label, vrio, vrio_record
from ai_strategy_analyst.modules.change import change_style, transformational_risk
from ai_strategy_analyst.modules.corporate import bcg_quadrant, development_method
from ai_strategy_analyst.modules.industry import (
    FORCES, Indicator, force_label, hhi, hhi_band, infer_life_cycle, industry_attractiveness,
    ksf_for_strong_forces, life_cycle_consistent, score_force,
)
from ai_strategy_analyst.modules.pestel import select_pivotal
from ai_strategy_analyst.modules.positioning import value_split
from ai_strategy_analyst.modules.saf import rank_options, rollup_feasibility
from ai_strategy_analyst.modules.stakeholders import classify_stance, quadrant
from ai_strategy_analyst.reasoning.benchmark import build_benchmark, cagr, gap_trend
from ai_strategy_analyst.reasoning.drivers import chain_problems, select_drivers
from ai_strategy_analyst.reasoning.frame import frame_problems, question_problems
from ai_strategy_analyst.reasoning.insights import keep_insights
from ai_strategy_analyst.reasoning.redteam import confidence_level, sensitivity
from ai_strategy_analyst.context import Branch, Frame, SubClaim


def test_hhi_is_supplementary_not_a_course_band():
    assert hhi([50, 50]) == 5000
    assert hhi_band(5000) == "highly concentrated"
    assert "Not a course rule" in hhi_band.__doc__
    with pytest.raises(ValueError):
        hhi([60, 50])


def test_public_authorities_is_the_sixth_force():
    assert FORCES[-1] == "public_authorities"
    scored = score_force("public_authorities", [Indicator("regulatory_intensity", "high", ("E1",))])
    assert scored.score == 4
    assert scored.rating == "strong"


@pytest.mark.parametrize("score,label", [(2.5, "weak"), (2.51, "average"), (3.49, "average"), (3.5, "strong"), (4.49, "strong"), (4.5, "very strong")])
def test_force_label_cuts(score, label):
    assert force_label(score) == label


def test_no_evidence_is_explicit():
    scored = score_force("supplier_power", [Indicator("hhi", 5000, ("E1",))])
    assert scored.score is None and scored.rating == "insufficient evidence"


def test_attractiveness_ignores_unknown_forces():
    known = score_force("rivalry", [Indicator("hhi", 6000, ("E1",))])
    unknown = score_force("supplier_power", [])
    assert known.rating == "weak" and known.legacy_rating == "low"
    assert industry_attractiveness([known, unknown]) == 5


def test_life_cycle_and_consistency():
    assert infer_life_cycle(25, "net entry", "weak") == "development"
    assert infer_life_cycle(9, "balanced", "strong") == "growth"
    assert infer_life_cycle(3, "net exit", "strong") == "shake-out"
    assert infer_life_cycle(3, "balanced", "strong") == "maturity"
    assert infer_life_cycle(-2, "balanced", "very strong") == "decline"
    assert life_cycle_consistent("growth", "strong") is False
    assert life_cycle_consistent("growth", "average") is True


def test_ksf_follows_strong_forces_only():
    strong = score_force("substitutes", [Indicator("substitute_price_performance", "better", ("E1",))])
    weak = score_force("new_entrants", [Indicator("switching_costs", "high", ("E2",))])
    rows = ksf_for_strong_forces([strong, weak])
    assert rows[0]["force"] == "substitutes"
    assert "innovation" in rows[0]["ksf"]
    assert all(row["force"] != "new_entrants" for row in rows)


@pytest.mark.parametrize("flags,expected", [
    ((0, 1, 1, 1), "competitive disadvantage"),
    ((1, 0, 1, 1), "competitive parity"),
    ((1, 1, 0, 1), "temporary competitive advantage"),
    ((1, 1, 1, 0), "unexploited competitive advantage"),
    ((1, 1, 1, 1), "sustained competitive advantage"),
])
def test_vrio_ladder(flags, expected):
    assert vrio(*[VrioTest(bool(f), "e", ("E1",)) for f in flags]) == expected


def test_unexploited_is_labelled_as_not_on_the_slide():
    assert implication_label("unexploited competitive advantage").endswith("(Barney; not on the slide)")
    assert capability_tag("unexploited competitive advantage") == "distinctive"
    assert capability_tag("competitive parity") == "threshold"


def test_vrio_record_rejects_company_level():
    tests = [VrioTest(True, "e", ("E1",)) for _ in range(4)]
    bad = vrio_record("the firm", *tests, level="company", as_of="", vs=[])
    assert bad["valid_level"] is False
    good = vrio_record("a capability", *tests, level="capability", as_of="2024", vs=["Rival"])
    assert good["valid_level"] is True


def test_vrio_requires_sources():
    with pytest.raises(ValueError):
        vrio(VrioTest(True, "e", ()), VrioTest(True, "e", ("E1",)), VrioTest(True, "e", ("E1",)), VrioTest(True, "e", ("E1",)))


def test_value_split():
    split = value_split(100, 70, 40)
    assert (split.created, split.firm, split.buyer, split.firm_share) == (60, 30, 30, 0.5)


@pytest.mark.parametrize("urgency,uncertainty,resources,expected", [
    ("high", "high", "soft", "Ally"),
    ("high", "high", "hard", "Ally/partial buy"),
    ("high", "low", "soft", "Ally/partial buy"),
    ("high", "low", "hard", "Buy"),
    ("low", "high", "soft", "Ally/DIY"),
    ("low", "high", "hard", "Ally/partial buy"),
    ("low", "low", "soft", "Ally/DIY"),
    ("low", "low", "hard", "DIY/buy"),
])
def test_development_method_table(urgency, uncertainty, resources, expected):
    assert development_method(urgency, uncertainty, resources) == expected


def test_bcg_convention():
    assert bcg_quadrant(1.2, 12, 8) == "star"
    assert bcg_quadrant(1.2, 4, 8) == "cash cow"
    assert bcg_quadrant(0.4, 12, 8) == "question mark"
    assert bcg_quadrant(0.4, 4, 8) == "dog"


def test_saf_ranks_by_fails_then_partials_and_does_not_average():
    ranked = rank_options([
        {"name": "acquire", "suitability": "Pass", "acceptability": "Pass", "feasibility": "Fail"},
        {"name": "partner", "suitability": "Partial", "acceptability": "Partial", "feasibility": "Partial"},
        {"name": "defend", "suitability": "Pass", "acceptability": "Pass", "feasibility": "Pass"},
    ])
    assert [o["name"] for o in ranked] == ["defend", "partner", "acquire"]
    assert rollup_feasibility({k: "Strong" for k in ("organizational", "cultural", "technological", "sales", "financial")}) == "Pass"
    assert rollup_feasibility({"organizational": "Weak", "cultural": "Strong", "technological": "Strong", "sales": "Strong", "financial": "Strong"}) == "Fail"


def test_stakeholder_quadrants_and_stance():
    assert quadrant("high", "high")[0] == "key players"
    assert quadrant("high", "low")[0] == "sleeping giants"
    assert quadrant("low", "high")[0] == "gadflies"
    assert quadrant("low", "low")[0] == "irrelevants"
    assert classify_stance({"rationale": "enlightened self-interest", "leadership": "enlightened self-interest",
                            "management": "enlightened self-interest", "mode": "laissez-faire", "relationships": "laissez-faire"})["stance"] == "enlightened self-interest"
    assert classify_stance({"rationale": "laissez-faire", "leadership": "enlightened self-interest"})["stance"] == "insufficient evidence"


def test_change_style_and_transformational_flag():
    assert change_style("high", "low") == "Persuasion"
    assert change_style("high", "high") == "Collaboration"
    assert change_style("low", "low") == "Direction"
    assert change_style("low", "high") == "Coaching"
    assert transformational_risk("transformational", "Direction", "low") is True
    assert transformational_risk("incremental", "Direction", "low") is False


def test_pivotal_cap_and_driver_drop():
    candidates = [{"name": str(i), "impact": i, "uncertainty": i, "direction": "more"} for i in range(1, 9)]
    kept, dropped = select_pivotal(candidates, limit=6)
    assert len(kept) == 6 and kept[0]["name"] == "8"
    assert dropped
    drivers, gone = select_drivers([
        {"name": "a", "impact": 5, "uncertainty": 5},
        {"name": "b", "impact": 5, "uncertainty": 4},
        {"name": "c", "impact": 2, "uncertainty": 2},
        {"name": "d", "impact": 1, "uncertainty": 1},
    ])
    assert [d["name"] for d in drivers] == ["a", "b"]
    assert {d["name"] for d in gone} == {"c", "d"}


def test_chain_requires_an_economic_ending_and_sensitivity_for_assumed_links():
    links = [
        {"driver": "x", "status": "assumed", "critical": True, "evidence_ids": [], "ksf": "innovation", "economic_quantity": "margin"},
    ]
    assert any("sensitivity" in p for p in chain_problems(links, sensitivity_done=False))
    assert chain_problems(links, sensitivity_done=True) == []


def test_benchmark_uses_ratios_and_drops_a_different_currency():
    rows = []
    for entity, then, now, currency in (
        ("Co", 80, 140, "USD"),
        ("A", 200, 260, "USD"),
        ("B", 30, 40, "EUR"),
    ):
        for year, value in ((2020, then), (2024, now)):
            rows.append({"entity": entity, "metric": "revenue", "year": year, "value": value,
                         "currency": currency, "definition": "revenue", "evidence_id": f"{entity}-{year}", "unit": "m"})
    table = build_benchmark(rows, "Co", ["A", "B", "Missing"], (2020, 2024), ["revenue"])["metrics"][0]
    assert table["missing"] == ["Missing"]
    assert table["excluded"][0]["entity"] == "B"
    assert table["best_entity"] == "A"
    assert table["company_growth"] == pytest.approx(cagr(80, 140, 4))
    assert gap_trend(-10, -4) == "closing"
    assert gap_trend(-4, -10) == "widening"


def test_question_and_confidence_rules():
    assert "no horizon" in question_problems("Should Acme partner or wait?", "Acme")
    assert question_problems("Describe the market", "Acme")
    frame = Frame("Should Acme partner or acquire over the next 3 years?", "Acme should partner rather than acquire now.",
                  [SubClaim("c", "m", 1, "%", "kill", ["E1"])], ["kill"], [Branch("b", "q", "investigative", "gap")], True)
    assert any("three" in p or "domains" in p for p in frame_problems(frame, "Acme"))
    assert confidence_level(2, True, False)[0] == "High"
    assert confidence_level(1, True, False)[0] == "Medium"
    assert confidence_level(1, False, True)[0] == "Low"
    shock = sensitivity(0.15, 0.09, "Pass", 4)
    assert shock["survives"] is True
    assert sensitivity(0.10, 0.09, "Pass", 3)["survives"] is False


def test_generic_insight_is_discarded():
    baseline = "The firm is growing, so it should keep investing."
    kept, discarded = keep_insights([
        {"finding": baseline, "mechanism": "m", "so_what": "s", "why_now": "w", "change_my_mind": "c",
         "comparator": "Rival", "difference": "sign", "evidence_ids": ["E1"], "confidence": "High"},
        {"finding": "Margin gap versus Rival is -9 points.", "mechanism": "m", "so_what": "s", "why_now": "w",
         "change_my_mind": "c", "comparator": "Rival", "difference": "sign", "evidence_ids": ["E1"], "confidence": "High"},
    ], baseline)
    assert len(kept) == 1 and discarded
