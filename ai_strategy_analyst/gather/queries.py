"""Search queries for a live run. They name the company, the market, the geography and each rival."""
from __future__ import annotations

from ..context import RunConfig

# Several phrasings per module. The gatherer stops adding pages once the source target is met.
MODULE_QUERIES: dict[str, tuple[str, ...]] = {
    "purpose": (
        "{company} strategy purpose mission vision {geo}",
        "{company} annual report strategy {geo}",
    ),
    "pestel": (
        "{market} {geo} regulation",
        "{market} {geo} growth outlook",
        "{company} {geo} political economic risk",
    ),
    "industry": (
        "{market} {geo} market share competitors",
        "{market} {geo} industry structure",
        "{company} market share {market} {geo}",
    ),
    "stakeholders": (
        "{company} {geo} regulator customers partners",
        "{company} {geo} government policy",
    ),
    "capabilities": (
        "{company} product capabilities {market}",
        "{company} technology platform {geo}",
    ),
    "positioning": (
        "{company} pricing positioning {market} {geo}",
        "{company} customers segments {geo}",
    ),
    "corporate": (
        "{company} capex R&D investment",
        "{company} partnerships acquisitions {geo}",
        "{company} parent company strategy",
    ),
    "csr": (
        "{company} sustainability report materiality",
        "{company} {geo} privacy security ESG",
    ),
    "gap": (
        "{company} revenue earnings {geo}",
        "{company} financial results",
    ),
}


def build_queries(config: RunConfig) -> list[str]:
    fields = {"company": config.company, "market": config.market, "geo": config.geography}
    queries = [
        "{company} {market} {geo}".format(**fields),
        "{company} {geo} revenue".format(**fields),
        "{company} {market} competitors".format(**fields),
    ]
    for templates in MODULE_QUERIES.values():
        for template in templates:
            queries.append(template.format(**fields))
    for rival in config.competitors:
        queries.append(f"{rival} {config.market} {config.geography} revenue")
        queries.append(f"{config.company} versus {rival} {config.geography}")
        queries.append(f"{rival} {config.geography} market share {config.market}")
    # Preserve order, drop duplicates.
    seen = set()
    out = []
    for query in queries:
        key = " ".join(query.split())
        if key not in seen:
            seen.add(key)
            out.append(key)
    return out
