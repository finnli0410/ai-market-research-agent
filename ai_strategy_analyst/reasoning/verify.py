"""R8. Verification gate. Citation and quote failures block the report."""
from __future__ import annotations

from ..context import CheckRecord, Context, FetchResult, Flag
from ..gather.quotecheck import numbers_match, quote_in_text, recompute
from ..gather.read import redirected_unrelated
from ..textutil import norm_ws


def llm_challenge(item, sources: list) -> dict:
    """Independent prompt. It sees the claim and the cited sources, nothing else."""
    from ..llm import get_backend, parse_json
    packet = "\n\n".join(f"[{s.id}] {s.title}\n{s.text[:3000]}" for s in sources)
    raw = get_backend().chat_text(
        "You are checking one claim. You can see only the claim and the sources below. "
        "Argue where the claim is wrong or incomplete. Reply as JSON with keys "
        "disagreement (true or false) and note (one sentence). "
        "If you cannot find a deficiency in these sources, set disagreement to false.",
        f"Claim: {item.claim}\nQuote: {item.quote}\n\nSources:\n{packet}",
    )
    parsed = parse_json(raw)
    return {"disagreement": bool(parsed.get("disagreement")), "note": str(parsed.get("note") or "")}


def second_pass(claim: str, evidence_items: list, latest_year: int | None) -> dict:
    """Deterministic challenger used when no model is configured (demo and offline runs).

    A live run with an API key uses llm_challenge instead, which is a separate prompt
    that sees only the claim and its sources.
    """
    issues = []
    sources = {e.source_id for e in evidence_items}
    if len(sources) < 2:
        issues.append("only one independent source is cited")
    years = [e.year for e in evidence_items if e.year]
    if latest_year and years and max(years) < latest_year - 2:
        issues.append("the newest cite is more than two years behind the latest annual report")
    if not any(ch.isdigit() for ch in claim):
        issues.append("the claim states no figure a reviewer can recompute")
    if issues:
        return {"disagreement": True, "note": "; ".join(issues)}
    return {
        "disagreement": False,
        "note": "No deficiency shows up in the cited sources. The claim is only as strong as those sources.",
    }


def _fetch(ctx: Context, url: str) -> FetchResult:
    fetcher = ctx.notes.get("fetcher")
    if fetcher is None:
        from ..gather.read import http_fetch
        return http_fetch(url)
    return fetcher(url)


def load_bearing_ids(ctx: Context, limit: int = 8) -> list[str]:
    weights: dict[str, int] = {}
    chain = (ctx.notes.get("drivers") or {}).get("chain") or []
    for link in chain:
        for eid in link.get("evidence_ids") or []:
            weights[eid] = weights.get(eid, 0) + 2
    saf = ctx.results.get("saf")
    if saf:
        for opt in saf.data.get("options", []):
            if opt["name"] in set(saf.data.get("shortlist") or []):
                for eid in opt.get("evidence_ids") or []:
                    weights[eid] = weights.get(eid, 0) + 2
    ranked = sorted(weights, key=lambda k: (-weights[k], k))
    # Prefer non-background evidence.
    chosen = []
    ev = ctx.evidence_map()
    for eid in ranked:
        item = ev.get(eid)
        if item is None or item.background:
            continue
        chosen.append(eid)
        if len(chosen) >= limit:
            break
    if len(chosen) < 5:
        for item in ctx.evidence:
            if item.background or item.id in chosen:
                continue
            chosen.append(item.id)
            if len(chosen) >= 5:
                break
    return chosen[:limit]


def verify(ctx: Context) -> list[Flag]:
    """Run the gate. Citation and quote failures become P15 errors."""
    flags: list[Flag] = []
    ev = ctx.evidence_map()
    bearing = set(load_bearing_ids(ctx))
    latest = None
    for item in ctx.evidence:
        if item.year and (latest is None or item.year > latest):
            latest = item.year
    checked_sources: dict[str, FetchResult] = {}

    def fetch_source(source_id: str) -> FetchResult:
        if source_id not in checked_sources:
            source = ctx.sources[source_id]
            checked_sources[source_id] = _fetch(ctx, source.url)
        return checked_sources[source_id]

    for item in ctx.evidence:
        if item.background:
            ctx.ledger.append(CheckRecord(item.id, "citation", "skip", "background context", item.source_id, False))
            ctx.ledger.append(CheckRecord(item.id, "quote", "skip", "background context", item.source_id, False))
            continue
        source = ctx.sources.get(item.source_id)
        is_bearing = item.id in bearing
        if source is None:
            flags.append(Flag("P15", "error", "verify", f"{item.id} cites a missing source."))
            ctx.ledger.append(CheckRecord(item.id, "citation", "fail", "source id missing", item.source_id, is_bearing))
            continue
        fetched = fetch_source(item.source_id)
        dead = fetched.status != 200 or bool(fetched.error)
        unrelated = redirected_unrelated(fetched)
        if dead or unrelated:
            detail = fetched.error or f"HTTP {fetched.status}"
            if unrelated:
                detail = f"redirected to unrelated host {fetched.final_url}"
            flags.append(Flag(
                "P15", "error", "verify",
                f"Citation failed for claim {item.id} ({item.claim[:80]}) at {source.url}: {detail}",
            ))
            ctx.ledger.append(CheckRecord(item.id, "citation", "fail", detail, item.source_id, is_bearing))
            ctx.ledger.append(CheckRecord(item.id, "quote", "skip", "citation failed first", item.source_id, is_bearing))
            continue
        ctx.ledger.append(CheckRecord(
            item.id, "citation", "pass", f"HTTP {fetched.status}", item.source_id, is_bearing,
        ))
        if quote_in_text(item.quote, fetched.text):
            ctx.ledger.append(CheckRecord(item.id, "quote", "pass", "quote found in fetched text", item.source_id, is_bearing))
        else:
            flags.append(Flag(
                "P15", "error", "verify",
                f"Hallucinated citation: quote for {item.id} is absent from {source.url}. Claim: {item.claim[:80]}",
            ))
            ctx.ledger.append(CheckRecord(item.id, "quote", "fail", "quote absent from fetched text", item.source_id, is_bearing))

    for number in ctx.computed:
        try:
            derived = recompute(number, ev)
            ok = numbers_match(number.value, derived)
            detail = f"reported {number.value} derived {derived}"
        except (KeyError, ValueError, ZeroDivisionError) as exc:
            ok = False
            detail = str(exc)
        ctx.ledger.append(CheckRecord(
            number.claim_id or number.id, "number", "pass" if ok else "fail", detail, "", False,
        ))
        if not ok:
            flags.append(Flag(
                "R8", "error", "verify",
                f"Number re-derivation failed for {number.label}: {detail}",
            ))

    chain = (ctx.notes.get("drivers") or {}).get("chain") or []
    for eid in bearing:
        item = ev.get(eid)
        if item is None or item.background:
            flags.append(Flag("P16", "error", "verify", f"Load-bearing claim {eid} has no second pass."))
            continue
        items = [item]
        for link in chain:
            ids = link.get("evidence_ids") or []
            if eid in ids:
                items = [ev[i] for i in ids if i in ev]
                break
        result = second_pass(item.claim, items, latest)
        # Live runs send the claim to an independent prompt. Demo stays deterministic.
        # A test can inject notes["challenger"] to replace either path.
        challenger = ctx.notes.get("challenger")
        if challenger is None and not ctx.demo:
            from ..llm import configured
            if configured():
                challenger = llm_challenge
        if challenger:
            source_ids = {e.source_id for e in items}
            result = challenger(item, [s for s in ctx.sources.values() if s.id in source_ids])
        ctx.ledger.append(CheckRecord(
            item.id, "second_pass", "pass", result.get("note", ""), item.source_id, True,
        ))
        ctx.notes.setdefault("disagreements", [])
        if result.get("disagreement"):
            ctx.notes["disagreements"].append({"claim_id": item.id, "note": result.get("note", "")})
    if len(bearing) < 5 and not ctx.partial:
        flags.append(Flag(
            "P16", "warn", "verify",
            f"Only {len(bearing)} load-bearing claims were available. The rest of the check is insufficient evidence.",
        ))
    return flags


def citation_failures(flags: list[Flag]) -> list[Flag]:
    return [f for f in flags if f.code == "P15"]
