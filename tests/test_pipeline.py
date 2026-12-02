"""End-to-end demo: every module, the reasoning section, and the lint table."""
from pathlib import Path

import pytest

from ai_strategy_analyst.cli import main
from ai_strategy_analyst.context import ReportBlocked, RunConfig
from ai_strategy_analyst.pipeline import run
from ai_strategy_analyst.render.pdf import markdown_to_pdf


def _run(**kwargs):
    cfg = RunConfig(company="Helios Instruments", market="industrial sensor software", geography="Germany", demo=True, **kwargs)
    return run(cfg)


def test_demo_report_has_every_module_reasoning_and_lint(tmp_path, monkeypatch):
    monkeypatch.setenv("STRATEGY_CACHE_DIR", str(tmp_path / "cache"))
    text, ctx = _run()
    for heading in (
        "## M1 Purpose", "## M2 PESTEL", "## M3 Scenarios", "## M4 Industry", "## M5 Stakeholders",
        "## M6 Capabilities", "## M7 Positioning", "## M8 Corporate", "## M9 Process", "## M10 Options",
        "## M11 Gap", "## M12 Suitability, acceptability, feasibility", "## M13 CSR", "## M14 Change",
        "## M15 Practice", "## Reasoning", "### Pivotal drivers", "### Causal chain", "### Benchmark",
        "### Tensions", "### Insights", "## Recommendations", "### Why we might be wrong",
        "## Verification ledger", "## Lint results", "## Needs human judgement",
    ):
        assert heading in text
    for code in (f"P{i}" for i in range(1, 24)):
        assert f"| {code} |" in text
    assert "Public authorities" in text
    assert "very strong" in text
    assert "unattractive" in text
    assert "Ally/DIY" in text
    assert "Persuasion" in text
    assert ctx.notes["confidence"]["level"] == "High"
    assert "What would change it: What would change it" not in text
    assert not any(f.severity == "error" for f in ctx.flags)


def test_capstone_profile_uses_official_timing():
    text, _ = _run(profile="capstone")
    assert "20 minutes" in text and "10 minutes" in text
    assert "Block 1 — Corporate" in text
    assert "Block 2 — Business" in text
    assert "Block 3 — CSR" in text
    assert "What is specific to the sector?" in text


def test_glossary_french_labels_keep_the_report_in_english():
    text, _ = _run(glossary_fr=True)
    assert "Cadre PESTEL" in text
    assert "Strategy analysis" in text or "Stratégie" in text


def test_user_competitor_is_not_dropped():
    text, _ = _run(competitors=["Acme Rival"])
    assert "Acme Rival" in text
    assert "insufficient evidence" in text.lower() or "Kept with insufficient evidence" in text


def test_bad_question_blocks_the_report():
    with pytest.raises(ReportBlocked) as caught:
        _run(question="Describe the market")
    assert "P17" in str(caught.value)


def test_tampered_quote_blocks(monkeypatch, tmp_path):
    monkeypatch.setenv("STRATEGY_CACHE_DIR", str(tmp_path / "cache"))
    _, ctx = _run()
    ctx.evidence[0].quote = "This quote was never fetched."
    ctx.ledger.clear()
    from ai_strategy_analyst.reasoning.verify import verify
    flags = verify(ctx)
    assert any(f.code == "P15" for f in flags)


def test_cli_writes_markdown_and_pdf(tmp_path, monkeypatch):
    monkeypatch.setenv("STRATEGY_CACHE_DIR", str(tmp_path / "cache"))
    out = tmp_path / "report.md"
    code = main(["run", "--company", "Helios", "--market", "tools", "--geo", "France", "--demo", "--out", str(out)])
    assert code == 0
    body = out.read_text()
    assert body.startswith("# Strategy analysis")
    assert "## Lint results" in body
    pdf = tmp_path / "report.pdf"
    assert main(["run", "--company", "Helios", "--market", "tools", "--geo", "France", "--demo", "--out", str(pdf)]) == 0
    assert pdf.read_bytes().startswith(b"%PDF")
    assert markdown_to_pdf("Hello").startswith(b"%PDF")


def test_only_stops_early(tmp_path, monkeypatch):
    monkeypatch.setenv("STRATEGY_CACHE_DIR", str(tmp_path / "cache"))
    text, ctx = _run(only="purpose")
    assert "M1 Purpose" in text
    assert "M15 Practice" not in text
    assert ctx.partial


def test_resume_reloads_the_cached_run(tmp_path, monkeypatch):
    monkeypatch.setenv("STRATEGY_CACHE_DIR", str(tmp_path / "cache"))
    _run()
    text, _ = run(RunConfig(company="Helios Instruments", market="industrial sensor software", geography="Germany", demo=True, resume=True))
    assert "Helios Instruments" in text


def test_package_is_not_hardcoded_to_one_company():
    root = Path("ai_strategy_analyst")
    for path in root.rglob("*"):
        if path.suffix not in {".py", ".yaml"} or not path.is_file():
            continue
        assert "BytePlus" not in path.read_text(encoding="utf-8"), path


def test_live_sparse_extract_does_not_leak_the_fixture(monkeypatch):
    """A non-demo run with almost no evidence must not print the Helios fixture."""
    from ai_strategy_analyst.demo.fingerprints import FIXTURE_PHRASES
    from ai_strategy_analyst.gather.search import SearchHit

    page = "BytePlus announced a collaboration on generative AI cloud services in Hong Kong in 2024."
    monkeypatch.setenv("STRATEGY_LLM_API_KEY", "test")
    monkeypatch.setenv("STRATEGY_MIN_SOURCES", "4")

    def searcher(query, limit=4):
        return [SearchHit("BytePlus note", "https://example.test/byteplus", "fake")]

    def reader(url, timeout=15):
        return page

    def chat_json(system, user, timeout=120):
        return {"evidence": [{
            "id": "E001", "source_id": "S01", "quote": "BytePlus announced a collaboration",
            "claim": "BytePlus announced a collaboration on generative AI in Hong Kong.",
            "value": None, "year": 2024, "unit": "", "scope": "company", "level": "business",
        }], "extracted": {}, "extras": {}}

    monkeypatch.setattr("ai_strategy_analyst.gather.live.search_broad", searcher)
    monkeypatch.setattr("ai_strategy_analyst.gather.live.read", reader)
    monkeypatch.setattr("ai_strategy_analyst.llm.OpenAICompatibleBackend.chat_json", lambda self, s, u, timeout=120: chat_json(s, u, timeout))
    monkeypatch.setattr(
        "ai_strategy_analyst.llm.OpenAICompatibleBackend.chat_text",
        lambda self, s, u, timeout=120: '{"disagreement": false, "note": "No deficiency in the cited source."}',
    )
    text, ctx = run(RunConfig(
        company="BytePlus", market="enterprise AI cloud", geography="Hong Kong",
        competitors=["AWS", "Google Cloud"], demo=False,
    ))
    lowered = text.lower()
    for phrase in FIXTURE_PHRASES:
        assert phrase.lower() not in lowered, phrase
    assert "insufficient evidence" in lowered
    assert "[]" not in text
    assert ctx.notes["confidence"]["level"] == "Low"
    assert not any(f.code == "P24" and f.severity == "error" for f in ctx.flags)


def test_missing_key_does_not_silently_demo(capsys, monkeypatch):
    monkeypatch.delenv("STRATEGY_LLM_API_KEY", raising=False)
    monkeypatch.delenv("RESEARCH_LLM_API_KEY", raising=False)
    code = main(["run", "--company", "Acme", "--market", "widgets", "--geo", "Spain"])
    assert code == 2
    assert "demo" in capsys.readouterr().err.lower()
