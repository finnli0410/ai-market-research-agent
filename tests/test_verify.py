"""The verification gate blocks a report when a citation or a recomputed number fails."""
from ai_strategy_analyst.context import ComputedNumber, Context, Evidence, RunConfig, Source
from ai_strategy_analyst.gather.read import fixture_fetcher
from ai_strategy_analyst.gather.quotecheck import quote_in_text
from ai_strategy_analyst.reasoning.verify import verify


def _ctx() -> Context:
    ctx = Context(config=RunConfig("Acme", "widgets", "Spain", demo=True), demo=True)
    ctx.sources = {"S1": Source("S1", "note", "fixture://note", "Revenue was 10 in 2024. Margin was 5 percent.")}
    ctx.pages = {"fixture://note": ctx.sources["S1"].text}
    ctx.evidence = [
        Evidence("E1", "Revenue was 10", "Revenue was 10 in 2024.", "S1", 10, "units", 2024),
        Evidence("E2", "Margin was 5", "Margin was 5 percent.", "S1", 5, "percent", 2024),
        Evidence("E3", "background", "Revenue was 10 in 2024.", "S1", background=True),
    ]
    ctx.computed = [ComputedNumber("N1", "identity", 10, "units", "identity", {"id": "E1"}, ["E1"], "E1")]
    ctx.notes["fetcher"] = fixture_fetcher(ctx.pages)
    ctx.notes["drivers"] = {"chain": [{"evidence_ids": ["E1", "E2"], "critical": True}]}
    ctx.partial = True
    return ctx


def test_matching_quote_passes():
    flags = verify(_ctx())
    assert not any(f.severity == "error" for f in flags)
    assert any(row.check == "second_pass" and row.load_bearing for row in _ctx_ledger())


def _ctx_ledger():
    ctx = _ctx()
    verify(ctx)
    return ctx.ledger


def test_missing_quote_is_a_hallucinated_citation():
    ctx = _ctx()
    ctx.evidence[0].quote = "This sentence was never on the page."
    flags = verify(ctx)
    assert any(f.code == "P15" and "E1" in f.message for f in flags)


def test_dead_url_blocks():
    ctx = _ctx()
    ctx.notes["fetcher"] = lambda url: __import__("ai_strategy_analyst.context", fromlist=["FetchResult"]).FetchResult(404, url, url, "", "missing")
    flags = verify(ctx)
    assert any(f.code == "P15" for f in flags)


def test_unrelated_redirect_blocks():
    from ai_strategy_analyst.context import FetchResult

    def fetch(url):
        return FetchResult(200, url, "https://elsewhere.example/other", "Revenue was 10 in 2024. Margin was 5 percent.")

    ctx = _ctx()
    ctx.notes["fetcher"] = fetch
    flags = verify(ctx)
    assert any("unrelated" in f.message for f in flags)


def test_number_rederivation_blocks():
    ctx = _ctx()
    ctx.computed[0].value = 99
    flags = verify(ctx)
    assert any(f.code == "R8" and "N1" in f.message or "identity" in f.message for f in flags)


def test_background_is_skipped():
    ctx = _ctx()
    verify(ctx)
    skipped = [row for row in ctx.ledger if row.claim_id == "E3"]
    assert skipped and all(row.result == "skip" for row in skipped)


def test_quote_normalises_whitespace():
    assert quote_in_text("Revenue   was 10", "Revenue was 10 in 2024.")
