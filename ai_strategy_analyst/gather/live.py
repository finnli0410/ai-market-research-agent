"""Live gather. Used only when --demo is off and an API key is set.

The model proposes evidence and an extracted bundle. Code drops any quote that is
not in the fetched page, then the same score functions used by the demo take over.
"""
from __future__ import annotations

from ..context import Evidence, RunConfig, Source
import os

from ..gather.queries import build_queries
from ..gather.quotecheck import quote_in_text
from ..gather.search import read, search_broad
from ..glossary.terms import prompt_block
from ..llm import LLMNotConfigured, configured, get_backend

MIN_SOURCES = 12

SYSTEM = """You are extracting evidence for a strategy analysis. Return JSON with keys evidence, extracted, extras.
Every quote must be a verbatim substring of one numbered source. Every number needs a unit, a year and a source id.
Do not invent figures. If a field is not in the sources, use an empty list or the string "insufficient evidence".
Mark background context with background true. Scope is company, sector, or generic. Level is corporate, business, functional, or network.
"""


def source_target() -> int:
    raw = os.getenv("STRATEGY_MIN_SOURCES", str(MIN_SOURCES))
    try:
        return max(1, int(raw))
    except ValueError:
        return MIN_SOURCES


def live_payload(config: RunConfig, searcher=None, reader=None) -> dict:
    searcher = search_broad if searcher is None else searcher
    reader = read if reader is None else reader
    if not configured():
        raise LLMNotConfigured("Set STRATEGY_LLM_API_KEY or RESEARCH_LLM_API_KEY, or pass --demo.")
    target = source_target()
    sources: list[Source] = []
    seen = set()
    for query in build_queries(config):
        if len(sources) >= target:
            break
        for hit in searcher(query, limit=4):
            if hit.url in seen:
                continue
            seen.add(hit.url)
            text = reader(hit.url)
            if not text:
                continue
            sources.append(Source(f"S{len(sources) + 1:02d}", hit.title, hit.url, text, "web"))
            if len(sources) >= target:
                break
    if not sources:
        raise RuntimeError("No readable sources found")
    warning = ""
    if len(sources) < target:
        warning = (
            f"Readable sources: {len(sources)}. Target: {target}. "
            "Warning: the source target was missed, so several modules will read insufficient evidence."
        )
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
        "source_count": len(sources),
        "source_target": target,
        "source_warning": warning,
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
