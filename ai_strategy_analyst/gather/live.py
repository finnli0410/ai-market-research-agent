"""Live gather. Used only when --demo is off and an API key is set.

The model proposes evidence and an extracted bundle. Code drops any quote that is
not in the fetched page, then the same score functions used by the demo take over.
"""
from __future__ import annotations

from ..context import Evidence, RunConfig, Source
from ..gather.quotecheck import quote_in_text
from ..gather.search import read, search
from ..glossary.terms import prompt_block
from ..llm import LLMNotConfigured, configured, get_backend

QUERIES = (
    "{company} {market} {geo} revenue",
    "{company} competitors {market}",
    "{company} capex R&D",
    "{company} sustainability report materiality",
    "{company} {geo} regulation",
)

SYSTEM = """You are extracting evidence for a strategy analysis. Return JSON with keys evidence, extracted, extras.
Every quote must be a verbatim substring of one numbered source. Every number needs a unit, a year and a source id.
Do not invent figures. If a field is not in the sources, use an empty list or the string "insufficient evidence".
Mark background context with background true. Scope is company, sector, or generic. Level is corporate, business, functional, or network.
"""


def live_payload(config: RunConfig, searcher=search, reader=read) -> dict:
    if not configured():
        raise LLMNotConfigured("Set STRATEGY_LLM_API_KEY or RESEARCH_LLM_API_KEY, or pass --demo.")
    sources: list[Source] = []
    seen = set()
    for template in QUERIES:
        query = template.format(company=config.company, market=config.market, geo=config.geography)
        for hit in searcher(query, limit=3):
            if hit.url in seen:
                continue
            seen.add(hit.url)
            text = reader(hit.url)
            if not text:
                continue
            sources.append(Source(f"S{len(sources) + 1:02d}", hit.title, hit.url, text, "web"))
    if not sources:
        raise RuntimeError("No readable sources found")
    numbered = "\n\n".join(f"[{s.id}] {s.title} ({s.url})\n{s.text[:4000]}" for s in sources)
    glossary = prompt_block("M4") + "\n" + prompt_block("M6")
    user = (
        f"Company: {config.company}\nMarket: {config.market}\nGeography: {config.geography}\n"
        f"SBUs: {config.sbus}\nCompetitors: {config.competitors}\nQuestion: {config.question or ''}\n\n"
        f"{glossary}\n\nSources:\n{numbered}"
    )
    raw = get_backend().chat_json(SYSTEM, user)
    by_id = {s.id: s for s in sources}
    evidence = accept_evidence(raw.get("evidence") or [], by_id)
    return {
        "sources": by_id,
        "evidence": evidence,
        "extracted": raw.get("extracted") or {},
        "extras": raw.get("extras") or {},
    }


def accept_evidence(rows: list[dict], sources: dict[str, Source]) -> list[Evidence]:
    """Drop a row whose quote is not in the source. That row never becomes a citation."""
    kept = []
    for raw in rows:
        source = sources.get(raw.get("source_id", ""))
        if source is None or not quote_in_text(raw.get("quote", ""), source.text):
            continue
        kept.append(Evidence(
            id=raw.get("id") or f"E{len(kept) + 1:03d}",
            claim=raw.get("claim") or raw.get("quote", ""),
            quote=raw["quote"],
            source_id=source.id,
            value=raw.get("value"),
            unit=raw.get("unit") or "",
            year=raw.get("year"),
            scope=raw.get("scope") or "company",
            level=raw.get("level") or "business",
            metric=raw.get("metric") or "",
            entity=raw.get("entity") or "",
            as_of=raw.get("as_of") or "",
            background=bool(raw.get("background")),
        ))
    return kept
