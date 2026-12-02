"""Pitfall checks P1–P23."""
from ai_strategy_analyst.context import Conclusion, Context, Flag, Result, RunConfig
from ai_strategy_analyst.lint.pitfalls import check_context, scan_prose, summarise
from ai_strategy_analyst.reasoning.tensions import detect_tensions


def _ctx() -> Context:
    ctx = Context(config=RunConfig(company="Acme", market="widgets", geography="Spain"))
    ctx.conventions = ["a convention"]
    ctx.assumptions = ["an assumption"]
    ctx.unverified = ["a gap"]
    ctx.notes["ai_footer"] = "Machine-extracted. Needs human judgement."
    return ctx


def test_p1_company_level_vrio():
    ctx = _ctx()
    ctx.results["capabilities"] = Result(
        "capabilities", "M6", {"capabilities": [{
            "name": "the firm", "valid_level": False, "level": "company", "as_of": "", "vs": [],
        }]}, "so what", [], None, "sector", "company", "why")
    ctx.completed = ["capabilities"]
    ctx.partial = True
    flags = check_context(ctx)
    assert any(f.code == "P1" and f.severity == "error" for f in flags)


def test_p14_and_p22_scan_prose():
    flags = scan_prose("Acme is the leader in widgets.", ["Rival"])
    assert any(f.code == "P14" for f in flags)
    ok = scan_prose("The revenue CAGR ratio versus Rival is 2.10, and the gap is widening.", ["Rival"])
    assert not any(f.code == "P14" for f in ok)
    bare = scan_prose("Most acquisitions fail, at 70%, according to common knowledge.", [])
    assert any(f.code == "P22" for f in bare)
    ranged = scan_prose(
        "The sources disagree on the acquisition failure rate, with a range from above 50% to around 75% [E001].",
        [],
    )
    assert not any(f.code == "P22" for f in ranged)


def test_p18_term_misuse():
    flags = scan_prose("We formed an alliance with non-competitors in the channel.", [])
    assert any(f.code == "P18" for f in flags)


def test_p24_blocks_fixture_text_and_empty_citations():
    from ai_strategy_analyst.lint.pitfalls import fixture_leak_flags
    leaked = fixture_leak_flags("BytePlus should Partner for distribution in Hong Kong.", demo=False)
    assert any(f.code == "P24" and f.severity == "error" for f in leaked)
    empty = fixture_leak_flags("The claim is unsupported. [][][]", demo=True)
    assert any("Empty citation" in f.message for f in empty)
    assert fixture_leak_flags("Partner for distribution is the shortlist.", demo=True) == [] or all(
        "Empty citation" not in f.message for f in fixture_leak_flags("Partner for distribution is the shortlist.", demo=True)
    )


def test_summarise_covers_p1_through_p23():
    rows = summarise([Flag("P4", "warn", "csr", "stated only")])
    assert [r["code"] for r in rows] == [f"P{i}" for i in range(1, 25)]
    assert next(r for r in rows if r["code"] == "P4")["status"] == "warn"
    assert next(r for r in rows if r["code"] == "P1")["status"] == "pass"


def test_tension_rules_fire_on_result_fields():
    results = {
        "capabilities": Result("capabilities", "", {"capabilities": [
            {"name": "know-how", "tag": "distinctive", "implication": "sustained competitive advantage", "evidence_ids": ["E1"]},
            {"name": "distribution reach", "tag": "threshold", "implication": "competitive parity", "evidence_ids": ["E2"]},
        ]}, "", []),
        "industry": Result("industry", "", {"forces": [
            {"force": "substitutes", "label": "very strong", "evidence_ids": ["E3"]},
            {"force": "new_entrants", "label": "weak", "evidence_ids": ["E4"]},
        ], "ksf": [{"force": "buyer_power", "ksf": ["distribution"], "evidence_ids": ["E5"]}]}, "", []),
        "corporate": Result("corporate", "", {"allocation_gap": {
            "metric": "r_and_d_pct", "stated": 12, "actual": 9, "difference": 3, "evidence_ids": ["E6", "E7"],
        }}, "", []),
        "csr": Result("csr", "", {"claims": []}, "", []),
        "saf": Result("saf", "", {"options": [
            {"name": "buy", "suitability": "Pass", "acceptability": "Pass", "feasibility": "Fail",
             "evidence_ids": ["E8"], "inorganic": True, "explores": True, "exploits": False, "scarce_resource": "staff"},
            {"name": "defend", "suitability": "Pass", "acceptability": "Pass", "feasibility": "Pass",
             "evidence_ids": ["E9"], "inorganic": False, "explores": False, "exploits": True, "scarce_resource": "staff"},
        ]}, "", []),
        "change": Result("change", "", {"features": [{"feature": "capability", "rating": "low"}]}, "", []),
        "positioning": Result("positioning", "", {"generic_strategy": {"choice": "cost leadership"}}, "", []),
        "benchmark": Result("benchmark", "", {"metrics": [
            {"metric": "operating_margin", "gap_vs_best": -9, "evidence_ids": ["E10"]},
        ]}, "", []),
    }
    codes = {t["code"] for t in detect_tensions(results, {})}
    assert {"strength_vs_structure", "ksf_vs_capabilities", "stated_vs_actual", "option_vs_capability",
            "exploit_vs_explore", "positioning_vs_economics", "growth_vs_integration"} <= codes


def test_conclusion_needs_a_number_a_verb_and_a_mechanism():
    from ai_strategy_analyst.reasoning.conclude import validate_conclusion
    bad = Conclusion("Maybe.", "It depends.", "Unclear.", "Think about it.", "Low", "nothing", "", [])
    problems = validate_conclusion(bad)
    assert "no number" in problems and "no decision verb" in problems and "no mechanism" in problems
