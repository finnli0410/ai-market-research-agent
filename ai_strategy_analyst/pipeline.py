"""Run the modules and the reasoning engine in dependency order."""
from __future__ import annotations

import json
from pathlib import Path

from .conventions import CONVENTIONS
from .context import (
    ComputedNumber, Conclusion, Context, Frame, ReportBlocked, Result, RunConfig, SubClaim,
)
from .demo.fixture import build_fixture
from .gather.quotecheck import recompute
from .gather.read import fixture_fetcher, http_fetch
from .lint.grid import grid_flags
from .lint.pitfalls import check_context, fixture_leak_flags, scan_prose
from . import narrate
from .modules.capabilities import score_capabilities
from .modules.change import score_change
from .modules.corporate import score_corporate
from .modules.csr import score_csr
from .modules.gap import score_gap
from .modules.industry import score_industry
from .modules.options import score_options
from .modules.pestel import score_pestel
from .modules.positioning import score_positioning
from .modules.practice import score_practice
from .modules.process import score_process
from .modules.purpose import score_purpose
from .modules.saf import score_saf
from .modules.scenarios import score_scenarios
from .modules.stakeholders import score_stakeholders
from .reasoning.benchmark import build_benchmark
from .reasoning.drivers import score_drivers
from .reasoning.frame import default_tree, propose_question, question_problems
from .reasoning.insights import keep_insights
from .reasoning.redteam import confidence_level, independent_sources, pre_mortem, saf_tie, sensitivity
from .reasoning.tensions import detect_tensions, resolve_tension
from .reasoning.verify import verify
from .render.markdown import render_report

AI_FOOTER = (
    "Machine-extracted: evidence quotes, factor lists, stakeholder maps, and stated claims. "
    "Scored by deterministic code: force scores, VRIO implications, ratios, S/A/F ranks, "
    "driver selection, tensions, and the confidence level. "
    "Needs human judgement: whether each advantage is sustainable, execution quality, "
    "whether a CSR gap is ambition-outpacing-delivery or deliberate greenwashing, "
    "and any recommendation whose confidence is Low."
)

STAGE_ORDER = (
    "frame", "purpose", "pestel", "scenarios", "industry", "stakeholders", "capabilities",
    "positioning", "corporate", "process", "gap", "csr", "options", "saf", "change", "practice",
    "drivers", "benchmark", "tensions", "insights", "redteam", "conclude",
)

ALIASES = {
    "m1": "purpose", "m2": "pestel", "m3": "scenarios", "m4": "industry", "m5": "stakeholders",
    "m6": "capabilities", "m7": "positioning", "m8": "corporate", "m9": "process", "m10": "options",
    "m11": "gap", "m12": "saf", "m13": "csr", "m14": "change", "m15": "practice",
    "r1": "frame", "r2": "drivers", "r3": "benchmark", "r4": "tensions", "r5": "insights",
    "r6": "redteam", "r7": "conclude",
}

TENSION_PRIORITY = {
    "strength_vs_structure": 0,
    "ksf_vs_capabilities": 1,
    "option_vs_capability": 2,
    "exploit_vs_explore": 3,
    "stated_vs_actual": 4,
    "positioning_vs_economics": 5,
    "growth_vs_integration": 6,
}


def cache_path(config: RunConfig) -> Path:
    root = Path(__import__("os").getenv("STRATEGY_CACHE_DIR", ".cache/ai-strategy-analyst")) / "runs"
    root.mkdir(parents=True, exist_ok=True)
    slug = f"{config.company}-{config.market}-{config.geography}-{config.profile}"
    safe = "".join(ch if ch.isalnum() else "-" for ch in slug.lower())[:80]
    return root / f"{safe}.json"


def _stop_at(only: str | None) -> str | None:
    if not only:
        return None
    key = only.strip().lower()
    return ALIASES.get(key, key)


def _wanted(stage: str, stop: str | None) -> bool:
    if stop is None:
        return True
    if stop not in STAGE_ORDER:
        raise ValueError(f"Unknown --only stage '{stop}'. Known: {', '.join(STAGE_ORDER)}")
    return STAGE_ORDER.index(stage) <= STAGE_ORDER.index(stop)


def _add_num(ctx: Context, nid: str, label: str, unit: str, op: str, inputs: dict, evidence_ids: list[str]) -> float:
    item = ComputedNumber(nid, label, 0.0, unit, op, inputs, evidence_ids, nid)
    item.value = recompute(item, ctx.evidence_map())
    ctx.computed.append(item)
    return item.value


def _normalise_payload(raw: dict, config: RunConfig) -> dict:
    return {
        "benchmark_rows": raw.get("benchmark_rows") or [],
        "peers": list(raw.get("peers") or []) or list(config.competitors),
        "chain": raw.get("chain") or [],
        "options": raw.get("options") or {},
        "saf": raw.get("saf") or {},
        "scale_score": raw.get("scale_score"),
        "disconfirming": raw.get("disconfirming") or [],
        "ids": raw.get("ids") or {},
        "sbu_proposed": raw.get("sbu_proposed", False),
        "excluded_peer": raw.get("excluded_peer", ""),
    }


def _try_score(fn, extracted, evidence):
    try:
        return fn(extracted or {}, evidence)
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return {"status": "insufficient evidence"}


def _install(ctx: Context, key: str, title: str, data: dict) -> None:
    so_what, sector, company_line, why, evidence_ids = narrate.section(key, data, ctx)
    ctx.results[key] = _result(key, title, data, so_what, evidence_ids, sector, company_line, why)
    ctx.completed.append(key)


def _chain_from_pivotal(pivotal: list[dict]) -> list[dict]:
    links = []
    for row in pivotal:
        links.append({
            "driver": row.get("name") or "unnamed driver",
            "status": "assumed", "critical": False,
            "mechanism": "insufficient evidence", "effect": "insufficient evidence",
            "economic_quantity": "margin", "ksf": "",
            "evidence_ids": list(row.get("evidence_ids") or []),
            "company_vs_rivals": "insufficient evidence",
        })
    return links


def _finalize_frame(ctx: Context) -> None:
    if not ctx.frame:
        return
    ctx.frame.thesis = narrate.thesis_from(ctx)
    claims, kills = narrate.subclaims_from(ctx)
    ctx.frame.sub_claims = claims
    ctx.frame.kill_criteria = kills


def _result(module: str, title: str, data: dict, so_what: str, evidence_ids: list[str],
            sector: str, company: str, why: str) -> Result:
    return Result(module, title, data, so_what, evidence_ids, None, sector, company, why)


def _conclusion(answer: str, evidence: str, implication: str, action: str, confidence: str,
                change: str, mechanism: str, evidence_ids: list[str]) -> Conclusion:
    return Conclusion(answer, evidence, implication, action, confidence, change, mechanism, evidence_ids)


def run(config: RunConfig) -> tuple[str, Context]:
    stop = _stop_at(config.only)
    if config.resume:
        path = cache_path(config)
        if not path.exists():
            raise FileNotFoundError(f"No cached run at {path}. Run a full analysis first.")
        ctx = Context.from_dict(json.loads(path.read_text()))
        ctx.config = config
        _attach_fetcher(ctx)
        if stop:
            ctx.partial = True
        text = render_report(ctx)
        return text, ctx

    ctx = Context(config=config, demo=config.demo, partial=stop is not None)
    ctx.conventions = list(CONVENTIONS)
    if config.demo:
        ctx.conventions.append("This run used the offline fixture. The figures are synthetic.")
    ctx.assumptions = [
        "Ratios use only rows that share a currency and a metric definition.",
        "Relative share uses the largest comparable rival in the latest year.",
        "BCG high-share and high-growth cuts are the conventions printed with the chart.",
        "A disconfirming hit is material only when it speaks to a kill criterion: growth, margin, or rarity.",
    ]
    ctx.unverified = [
        "Willingness to pay is only as good as the note that states it.",
        "A peer in another currency is named and then left out of the ratios.",
        "Culture fit of an acquisition is not a completed assessment.",
    ]
    if config.demo:
        ctx.unverified.append("Demo figures are not facts about the named company, market, or geography.")
    ctx.notes["ai_footer"] = AI_FOOTER

    if config.demo:
        payload = build_fixture(config)
        ctx.sources = payload["sources"]
        ctx.evidence = payload["evidence"]
        ctx.pages = payload["pages"]
        ctx.extracted = payload["extracted"]
        ctx.notes["payload"] = _normalise_payload(payload, config)
    else:
        from .gather.live import live_payload
        payload = live_payload(config)
        ctx.sources = payload["sources"]
        ctx.evidence = payload["evidence"]
        ctx.pages = {s.url: s.text for s in ctx.sources.values()}
        ctx.extracted = payload["extracted"]
        ctx.notes["payload"] = _normalise_payload(payload.get("extras") or {}, config)
        ctx.notes["source_warning"] = payload.get("source_warning") or ""
        if ctx.notes["source_warning"]:
            ctx.unverified.append(ctx.notes["source_warning"])
    if config.docs:
        from .gather.docs import read_documents
        for source in read_documents(config.docs):
            ctx.sources[source.id] = source
            ctx.pages[source.url] = source.text
    _attach_fetcher(ctx)
    ev = ctx.evidence_map()
    company, market, geo = config.company, config.market, config.geography

    def sector_line(text: str) -> str:
        return text

    if _wanted("frame", stop):
        question = config.question or propose_question(company, market, geo)
        ctx.frame = Frame(
            decision_question=question,
            thesis=f"The thesis for {company} stays provisional until this run's options and evidence are scored.",
            sub_claims=[],
            kill_criteria=[],
            issue_tree=default_tree(company),
            proposed=not bool(config.question),
        )
        ctx.completed.append("frame")

    extracted = ctx.extracted if isinstance(ctx.extracted, dict) else {}
    payload = ctx.notes["payload"]
    if _wanted("purpose", stop):
        data = _try_score(score_purpose, extracted.get("purpose") or {}, ev)
        _install(ctx, "purpose", "M1 Purpose", data)
    if _wanted("pestel", stop):
        data = _try_score(score_pestel, extracted.get("pestel") or {}, ev)
        _install(ctx, "pestel", "M2 PESTEL", data)
    if _wanted("scenarios", stop) and "pestel" in ctx.results:
        data = _try_score(
            lambda ext, evidence: score_scenarios(ext, evidence, ctx.results["pestel"].data.get("pivotal") or []),
            extracted.get("scenarios") or {}, ev,
        )
        _install(ctx, "scenarios", "M3 Scenarios", data)
    if _wanted("industry", stop):
        data = _try_score(score_industry, extracted.get("industry") or {}, ev)
        _install(ctx, "industry", "M4 Industry", data)
    if _wanted("stakeholders", stop):
        data = _try_score(score_stakeholders, extracted.get("stakeholders") or {}, ev)
        _install(ctx, "stakeholders", "M5 Stakeholders", data)
    if _wanted("capabilities", stop):
        data = _try_score(score_capabilities, extracted.get("capabilities") or {}, ev)
        _install(ctx, "capabilities", "M6 Capabilities", data)
    if _wanted("positioning", stop):
        data = _try_score(score_positioning, extracted.get("positioning") or {}, ev)
        _install(ctx, "positioning", "M7 Positioning", data)
        _maybe_reframe(ctx)

    if _wanted("corporate", stop):
        data = _try_score(score_corporate, extracted.get("corporate") or {}, ev)
        _install(ctx, "corporate", "M8 Corporate", data)
    if _wanted("process", stop):
        data = _try_score(score_process, extracted.get("process") or {}, ev)
        _install(ctx, "process", "M9 Process", data)
    if _wanted("gap", stop):
        data = _try_score(score_gap, extracted.get("gap") or {}, ev)
        _install(ctx, "gap", "M11 Gap", data)
    if _wanted("csr", stop):
        data = _try_score(score_csr, extracted.get("csr") or {}, ev)
        _install(ctx, "csr", "M13 CSR", data)
    if _wanted("options", stop):
        known = set(ctx.results)
        opt_src = extracted.get("options") or payload.get("options") or {}
        data = _try_score(lambda ext, _ev: score_options(ext, known), opt_src, ev)
        _install(ctx, "options", "M10 Options", data)
    if _wanted("saf", stop):
        saf_src = extracted.get("saf") or payload.get("saf") or {}
        data = _try_score(score_saf, saf_src, ev)
        _install(ctx, "saf", "M12 Suitability, acceptability, feasibility", data)
    if _wanted("change", stop):
        data = _try_score(score_change, extracted.get("change") or {}, ev)
        _install(ctx, "change", "M14 Change", data)
    if _wanted("practice", stop):
        data = _try_score(score_practice, extracted.get("practice") or {}, ev)
        _install(ctx, "practice", "M15 Practice", data)

    if _wanted("drivers", stop) and "pestel" in ctx.results:
        thesis = ctx.frame.thesis if ctx.frame else ""
        chain = list(payload.get("chain") or [])
        if not chain:
            chain = _chain_from_pivotal(ctx.results["pestel"].data.get("pivotal") or [])
        data = score_drivers(ctx.results["pestel"].data.get("pivotal") or [], chain, thesis, sensitivity_done=True)
        ctx.notes["drivers"] = data
        ctx.completed.append("drivers")
    if _wanted("benchmark", stop):
        rows = payload.get("benchmark_rows") or []
        if rows:
            bench = build_benchmark(rows, company, payload.get("peers") or list(config.competitors), (2020, 2024),
                                    ["revenue", "operating_margin", "market_share"])
        else:
            bench = {"metrics": [
                {"metric": name, "insufficient": True, "reason": "insufficient evidence"}
                for name in ("revenue", "operating_margin", "market_share")
            ], "peers": payload.get("peers") or list(config.competitors), "company": company, "years": (None, None)}
        ctx.notes["benchmark"] = bench
        _install(ctx, "benchmark", "R3 Benchmark", bench)
        ctx.completed.append("benchmark")
        _register_numbers(ctx, bench)

    if _wanted("tensions", stop):
        # R4 is scored after M12 and M14 so the detection rules that read those modules can fire.
        bundle = {k: v for k, v in ctx.results.items()}
        if "benchmark" in ctx.notes:
            bundle["benchmark"] = ctx.results.get("benchmark") or Result(
                "benchmark", "R3 Benchmark", ctx.notes["benchmark"], "", [])
            bundle["benchmark"].data = ctx.notes["benchmark"]
        found = [resolve_tension(t, ev) for t in detect_tensions(bundle, ev)]
        found.sort(key=lambda t: TENSION_PRIORITY.get(t["code"], 9))
        ctx.notes["tensions"] = found
        ctx.notes["tensions_shown"] = found[:3]
        ctx.completed.append("tensions")

    highlights = ctx.notes.get("highlights") or {}
    sens = None
    growth_id = (payload.get("ids") or {}).get("growth")
    growth_ev = ev.get(growth_id) if growth_id else None
    if highlights.get("company_cagr") is not None and growth_ev is not None and isinstance(growth_ev.value, (int, float)):
        short = (ctx.results["saf"].data.get("shortlist") if ctx.results.get("saf") else []) or []
        feas = "Pass" if short else "Fail"
        scale = payload.get("scale_score")
        scale = int(scale) if isinstance(scale, (int, float)) else 3
        sens = sensitivity(float(highlights["company_cagr"]), float(growth_ev.value) / 100, feas, scale)
        ctx.notes["sensitivity"] = sens
    else:
        ctx.notes["sensitivity"] = {"insufficient": True, "survives": False}

    level, reason = "Low", "insufficient evidence: the sensitivity could not be run from sourced growth."
    min_sources = 0
    if sens is not None and ctx.notes.get("drivers"):
        mins = []
        for link in ctx.notes["drivers"]["chain"]:
            if link.get("critical", True):
                mins.append(independent_sources(link.get("evidence_ids") or [], ev))
        min_sources = min(mins) if mins else 0
        material = _disconfirming_material(ctx)
        level, reason = confidence_level(min_sources, sens["survives"], material)
    ctx.notes["confidence"] = {"level": level, "reason": reason, "min_sources": min_sources}

    _finalize_frame(ctx)
    if ctx.notes.get("drivers") and ctx.frame:
        from .reasoning.drivers import counterfactuals
        ctx.notes["drivers"]["counterfactuals"] = counterfactuals(ctx.notes["drivers"].get("kept") or [], ctx.frame.thesis)

    if _wanted("insights", stop) and ctx.notes.get("benchmark"):
        ctx.notes["insights_baseline"] = (
            f"{company} is growing in the {market}, so it should keep investing in the current model."
        )
        card = narrate.insight_card(ctx, level)
        kept, discarded = keep_insights([card], ctx.notes["insights_baseline"])
        ctx.notes["insights"] = kept
        ctx.notes["insights_discarded"] = discarded
        ctx.completed.append("insights")

    if _wanted("redteam", stop):
        ctx.notes["premortem"] = pre_mortem()
        ctx.notes["steelman"] = narrate.steelman(ctx)
        ctx.notes["tie"] = saf_tie(ctx.results["saf"].data["options"]) if ctx.results.get("saf") else False
        ctx.notes["recommendations"] = _recommendations(ctx)
        ctx.completed.append("redteam")

    if _wanted("conclude", stop):
        narrate.apply_conclusions(ctx, level)
        ctx.completed.append("conclude")

    if stop is None:
        ctx.flags.extend(verify(ctx))
        ctx.flags.extend(check_context(ctx))
        body = render_report(ctx, lint=False)
        rivals = list(ctx.notes.get("payload", {}).get("peers") or [])
        ctx.flags.extend(scan_prose(body, rivals))
        ctx.flags.extend(fixture_leak_flags(body, config.demo))
        ctx.flags.extend(grid_flags(body, config.profile))
        errors = [f for f in ctx.flags if f.severity == "error"]
        if errors:
            raise ReportBlocked(errors)
        text = render_report(ctx, lint=True)
        _save(ctx)
        return text, ctx

    ctx.flags.extend(verify(ctx))
    ctx.flags.extend(check_context(ctx))
    errors = [f for f in ctx.flags if f.severity == "error" and f.code in {"P15", "P17"}]
    if errors:
        raise ReportBlocked(errors)
    text = render_report(ctx, lint=True)
    return text, ctx


def _attach_fetcher(ctx: Context) -> None:
    if ctx.pages:
        ctx.notes["fetcher"] = fixture_fetcher(ctx.pages)
    else:
        ctx.notes["fetcher"] = http_fetch


def _maybe_reframe(ctx: Context) -> None:
    if not ctx.frame or ctx.frame.reframed:
        return
    industry = ctx.results.get("industry")
    if not industry:
        return
    label = industry.data.get("attractiveness_label")
    thesis = ctx.frame.thesis.lower()
    if label == "unattractive" and "attractive industry" in thesis and "unattractive" not in thesis:
        ctx.frame.reframed = True
        ctx.frame.reframe_log = (
            "After M2–M7 the industry scores unattractive, so the question is rewritten once."
        )
        ctx.frame.decision_question = (
            f"Should {ctx.config.company} change course in the {ctx.config.market} in {ctx.config.geography} "
            f"over the next 3 years, or hold, given that the industry scores unattractive?"
        )
        ctx.frame.thesis = (
            f"{ctx.config.company} should not treat the industry as attractive, because the scored forces say it is unattractive."
        )


def _register_numbers(ctx: Context, bench: dict) -> None:
    highlights = {}
    industry = (ctx.results.get("industry").data if ctx.results.get("industry") else {}) or {}
    for force in industry.get("forces") or []:
        if not force.get("indicators") or not force["indicators"][0].get("evidence_ids"):
            continue
        indicators = [{"name": i["name"], "evidence_id": i["evidence_ids"][0]} for i in force["indicators"] if i.get("evidence_ids")]
        value = _add_num(
            ctx, f"force-{force['force']}", f"{force['title']} score", "score", "force",
            {"force": force["force"], "indicators": indicators},
            [i["evidence_id"] for i in indicators],
        )
        highlights[f"force_{force['force']}"] = value
    scores = [highlights[f"force_{f['force']}"] for f in industry["forces"] if f"force_{f['force']}" in highlights]
    if scores:
        highlights["attractiveness"] = _add_num(
            ctx, "attractiveness", "Industry attractiveness", "score", "attract",
            {"values": scores}, [],
        )
    share_ids = (industry.get("hhi") or {}).get("evidence_ids") or []
    if share_ids:
        highlights["hhi"] = _add_num(
            ctx, "hhi", "HHI lower bound", "index", "hhi",
            {"evidence_ids": share_ids}, share_ids,
        )
    for table in bench["metrics"]:
        if table.get("insufficient"):
            continue
        highlights[table["metric"]] = table
    revenue = next((m for m in bench["metrics"] if m.get("metric") == "revenue"), None)
    ids = (ctx.notes.get("payload") or {}).get("ids") or {}
    ev = ctx.evidence_map()
    if ids.get("rev_2020") in ev and ids.get("rev_2024") in ev:
        highlights["company_cagr"] = _add_num(
            ctx, "cagr-company", f"{ctx.config.company} revenue CAGR 2020-2024", "fraction", "cagr",
            {"start": ids["rev_2020"], "end": ids["rev_2024"], "years": 4},
            [ids["rev_2020"], ids["rev_2024"]],
        )
    if revenue and not revenue.get("insufficient") and revenue.get("best_entity") and highlights.get("company_cagr") is not None:
        best = next(r for r in revenue["rivals"] if r["entity"] == revenue["best_entity"])
        highlights["best_entity"] = revenue["best_entity"]
        then_id, now_id = best["evidence_ids"][0], best["evidence_ids"][1]
        best_cagr = _add_num(
            ctx, "cagr-best", f"{best['entity']} revenue CAGR 2020-2024", "fraction", "cagr",
            {"start": then_id, "end": now_id, "years": 4}, [then_id, now_id],
        )
        highlights["best_growth"] = best_cagr
        highlights["growth_ratio"] = highlights["company_cagr"] / best_cagr if best_cagr else None
    margin = next((m for m in bench["metrics"] if m.get("metric") == "operating_margin"), None)
    if margin and not margin.get("insufficient") and margin.get("best_entity") and ids.get("margin_2024") in ev:
        best = next(r for r in margin["rivals"] if r["entity"] == margin["best_entity"])
        highlights["margin_gap"] = _add_num(
            ctx, "margin-gap", "Operating-margin gap versus best rival", "percentage points", "sub",
            {"a": ids["margin_2024"], "b": best["evidence_ids"][-1]},
            [ids["margin_2024"], best["evidence_ids"][-1]],
        )
        highlights["margin_best"] = margin["best_entity"]
        highlights["margin_trend"] = margin["trend"]
    if ctx.results.get("saf"):
        partner = next((o for o in ctx.results["saf"].data.get("options") or []
                        if (o.get("numbers") or {}).get("roce") is not None), None)
        if partner and ids.get("ebit") in ev and ids.get("capital") in ev:
            highlights["roce"] = _add_num(
                ctx, "roce", "Partnership ROCE", "fraction", "div",
                {"a": ids["ebit"], "b": ids["capital"]}, [ids["ebit"], ids["capital"]],
            )
        if partner and partner["numbers"].get("payback") is not None and ids.get("investment") in ev and ids.get("benefit") in ev:
            highlights["payback"] = _add_num(
                ctx, "payback", "Partnership payback", "years", "div",
                {"a": ids["investment"], "b": ids["benefit"]}, [ids["investment"], ids["benefit"]],
            )
    if ctx.results.get("positioning") and ctx.results["positioning"].data.get("value_capture"):
        highlights["firm_share"] = _add_num(
            ctx, "firm-share", "Firm share of value created", "fraction", "firm_share",
            {"wtp": ids["wtp"], "price": ids["price"], "cost": ids["cost"]},
            [ids["wtp"], ids["price"], ids["cost"]],
        )
    ctx.notes["highlights"] = highlights


def _disconfirming_material(ctx: Context) -> bool:
    hits = ctx.notes.get("payload", {}).get("disconfirming") or []
    ev = ctx.evidence_map()
    material = False
    checked = []
    for hit in hits:
        quote = ""
        if hit.get("evidence_id") in ev:
            quote = ev[hit["evidence_id"]].quote
        is_material = any(token in quote.lower() for token in ("operating margin", "cagr", "market growth", "rarity"))
        checked.append({**hit, "material": is_material})
        material = material or is_material
    ctx.notes["disconfirming"] = checked
    return material



def _recommendations(ctx: Context) -> list[dict]:
    if not ctx.results.get("saf"):
        return []
    recs = []
    for opt in ctx.results["saf"].data["options"]:
        if opt["name"] not in ctx.results["saf"].data["shortlist"]:
            continue
        if len(recs) >= 3:
            break
        recs.append({
            "action": f"Should {opt['name'][0].lower()}{opt['name'][1:]}",
            "owner": opt.get("owner") or "chief executive",
            "kpi": opt.get("kpi") or "a sourced figure from this run",
            "kpi_target": opt.get("kpi_target") or "insufficient evidence",
            "kpi_date": opt.get("kpi_date") or "insufficient evidence",
            "impact": opt.get("impact") or "insufficient evidence",
            "prerequisite": "The feasibility evidence cited for this option still holds.",
            "risk": opt.get("risk") or "A named rival matches the move.",
            "trigger": opt.get("trigger") or "Revisit when a new sourced figure changes the rank.",
            "evidence_ids": opt.get("evidence_ids") or [],
        })
    return recs



def _save(ctx: Context) -> None:
    path = cache_path(ctx.config)
    path.write_text(json.dumps(ctx.to_dict()))


def needs_reframe_for_test(thesis: str, label: str) -> bool:
    """Exposed for the unit test of the one-time reframe rule."""
    return label == "unattractive" and "attractive industry" in thesis.lower() and "unattractive" not in thesis.lower()
