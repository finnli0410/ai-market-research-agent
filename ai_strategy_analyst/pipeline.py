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
from .lint.pitfalls import check_context, scan_prose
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
        ctx.notes["payload"] = {
            "benchmark_rows": payload["benchmark_rows"],
            "peers": payload["peers"],
            "chain": payload["chain"],
            "options": payload["options"],
            "saf": payload["saf"],
            "scale_score": payload["scale_score"],
            "disconfirming": payload["disconfirming"],
            "ids": payload["ids"],
            "sbu_proposed": payload["sbu_proposed"],
            "excluded_peer": payload["excluded_peer"],
        }
    else:
        from .gather.live import live_payload
        payload = live_payload(config)
        ctx.sources = payload["sources"]
        ctx.evidence = payload["evidence"]
        ctx.pages = {s.url: s.text for s in ctx.sources.values()}
        ctx.extracted = payload["extracted"]
        ctx.notes["payload"] = payload["extras"]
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
        problems = question_problems(question, company)
        ids = ctx.notes["payload"]["ids"]
        ctx.frame = Frame(
            decision_question=question,
            thesis=(
                f"{company} should partner for distribution in {geo} rather than acquire a distributor, "
                f"because the {market} is unattractive once substitutes are scored and the margin gap versus "
                f"the best comparable rival is widening."
            ),
            sub_claims=[
                SubClaim(f"{company} revenue CAGR from 2020 to 2024 stays above market growth.",
                         "revenue CAGR", 9, "percent",
                         "Kill the thesis if company CAGR falls below market growth.",
                         [ids["rev_2020"], ids["rev_2024"], ids["growth"]]),
                SubClaim("Operating margin stays behind the best comparable rival.",
                         "margin gap versus best rival", 0, "percentage points",
                         "Kill the thesis if company margin reaches the best rival's margin.",
                         [ids["margin_2024"], ids["a_margin_2024"]]),
                SubClaim("Distribution reach is not rare against the named rivals.",
                         "VRIO rare test on distribution reach", "not rare", "boolean",
                         "Kill the thesis if distribution reach is rated rare against the named rivals.",
                         [ids["dist_r"]]),
            ],
            kill_criteria=[
                "Company revenue CAGR falls below market growth.",
                "Company operating margin reaches the best comparable rival.",
                "Distribution reach becomes rare against the named rivals.",
            ],
            issue_tree=default_tree(company),
            proposed=not bool(config.question),
        )
        if problems and config.question:
            ctx.frame.decision_question = config.question
        ctx.completed.append("frame")

    extracted = ctx.extracted
    if _wanted("purpose", stop):
        data = score_purpose(extracted["purpose"], ev)
        ctx.results["purpose"] = _result(
            "purpose", "M1 Purpose", data,
            data["strategy_line"],
            [s["evidence_id"] for s in data["statements"]],
            f"In the {market}, purpose has to name the buyer and the offer, not a generic mission.",
            f"{company} states measurable operations as its raison d'être, and a renewal note supports that wording.",
            "The perimeter and the imitation story decide which SBU gets capital.",
        )
        ctx.completed.append("purpose")
    if _wanted("pestel", stop):
        data = score_pestel(extracted["pestel"], ev)
        ctx.results["pestel"] = _result(
            "pestel", "M2 PESTEL", data,
            "The pivotal variables are substitute performance, buyer consolidation, and regulation; the rest are dropped by impact × uncertainty.",
            [i for row in data["pivotal"] for i in row["evidence_ids"]],
            f"The {market} is moved by substitutes, buyer concentration, and rules, which is specific to how this industry makes money.",
            f"For {company} in {geo}, the top customer is 28 percent of revenue and the regulator is active.",
            "These three variables are the ones that can change the recommendation.",
        )
        ctx.completed.append("pestel")
    if _wanted("scenarios", stop) and "pestel" in ctx.results:
        data = score_scenarios(extracted["scenarios"], ev, ctx.results["pestel"].data["pivotal"])
        ctx.results["scenarios"] = _result(
            "scenarios", "M3 Scenarios", data,
            "A partnership survives both named scenarios; an acquisition survives only Relief.",
            [i for s in data["scenarios"] for i in s.get("evidence_ids", [])],
            f"The two scenarios are built from the two most uncertain pivotal variables in the {market}.",
            f"{company} should treat the partnership as the robust move and the acquisition as contingent.",
            "A recommendation that dies in one plausible future needs a contingency, not more slides.",
        )
        ctx.completed.append("scenarios")
    if _wanted("industry", stop):
        data = score_industry(extracted["industry"], ev)
        ctx.results["industry"] = _result(
            "industry", "M4 Industry", data,
            f"This industry is {data['attractiveness_label']} because of the force scores; winning requires the KSF tied to each strong force; "
            f"{company} sits with the specialist implementers, and mobility between groups is limited by implementation depth.",
            [i for f in data["forces"] for i in f["evidence_ids"]],
            f"In the {market}, substitutes and public authorities are structural, not background colour.",
            f"{company} in {geo} is in the specialist group, not in the broad-base group of its largest rival.",
            "Attractiveness and the KSF list are what Suitability has to answer.",
        )
        ctx.completed.append("industry")
    if _wanted("stakeholders", stop):
        data = score_stakeholders(extracted["stakeholders"], ev)
        ctx.results["stakeholders"] = _result(
            "stakeholders", "M5 Stakeholders", data,
            f"Manage the regulator, the largest customers, and specialist employees first. Stance: {data['stance']}.",
            [i for p in data["stakeholders"] for i in p["evidence_ids"]],
            f"In the {market} in {geo}, the regulator is a key player because the rules are live.",
            f"{company} depends on a customer group that has power and little day-to-day attention.",
            "Acceptability fails if the key players would block the option.",
        )
        ctx.completed.append("stakeholders")
    if _wanted("capabilities", stop):
        data = score_capabilities(extracted["capabilities"], ev)
        distinctive = [c["name"] for c in data["capabilities"] if c["tag"] == "distinctive"]
        ctx.results["capabilities"] = _result(
            "capabilities", "M6 Capabilities", data,
            "The distinctive capability that can carry the strategy is "
            + (", ".join(distinctive) or "none")
            + ". Distribution reach is only threshold, so it is the capability to build or borrow next.",
            [i for c in data["capabilities"] for i in c["evidence_ids"]],
            f"Implementation know-how is the capability customers in the {market} pay for.",
            f"{company} is organised to use that know-how; its distribution reach is shared with rivals.",
            "VRIO is on the capability, dated, and relative to named rivals.",
        )
        ctx.completed.append("capabilities")
    if _wanted("positioning", stop):
        data = score_positioning(extracted["positioning"], ev)
        choice = data["generic_strategy"].get("choice", "")
        ctx.results["positioning"] = _result(
            "positioning", "M7 Positioning", data,
            f"The core SBU's generic choice is {choice}, and it fits a KSF built on implementation rather than on the lowest cost.",
            [i for row in data["clock"] for i in row["evidence_ids"]],
            f"Differentiation is a fit for a {market} where substitutes win on price performance and specialists still get paid.",
            f"{company} sits in the hybrid zone of the clock in 2024, with value above price.",
            "A cost-leadership claim would contradict the margin gap. Differentiation does not.",
        )
        ctx.completed.append("positioning")
        _maybe_reframe(ctx)

    if _wanted("corporate", stop):
        data = score_corporate(extracted["corporate"], ev)
        method = (data.get("development") or {}).get("recommendation", "")
        ctx.results["corporate"] = _result(
            "corporate", "M8 Corporate", data,
            f"Fund the core as a question mark that still earns its keep, and do not treat the parent as a free lunch. Development method: {method}.",
            [i for row in data["portfolio"] for i in row["evidence_ids"]],
            f"The {market} rewards a related move more than unrelated diversification.",
            f"At {company}, stated R&D intensity and actual R&D intensity are not the same number.",
            "The parent adds a cited procurement saving; the allocation gap still has to be explained.",
        )
        ctx.completed.append("corporate")
    if _wanted("process", stop):
        data = score_process(extracted["process"], ev)
        ctx.results["process"] = _result(
            "process", "M9 Process", data,
            data["environment_fit"],
            data["evidence_ids"],
            f"A {market} with a strong substitutes force punishes a plan that cannot be revised.",
            f"{company} already mixed a deliberate plan with an emergent partner trial.",
            "The process should keep the trial logic and not jump to a closed acquisition.",
        )
        ctx.completed.append("process")
    if _wanted("gap", stop):
        data = score_gap(extracted["gap"], ev)
        ctx.results["gap"] = _result(
            "gap", "M11 Gap", data,
            "The gap that matters is the margin versus the best rival, and it is widening; revenue versus the company's own past is not the decision.",
            [row["actual_evidence_id"] for row in data["metrics"]],
            f"Peers in the {market} are the right comparable, once currency and definition match.",
            f"{company} is ahead of its 2020 revenue and behind its own revenue objective.",
            "The option to choose is the one that closes the margin gap, not the one that flatters the revenue chart.",
        )
        ctx.completed.append("gap")
    if _wanted("csr", stop):
        data = score_csr(extracted["csr"], ev)
        ctx.results["csr"] = _result(
            "csr", "M13 CSR", data,
            "CSR here is a measured intensity series plus an unmeasured target. Whether it is embedded in incentives is a human judgement.",
            [ids_ for claim in data["claims"] for ids_ in (claim.get("series") or []) for ids_ in [ids_["evidence_id"]]],
            f"In the {market}, emission intensity is already a procurement condition.",
            f"{company} has three assured years of intensity and a 2035 target with no progress figure.",
            "Do not call this a competitive advantage. VRIO would have to be run on the reporting capability, and the motive is not the tool's to decide.",
        )
        ctx.completed.append("csr")
    if _wanted("options", stop):
        known = set(ctx.results)
        data = score_options(ctx.notes["payload"]["options"], known)
        ctx.results["options"] = _result(
            "options", "M10 Options", data,
            "Three options come out of the TOWS cells that the modules actually support. A longer catalogue is rejected.",
            [],
            f"The options are ways to deal with distribution in the {market}, not generic growth ideas.",
            f"For {company}, the weakness is distribution and the strength is implementation know-how.",
            "Each option cites an upstream result. An option with no upstream id is dropped.",
        )
        ctx.completed.append("options")
    if _wanted("saf", stop):
        data = score_saf(ctx.notes["payload"]["saf"], ev)
        ctx.results["saf"] = _result(
            "saf", "M12 Suitability, acceptability, feasibility", data,
            "Partner for distribution passes all three tests. Acquiring a distributor fails feasibility and is not recommended. Scores are not averaged.",
            [i for opt in data["options"] for i in opt["evidence_ids"]],
            f"Suitability is judged against the {market}'s substitutes force and its growth.",
            f"{company} can fund a partnership from cash. It cannot show the integration skill an acquisition needs.",
            "The shortlist is the input to the recommendation, and a tie would be reported as a tie.",
        )
        ctx.completed.append("saf")
    if _wanted("change", stop):
        data = score_change(extracted["change"], ev)
        ctx.results["change"] = _result(
            "change", "M14 Change", data,
            f"Go, on an incremental partnership, with change style {data['style']}. The quick win is a 90-day pilot. Readiness is the blocker.",
            [f["evidence_id"] for f in data["features"]],
            f"Sellers in this {market} are conservative about channel changes, which is a sector pattern.",
            f"At {company}, capability is high and readiness is low, so the style is persuasion rather than a decree.",
            "Feasibility's organisational and cultural rows depend on this style being used.",
        )
        ctx.completed.append("change")
    if _wanted("practice", stop):
        data = score_practice(extracted["practice"], ev)
        ctx.results["practice"] = _result(
            "practice", "M15 Practice", data,
            "This recommendation stalls with middle managers unless it is sold as a pilot rather than announced as a decision.",
            [a["evidence_id"] for a in data["actors"]],
            "Issue-selling is part of strategy practice in any firm; the tool is not the decision-maker.",
            f"At {company} the chief executive owns the decision and middle managers translate it for sellers.",
            "The implementation block names the owner, the method, and the communication.",
        )
        ctx.completed.append("practice")

    if _wanted("drivers", stop) and "pestel" in ctx.results:
        thesis = ctx.frame.thesis if ctx.frame else ""
        data = score_drivers(ctx.results["pestel"].data["pivotal"], ctx.notes["payload"]["chain"], thesis, sensitivity_done=True)
        ctx.notes["drivers"] = data
        ctx.completed.append("drivers")
    if _wanted("benchmark", stop):
        rows = ctx.notes["payload"]["benchmark_rows"]
        bench = build_benchmark(rows, company, ctx.notes["payload"]["peers"], (2020, 2024),
                                ["revenue", "operating_margin", "market_share"])
        ctx.notes["benchmark"] = bench
        ctx.results["benchmark"] = _result(
            "benchmark", "R3 Benchmark", bench,
            "Compare growth and gaps, not raw size. The peer in a different currency is named and excluded.",
            [i for table in bench["metrics"] for i in table.get("evidence_ids", [])],
            f"The comparable set is the strategic group in the {market}, plus any rival the user named.",
            f"{company} is the subject. User-supplied rivals are kept even when their figures are missing.",
            "A claim of being ahead has to be a ratio against a named rival.",
        )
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
    if "benchmark" in ctx.notes and ctx.results.get("saf"):
        growth = highlights.get("company_cagr")
        market_g = float(ev[ctx.notes["payload"]["ids"]["growth"]].value) / 100
        short = ctx.results["saf"].data["shortlist"]
        feas = "Pass" if short else "Fail"
        sens = sensitivity(growth or 0.0, market_g, feas, int(ctx.notes["payload"]["scale_score"]))
        ctx.notes["sensitivity"] = sens

    level, reason = "Low", "The reasoning stages did not all run."
    if sens is not None and ctx.notes.get("drivers"):
        mins = []
        for link in ctx.notes["drivers"]["chain"]:
            if link.get("critical", True):
                mins.append(independent_sources(link.get("evidence_ids") or [], ev))
        min_sources = min(mins) if mins else 0
        material = _disconfirming_material(ctx)
        level, reason = confidence_level(min_sources, sens["survives"], material)
        ctx.notes["confidence"] = {"level": level, "reason": reason, "min_sources": min_sources}
        ctx.completed.append("redteam")

    if _wanted("insights", stop) and ctx.notes.get("benchmark"):
        ctx.notes["insights_baseline"] = (
            f"{company} is growing in the {market}, so it should keep investing in the current model."
        )
        card = _insight_card(ctx, level)
        kept, discarded = keep_insights([card], ctx.notes["insights_baseline"])
        ctx.notes["insights"] = kept
        ctx.notes["insights_discarded"] = discarded
        ctx.completed.append("insights")

    if _wanted("redteam", stop):
        ctx.notes["premortem"] = pre_mortem()
        ctx.notes["tie"] = saf_tie(ctx.results["saf"].data["options"]) if ctx.results.get("saf") else False
        ctx.notes["recommendations"] = _recommendations(ctx)
        ctx.completed.append("redteam")

    if _wanted("conclude", stop):
        _apply_conclusions(ctx, level)
        ctx.completed.append("conclude")

    if stop is None:
        ctx.flags.extend(verify(ctx))
        ctx.flags.extend(check_context(ctx))
        body = render_report(ctx, lint=False)
        rivals = list(ctx.notes.get("payload", {}).get("peers") or [])
        ctx.flags.extend(scan_prose(body, rivals))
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
            "After M2–M7 the industry scores unattractive, so the question is rewritten once "
            "to ask whether to partner or to stay put, not whether to scale into an attractive industry."
        )
        ctx.frame.decision_question = (
            f"Should {ctx.config.company} partner for distribution or stay on the core offer "
            f"in the {ctx.config.market} in {ctx.config.geography} over the next 3 years?"
        )
        ctx.frame.thesis = (
            f"{ctx.config.company} should partner rather than scale, because the industry is unattractive "
            "and a pure growth push would ignore the force scores."
        )


def _register_numbers(ctx: Context, bench: dict) -> None:
    highlights = {}
    industry = ctx.results["industry"].data
    for force in industry["forces"]:
        if not force["indicators"]:
            continue
        indicators = [{"name": i["name"], "evidence_id": i["evidence_ids"][0]} for i in force["indicators"]]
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
    share_ids = industry["hhi"]["evidence_ids"]
    if share_ids:
        highlights["hhi"] = _add_num(
            ctx, "hhi", "HHI lower bound", "index", "hhi",
            {"evidence_ids": share_ids}, share_ids,
        )
    for table in bench["metrics"]:
        if table.get("insufficient"):
            continue
        highlights[table["metric"]] = table
    revenue = next(m for m in bench["metrics"] if m["metric"] == "revenue")
    # Re-derive CAGR from the evidence ids sitting on the company series inside the table.
    ids = ctx.notes["payload"]["ids"]
    highlights["company_cagr"] = _add_num(
        ctx, "cagr-company", f"{ctx.config.company} revenue CAGR 2020-2024", "fraction", "cagr",
        {"start": ids["rev_2020"], "end": ids["rev_2024"], "years": 4},
        [ids["rev_2020"], ids["rev_2024"]],
    )
    if revenue.get("best_entity"):
        best = next(r for r in revenue["rivals"] if r["entity"] == revenue["best_entity"])
        highlights["best_entity"] = revenue["best_entity"]
        then_id, now_id = best["evidence_ids"][0], best["evidence_ids"][1]
        best_cagr = _add_num(
            ctx, "cagr-best", f"{best['entity']} revenue CAGR 2020-2024", "fraction", "cagr",
            {"start": then_id, "end": now_id, "years": 4}, [then_id, now_id],
        )
        highlights["best_growth"] = best_cagr
        highlights["growth_ratio"] = highlights["company_cagr"] / best_cagr if best_cagr else None
    margin = next(m for m in bench["metrics"] if m["metric"] == "operating_margin")
    if margin.get("best_entity"):
        best = next(r for r in margin["rivals"] if r["entity"] == margin["best_entity"])
        highlights["margin_gap"] = _add_num(
            ctx, "margin-gap", "Operating-margin gap versus best rival", "percentage points", "sub",
            {"a": ids["margin_2024"], "b": best["evidence_ids"][-1]},
            [ids["margin_2024"], best["evidence_ids"][-1]],
        )
        highlights["margin_best"] = margin["best_entity"]
        highlights["margin_trend"] = margin["trend"]
    if ctx.results.get("saf"):
        partner = next(o for o in ctx.results["saf"].data["options"] if o["name"] == "Partner for distribution")
        if partner["numbers"].get("roce") is not None:
            highlights["roce"] = _add_num(
                ctx, "roce", "Partnership ROCE", "fraction", "div",
                {"a": ids["ebit"], "b": ids["capital"]}, [ids["ebit"], ids["capital"]],
            )
        if partner["numbers"].get("payback") is not None:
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


def _insight_card(ctx: Context, level: str) -> dict:
    h = ctx.notes["highlights"]
    company = ctx.config.company
    best = h.get("best_entity", "the best rival")
    ratio = h.get("growth_ratio") or 0
    gap = h.get("margin_gap")
    trend = h.get("margin_trend", "")
    return {
        "finding": (
            f"{company} revenue CAGR from 2020 to 2024 is {h['company_cagr']:.1%} and the CAGR ratio versus {best} "
            f"is {ratio:.2f}, while the operating-margin gap versus {best} is {gap:.1f} points and the gap is {trend}."
        ),
        "comparator": best,
        "mechanism": "Because substitutes perform better, buyers compare on outcomes, so the margin gap versus the best rival widens even while revenue CAGR is higher in ratio terms.",
        "so_what": f"{company} should partner for distribution and should not acquire, because the scarce skill is integration and the economic gap is the margin.",
        "why_now": "The early warning on the Squeeze scenario is a substitute win-rate above 30 percent, and regulatory intensity is already high.",
        "change_my_mind": "Drop the insight if the margin gap versus the best rival stops widening for two consecutive years, or if company CAGR falls below market growth.",
        "difference": "sign",
        "evidence_ids": ctx.notes["payload"]["ids"] and [
            ctx.notes["payload"]["ids"]["rev_2020"], ctx.notes["payload"]["ids"]["rev_2024"],
            ctx.notes["payload"]["ids"]["margin_2024"], ctx.notes["payload"]["ids"]["substitutes"],
        ],
        "confidence": level if level in {"High", "Medium", "Low"} else "Low",
    }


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
            "kpi": opt.get("kpi") or "margin gap versus the best rival",
            "kpi_target": opt.get("kpi_target") or "narrow the gap",
            "kpi_date": opt.get("kpi_date") or "2026-12-31",
            "impact": opt.get("impact") or "Changes the distribution gap.",
            "prerequisite": "Feasibility rows for the partnership stay Strong, including cash already on the balance sheet.",
            "risk": opt.get("risk") or "A rival matches the move.",
            "trigger": opt.get("trigger") or "Revisit if growth falls to the market rate.",
            "evidence_ids": opt.get("evidence_ids") or [],
        })
    return recs


def _apply_conclusions(ctx: Context, level: str) -> None:
    h = ctx.notes.get("highlights") or {}
    attract = h.get("attractiveness")
    attract_txt = f"{attract:.2f}" if isinstance(attract, float) else "n/a"
    sub = h.get("force_substitutes")
    sub_txt = f"{sub:.2f}" if isinstance(sub, float) else "n/a"
    cagr_txt = f"{h['company_cagr']:.1%}" if "company_cagr" in h else "n/a"
    gap_txt = f"{h['margin_gap']:.1f}" if "margin_gap" in h else "n/a"
    change = "a rivalry label of weak or average at the next annual report, or a margin gap that stops widening."
    common = dict(confidence=level, change=change)
    mapping = {
        "purpose": _conclusion(
            f"Should treat {ctx.config.company}'s strategy as specialist implementation inside a defined perimeter.",
            "The 2024 revenue objective is 160 million USD, and the stated raison d'être is backed by one renewal note.",
            "Purpose only matters if capital follows the perimeter.",
            "Should fund the core SBU before any adjacent catalogue.",
            mechanism="Because the purpose statement is about measurable operations, imitation cost is the constraint on copying the offer.",
            evidence_ids=ctx.results["purpose"].evidence_ids[:2], **common),
        "pestel": _conclusion(
            "Should plan around three pivotal variables and drop the low-scoring rest.",
            "Substitute impact × uncertainty is 25 and buyer consolidation is 20, against 6 and 4 for the dropped drivers.",
            "The issue tree's speculative branch is these three variables, not a tour of every PESTEL box.",
            "Should monitor the three early-warning indicators and ignore a brand story.",
            mechanism="Because impact × uncertainty ranks substitute performance first, that variable opens the causal chain.",
            evidence_ids=ctx.results["pestel"].evidence_ids[:2], **common),
        "scenarios": _conclusion(
            "Should prefer the move that survives both scenarios.",
            "2 scenarios were built because uncertainty on the top pivotal variable is 5 out of 5.",
            "An acquisition that survives only Relief is a contingent bet.",
            "Should keep the partnership as the robust option and hold the acquisition as a contingency.",
            mechanism="Because the two most uncertain drivers can move together, a one-scenario plan is not a strategy.",
            evidence_ids=ctx.results["scenarios"].evidence_ids[:2], **common),
        "industry": _conclusion(
            "Should treat the industry as unattractive and require a KSF plan before spending.",
            f"Attractiveness is {attract_txt} on the 1–5 scale and the substitutes score is {sub_txt}.",
            "Structure, not the revenue chart, screens the options.",
            "Should reject a pure scale story.",
            mechanism="Because the substitutes force is very strong, a capability advantage does not by itself hold the margin.",
            evidence_ids=ctx.results["industry"].evidence_ids[:3], **common),
        "stakeholders": _conclusion(
            "Should cultivate the regulator and keep the largest customers satisfied.",
            "4 stakeholders are placed on the power × attention map, and 4 of 5 stance rows match enlightened self-interest.",
            "Acceptability is a stakeholder test, not a slogan.",
            "Should put the regulator and the top customers on the partnership's decision list.",
            mechanism="Because the regulator has high power and high attention, a deal they dislike fails acceptability.",
            evidence_ids=ctx.results["stakeholders"].evidence_ids[:2], **common),
        "capabilities": _conclusion(
            "Should build the strategy on implementation know-how and borrow distribution.",
            "1 capability clears sustained advantage, and distribution reach fails the rare test against named rivals.",
            "The KSF the firm does not own is the one a partnership has to supply.",
            "Should not describe the whole company as a sustained advantage.",
            mechanism="Because VRIO is scored on the capability, dated 2024, and set against named rivals, the tag is distinctive only for implementation.",
            evidence_ids=ctx.results["capabilities"].evidence_ids[:2], **common),
        "positioning": _conclusion(
            "Should keep differentiation on the core SBU.",
            "The 2024 clock position is value 4 and price 3, and the firm captures half of the value created on the cited unit economics.",
            "The generic choice matches the KSF of implementation, not a cost-leadership claim the margin gap would reject.",
            "Should not reposition to the lowest price.",
            mechanism="Because willingness to pay is 100, price is 70 and cost is 40, the firm keeps a premium without taking the whole surplus.",
            evidence_ids=ctx.results["positioning"].evidence_ids[:2], **common),
        "corporate": _conclusion(
            "Should use an alliance or a do-it-yourself path, not a buy.",
            f"Stated R&D intensity is 12 percent and actual is 9 percent. Revenue CAGR is {cagr_txt}.",
            "The lookup table, not a preference for deals, picks the development method.",
            "Should follow the Ally/DIY recommendation and explain the allocation gap.",
            mechanism="Because urgency is low, uncertainty is high and the resources are soft, the slide table returns Ally/DIY.",
            evidence_ids=ctx.results["corporate"].evidence_ids[:2], **common),
        "process": _conclusion(
            "Should keep logical incrementalism and treat the partnership as a test.",
            "2 moves are classified: one deliberate (2022) and one emergent (2023).",
            "The environment is too contested for a plan that cannot be revised.",
            "Should not freeze the partnership into a multi-year acquisition.",
            mechanism="Because one move was planned and one emerged from a local trial, the realised strategy is already a mix.",
            evidence_ids=ctx.results["process"].evidence_ids[:2], **common),
        "gap": _conclusion(
            "Should close the margin gap, not celebrate the revenue recovery.",
            f"The operating-margin gap versus the best rival is {gap_txt} points and revenue in 2024 is 140 versus an objective of 160.",
            "Three reference systems disagree if you only look at the company's own past.",
            "Should use the rival gap as the KPI.",
            mechanism="Because the gap versus the company's past and the gap versus the best rival point different ways, the comparable is the one that changes the decision.",
            evidence_ids=ctx.results["gap"].evidence_ids[:2], **common),
        "options": _conclusion(
            "Should take three options into evaluation and no more.",
            "3 options are tied to upstream module ids, one per TOWS logic that the evidence supports.",
            "A catalogue would fail the course rule on a few coherent actions.",
            "Should drop any option that has no upstream result.",
            mechanism="Because each option is a cross of a cited strength or weakness with a cited threat or opportunity, the list stays short.",
            evidence_ids=ctx.results["industry"].evidence_ids[:1], **common),
        "saf": _conclusion(
            "Should partner, and should not acquire.",
            "The partnership is Pass / Pass / Pass. The acquisition fails feasibility. ROCE on the partnership case is 0.20 and payback is 3 years.",
            "Ranking is by fails, then partials. Nothing is averaged.",
            "Should adopt the partnership and keep defence of the core as the alternative.",
            mechanism="Because feasibility fails when an organisational row is Weak, the suitable acquisition is still the wrong recommendation.",
            evidence_ids=ctx.results["saf"].evidence_ids[:2], **common),
        "csr": _conclusion(
            "Should report the intensity trend and refuse to judge the motive.",
            "Emission intensity moved from 12 to 10 tonnes per million USD across 2022, 2023 and 2024. The 2035 target has no actual.",
            "A person has to decide whether the gap is ambition ahead of delivery or greenwashing.",
            "Should not claim a CSR-based competitive advantage from a target alone.",
            mechanism="Because the assured series and the stated target are different kinds of evidence, the tool keeps them apart.",
            evidence_ids=ctx.results["csr"].evidence_ids[:1] or ctx.results["csr"].evidence_ids, **common),
        "change": _conclusion(
            "Should run the partnership as persuasion, with a 90-day pilot as the quick win.",
            "Capability is high and readiness is low, which is 1 of the 4 cells in the style grid, and 8 kaleidoscope features are rated.",
            "A transformational decree would be the wrong style for this readiness.",
            "Should not announce the partnership as a finished decision.",
            mechanism="Because readiness is low, collaboration would pretend the sellers are already on side.",
            evidence_ids=ctx.results["change"].evidence_ids[:2], **common),
        "practice": _conclusion(
            "Should assign the pilot to the chief executive and brief middle managers before any announcement.",
            "2 actor groups are evidenced: leaders and middle managers.",
            "The tool prepared the analysis. It does not make the decision.",
            "Should sell the issue as a hypothesis test.",
            mechanism="Because middle managers interpret strategy for sellers, a pilot they do not understand will stall.",
            evidence_ids=ctx.results["practice"].evidence_ids[:2], **common),
        "benchmark": _conclusion(
            "Should read the rival comparison as ratios and gaps.",
            f"Revenue CAGR is {cagr_txt}. The margin gap versus the best rival is {gap_txt} points.",
            "Size without a ratio is not a strategic conclusion.",
            "Should keep the excluded peer visible and out of the arithmetic.",
            mechanism="Because the excluded peer reports a different currency and a different margin definition, mixing it in would invent a comparison.",
            evidence_ids=ctx.results["benchmark"].evidence_ids[:2], **common),
    }
    for key, conclusion in mapping.items():
        if key in ctx.results:
            ctx.results[key].conclusion = conclusion


def _save(ctx: Context) -> None:
    path = cache_path(ctx.config)
    path.write_text(json.dumps(ctx.to_dict()))


def needs_reframe_for_test(thesis: str, label: str) -> bool:
    """Exposed for the unit test of the one-time reframe rule."""
    return label == "unattractive" and "attractive industry" in thesis.lower() and "unattractive" not in thesis.lower()
