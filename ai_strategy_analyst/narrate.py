"""Prose for the report. Every sentence is built from this run's scored fields.

The offline fixture is not consulted here. If a field was not scored, the sentence
says insufficient evidence and the caller lowers confidence.
"""
from __future__ import annotations

from .context import Conclusion, Context, SubClaim

INSUFFICIENT = "insufficient evidence"


def collect_ids(obj, found: list[str] | None = None) -> list[str]:
    found = found if found is not None else []
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key == "evidence_id" or key.endswith("_evidence_id"):
                if isinstance(value, str) and value:
                    found.append(value)
            elif key == "evidence_ids" or key.endswith("_evidence_ids"):
                if isinstance(value, list):
                    found.extend(i for i in value if isinstance(i, str) and i)
            else:
                collect_ids(value, found)
    elif isinstance(obj, list):
        for item in obj:
            collect_ids(item, found)
    return found


def known_ids(ctx: Context, data: dict) -> list[str]:
    ev = ctx.evidence_map()
    out = []
    for eid in collect_ids(data):
        if eid in ev and eid not in out:
            out.append(eid)
    return out


def _fact(ctx: Context, ids: list[str]) -> str:
    ev = ctx.evidence_map()
    for eid in ids:
        item = ev.get(eid)
        if item and item.quote:
            return item.quote
    return ""


def section(key: str, data: dict, ctx: Context) -> tuple[str, str, str, str, list[str]]:
    """so-what, sector line, company line, why, evidence ids."""
    company, market, geo = ctx.config.company, ctx.config.market, ctx.config.geography
    ids = known_ids(ctx, data)
    quote = _fact(ctx, ids)
    so = _SO_WHAT[key](data, ctx)
    sector = quote if data.get("scope") == "sector" and quote else (
        f"In the {market}, this section uses {len(ids)} cited inputs from the current run."
        if ids else f"What is specific to the {market} is {INSUFFICIENT}."
    )
    company_line = (
        f"For {company} in {geo}, the sourced point is: {quote}"
        if quote else f"What is specific to {company} in {geo} is {INSUFFICIENT}."
    )
    why = "The sentence is taken from this run's scored fields and cited quotes."
    return so, sector, company_line, why, ids


def _purpose(data: dict, ctx: Context) -> str:
    line = (data.get("strategy_line") or "").strip()
    if not line or line == INSUFFICIENT or data.get("status") == INSUFFICIENT:
        return f"Purpose is {INSUFFICIENT}."
    return line


def _pestel(data: dict, ctx: Context) -> str:
    kept = data.get("pivotal") or []
    if not kept:
        return f"Pivotal variables are {INSUFFICIENT}."
    names = ", ".join(row["name"] for row in kept[:6])
    return f"The pivotal variables in this run, ranked by impact × uncertainty, are {names}."


def _scenarios(data: dict, ctx: Context) -> str:
    robust = data.get("robust") or []
    contingent = [c.get("option") for c in (data.get("contingent") or []) if c.get("option")]
    if not data.get("scenarios"):
        return f"Scenarios are {INSUFFICIENT}."
    return (
        f"Forecast type is {data.get('forecast') or INSUFFICIENT}. "
        f"Robust in this run: {', '.join(robust) or INSUFFICIENT}. "
        f"Contingent: {', '.join(contingent) or INSUFFICIENT}."
    )


def _industry(data: dict, ctx: Context) -> str:
    label = data.get("attractiveness_label") or INSUFFICIENT
    groups = [g.get("name") for g in (data.get("groups") or []) if g.get("name")]
    ksf = data.get("ksf") or []
    group_line = ", ".join(groups) if groups else INSUFFICIENT
    ksf_line = ", ".join(row["force"] for row in ksf) if ksf else INSUFFICIENT
    return (
        f"This industry is {label} on the forces scored in this run. "
        f"Strong-force responses to master: {ksf_line}. Groups named in this run: {group_line}."
    )


def _stakeholders(data: dict, ctx: Context) -> str:
    people = data.get("stakeholders") or []
    if not people:
        return f"The stakeholder map is {INSUFFICIENT}. Stance: {data.get('stance') or INSUFFICIENT}."
    top = ", ".join(data.get("top3") or [p["name"] for p in people[:3]])
    return f"Manage {top} first. Stance matched in this run: {data.get('stance') or INSUFFICIENT}."


def _capabilities(data: dict, ctx: Context) -> str:
    caps = [c for c in (data.get("capabilities") or []) if c.get("status") != INSUFFICIENT and c.get("tag")]
    if not caps:
        return f"Capabilities are {INSUFFICIENT}."
    distinctive = [c["name"] for c in caps if c.get("tag") == "distinctive"]
    others = [f"{c['name']} ({c.get('tag')})" for c in caps if c.get("tag") != "distinctive"]
    lead = ", ".join(distinctive) if distinctive else INSUFFICIENT
    rest = ", ".join(others) if others else INSUFFICIENT
    return f"Distinctive capabilities in this run: {lead}. Other tagged capabilities: {rest}."


def _positioning(data: dict, ctx: Context) -> str:
    choice = (data.get("generic_strategy") or {}).get("choice") or INSUFFICIENT
    sbus = [s.get("name") for s in (data.get("sbus") or []) if s.get("name")]
    sbu_line = ", ".join(sbus) if sbus else INSUFFICIENT
    return f"Generic strategy scored for this run: {choice}. SBUs: {sbu_line}."


def _corporate(data: dict, ctx: Context) -> str:
    dev = (data.get("development") or {}).get("recommendation") or INSUFFICIENT
    quads = [f"{row.get('sbu')} is a {row.get('quadrant')}" for row in (data.get("portfolio") or [])]
    port = "; ".join(quads) if quads else INSUFFICIENT
    gap = data.get("allocation_gap")
    gap_line = (
        f" Stated {gap['metric']} is {gap['stated']} and actual is {gap['actual']}."
        if gap else ""
    )
    return f"Development method scored in this run: {dev}. Portfolio: {port}.{gap_line}"


def _process(data: dict, ctx: Context) -> str:
    fit = (data.get("environment_fit") or "").strip()
    moves = data.get("moves") or []
    if not fit and not moves:
        return f"The strategy process is {INSUFFICIENT}."
    kinds = ", ".join(f"{m.get('name')} ({m.get('kind')})" for m in moves) or INSUFFICIENT
    return fit or f"Moves classified in this run: {kinds}. Style: {data.get('style') or INSUFFICIENT}."


def _gap(data: dict, ctx: Context) -> str:
    metrics = data.get("metrics") or []
    if not metrics:
        return f"The performance gap is {INSUFFICIENT}."
    bits = []
    for row in metrics:
        peer = row.get("vs_peer")
        if peer:
            bits.append(f"{row['metric']} gap versus the peer is {peer['gap']} {row.get('unit', '')}".strip())
        elif row.get("vs_past"):
            bits.append(f"{row['metric']} gap versus the company's past is {row['vs_past']['gap']}")
    if not bits:
        return f"The performance gap is {INSUFFICIENT}."
    return "The gaps computed in this run: " + "; ".join(bits) + "."


def _options(data: dict, ctx: Context) -> str:
    opts = data.get("options") or []
    if not opts:
        return f"Options are {INSUFFICIENT}. None were built from this run's results."
    names = ", ".join(o["name"] for o in opts)
    return f"{len(opts)} options were built from this run's upstream results: {names}."


def _saf(data: dict, ctx: Context) -> str:
    opts = data.get("options") or []
    if not opts:
        return f"Suitability, acceptability and feasibility are {INSUFFICIENT}. No option was scored."
    bits = [f"{o['name']} is {o['suitability']} / {o['acceptability']} / {o['feasibility']}" for o in opts]
    short = data.get("shortlist") or []
    tail = f" Shortlist: {', '.join(short)}." if short else " No option cleared the three tests."
    return " ".join(bits) + "." + tail + " Scores are not averaged."


def _csr(data: dict, ctx: Context) -> str:
    claims = data.get("claims") or []
    if not claims:
        return f"CSR evidence is {INSUFFICIENT}."
    bits = [f"{c['claim']} is {c.get('status')} (trend {c.get('trend')})" for c in claims]
    return "CSR claims in this run: " + "; ".join(bits) + ". The tool does not judge the motive."


def _change(data: dict, ctx: Context) -> str:
    style = data.get("style") or INSUFFICIENT
    if style == INSUFFICIENT or data.get("status") == INSUFFICIENT:
        return f"The change style is {INSUFFICIENT}."
    return (
        f"Change style scored in this run: {style}. Type: {data.get('change_type') or INSUFFICIENT}. "
        f"Quick win: {data.get('quick_win') or INSUFFICIENT}."
    )


def _practice(data: dict, ctx: Context) -> str:
    selling = (data.get("issue_selling") or "").strip()
    actors = data.get("actors") or []
    if not selling and not actors:
        return f"Strategy practice is {INSUFFICIENT}. The tool is not the decision-maker."
    who = ", ".join(a.get("actor", "") for a in actors) or INSUFFICIENT
    return selling or f"Actors evidenced in this run: {who}. The tool is not the decision-maker."


def _benchmark(data: dict, ctx: Context) -> str:
    usable = [m for m in (data.get("metrics") or []) if not m.get("insufficient")]
    if not usable:
        return f"Rival ratios are {INSUFFICIENT}."
    bits = []
    for table in usable:
        if table.get("gap_vs_best") is None:
            continue
        bits.append(
            f"{table['metric']} gap versus {table.get('best_entity') or 'the best rival'} is {table['gap_vs_best']}"
        )
    if not bits:
        return f"Rival ratios are {INSUFFICIENT}."
    return "Comparisons computed in this run: " + "; ".join(bits) + "."


_SO_WHAT = {
    "purpose": _purpose, "pestel": _pestel, "scenarios": _scenarios, "industry": _industry,
    "stakeholders": _stakeholders, "capabilities": _capabilities, "positioning": _positioning,
    "corporate": _corporate, "process": _process, "gap": _gap, "options": _options, "saf": _saf,
    "csr": _csr, "change": _change, "practice": _practice, "benchmark": _benchmark,
}


def thesis_from(ctx: Context) -> str:
    company, market, geo = ctx.config.company, ctx.config.market, ctx.config.geography
    saf = ctx.results.get("saf")
    industry = ctx.results.get("industry")
    label = (industry.data.get("attractiveness_label") if industry else None) or INSUFFICIENT
    short = (saf.data.get("shortlist") if saf else None) or []
    rejected = (saf.data.get("rejected") if saf else None) or []
    if short:
        alternative = rejected[0] if rejected else "deferring"
        return (
            f"{company} should pursue {short[0]} rather than {alternative} in the {market} in {geo}, "
            f"because that option ranks first on suitability, acceptability and feasibility in this run "
            f"and industry attractiveness is {label}."
        )
    return (
        f"{company} should defer a strategic move in the {market} in {geo} because there is {INSUFFICIENT} "
        f"to rank an option, and industry attractiveness is {label}."
    )


def subclaims_from(ctx: Context) -> tuple[list[SubClaim], list[str]]:
    claims: list[SubClaim] = []
    highlights = ctx.notes.get("highlights") or {}
    ids = (ctx.notes.get("payload") or {}).get("ids") or {}
    ev = ctx.evidence_map()
    if "company_cagr" in highlights and ids.get("growth") in ev:
        growth = ev[ids["growth"]]
        claims.append(SubClaim(
            f"{ctx.config.company} revenue CAGR computed in this run is {highlights['company_cagr']:.1%}.",
            "revenue CAGR", growth.value, growth.unit or "percent",
            "Kill the thesis if a later sourced CAGR falls below the sourced market-growth threshold.",
            [i for i in (ids.get("rev_2020"), ids.get("rev_2024"), ids.get("growth")) if i],
        ))
    if "margin_gap" in highlights:
        claims.append(SubClaim(
            f"Operating-margin gap versus {highlights.get('margin_best') or 'the best rival'} is {highlights['margin_gap']:.1f} points.",
            "margin gap versus best rival", highlights["margin_gap"], "percentage points",
            "Kill the thesis if a later sourced gap changes sign.",
            [i for i in (ids.get("margin_2024"),) if i in ev],
        ))
    caps = ctx.results.get("capabilities")
    if caps:
        for cap in caps.data.get("capabilities") or []:
            if cap.get("status") == INSUFFICIENT or not cap.get("tag"):
                continue
            claims.append(SubClaim(
                f"{cap['name']} is tagged {cap['tag']}.",
                f"VRIO tag for {cap['name']}", cap["tag"], "tag",
                "Kill the thesis if a later VRIO on this capability, against named rivals, changes the tag.",
                [i for i in (cap.get("evidence_ids") or []) if i in ev],
            ))
            break
    while len(claims) < 3:
        anchor = [ctx.evidence[0].id] if ctx.evidence else []
        claims.append(SubClaim(
            f"Accepted evidence records in this run: {len(ctx.evidence)}. Further metrics are {INSUFFICIENT}.",
            "accepted evidence records", len(ctx.evidence), "records",
            "Kill this placeholder when a sourced metric with a unit and a year replaces it.",
            anchor,
        ))
    kills = [c.kill for c in claims[:3]]
    return claims[:3], kills


def insight_card(ctx: Context, level: str) -> dict:
    highlights = ctx.notes.get("highlights") or {}
    company = ctx.config.company
    saf = ctx.results.get("saf")
    short = (saf.data.get("shortlist") if saf else None) or []
    move = short[0] if short else "defer"
    best = highlights.get("best_entity") or (ctx.config.competitors[0] if ctx.config.competitors else "no named rival")
    if "company_cagr" in highlights and highlights.get("margin_gap") is not None and highlights.get("best_entity"):
        finding = (
            f"{company} revenue CAGR in this run is {highlights['company_cagr']:.1%} and the CAGR ratio versus {best} "
            f"is {(highlights.get('growth_ratio') or 0):.2f}, while the operating-margin gap versus {best} is "
            f"{highlights['margin_gap']:.1f} points ({highlights.get('margin_trend') or INSUFFICIENT})."
        )
        mechanism = "The gap is recomputed from the sourced series in this run."
        so_what = f"{company} should {move[0].lower()}{move[1:]}." if move != "defer" else f"{company} should defer."
        why = "The two dates in the sourced series are what make the gap visible now."
        change = "Drop the insight if a later sourced gap changes sign, or if company growth falls below the sourced market growth."
        ids = (ctx.notes.get("payload") or {}).get("ids") or {}
        evidence_ids = [i for i in (ids.get("rev_2020"), ids.get("rev_2024"), ids.get("margin_2024")) if i]
        confidence = level if level in {"High", "Medium", "Low"} else "Low"
    else:
        rivals = ", ".join(ctx.config.competitors) or "no named rival"
        finding = (
            f"{company} has {len(ctx.evidence)} accepted evidence records and no sourced margin gap versus {rivals}."
        )
        mechanism = f"No sourced causal chain connects a figure to {move}."
        so_what = f"{company} should defer until a comparable series is sourced."
        why = "The current source set does not carry a dated economic comparison."
        change = "A sourced revenue series and a sourced margin for the company and one named rival."
        evidence_ids = [e.id for e in ctx.evidence[:2]]
        confidence = "Low"
    return {
        "finding": finding, "comparator": best, "mechanism": mechanism, "so_what": so_what,
        "why_now": why, "change_my_mind": change, "difference": "sign",
        "evidence_ids": evidence_ids, "confidence": confidence,
    }


def apply_conclusions(ctx: Context, level: str) -> None:
    for key, result in ctx.results.items():
        if key not in _SO_WHAT and key != "benchmark":
            continue
        ids = result.evidence_ids or known_ids(ctx, result.data)
        specific = result.so_what or INSUFFICIENT
        thin = INSUFFICIENT in specific.lower() or result.data.get("status") == INSUFFICIENT
        conf = "Low" if thin else level
        evidence = f"{len(ids)} evidence records are attached. {specific}"
        if not ids:
            evidence += " Direct citation for this sentence is insufficient evidence."
        if not any(ch.isdigit() for ch in evidence):
            evidence = f"0 scored inputs. {evidence}"
        change = (
            "A cited figure with a unit, a year and a quote that changes the scored field."
            if thin else "A later sourced figure that changes the sign or the rank of this section."
        )
        result.conclusion = Conclusion(
            answer=f"Should read {result.title} as: {specific[:220]}",
            evidence=evidence,
            implication="The decision uses this section only to the extent the citations support it.",
            action="Should defer this section." if thin else f"Should carry this finding into the recommendation for {ctx.config.company}.",
            confidence=conf,
            what_would_change=change,
            mechanism="Because the wording is filled from this section's scored fields, a missing input stays insufficient evidence.",
            evidence_ids=ids[:3],
        )


def steelman(ctx: Context) -> str:
    saf = ctx.results.get("saf")
    rejected = (saf.data.get("rejected") if saf else None) or []
    options = {o["name"]: o for o in ((saf.data.get("options") if saf else None) or [])}
    if not rejected:
        return f"No rejected option was scored. The case against the recommendation is {INSUFFICIENT}."
    name = rejected[0]
    opt = options.get(name) or {}
    return (
        f"The strongest rejected option in this run is {name}: "
        f"suitability {opt.get('suitability', INSUFFICIENT)}, "
        f"acceptability {opt.get('acceptability', INSUFFICIENT)}, "
        f"feasibility {opt.get('feasibility', INSUFFICIENT)}."
    )
