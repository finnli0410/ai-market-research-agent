"""One report, two profiles. The profile changes the layout only."""
from __future__ import annotations

from ..context import Conclusion, Context, Result
from ..glossary.terms import all_terms, annotate_french
from ..lint.pitfalls import summarise
from ..textutil import cite

COURSE_ORDER = (
    "purpose", "pestel", "scenarios", "industry", "stakeholders", "capabilities",
    "positioning", "corporate", "process", "options", "gap", "saf", "csr", "change", "practice",
)

CAPSTONE_BLOCKS = (
    ("Block 1 — Corporate", ("purpose", "corporate", "process", "practice")),
    ("Block 2 — Business", ("industry", "pestel", "scenarios", "capabilities", "positioning",
                            "options", "gap", "saf", "change")),
    ("Block 3 — CSR", ("stakeholders", "csr")),
)


def render_report(ctx: Context, lint: bool = True) -> str:
    if ctx.config.profile == "capstone":
        body = _capstone(ctx)
    else:
        body = _strategy(ctx)
    parts = [body.rstrip(), "", _reasoning(ctx), "", _human(ctx), "", _appendix(ctx, lint=lint)]
    text = "\n".join(parts).rstrip() + "\n"
    if ctx.config.glossary_fr:
        text = annotate_french(text)
    return text


def _strategy(ctx: Context) -> str:
    lines = [_title(ctx), "", _answer_first(ctx), "", _frame(ctx)]
    for key in COURSE_ORDER:
        if key in ctx.results:
            lines += ["", _module(ctx.results[key])]
    if ctx.partial:
        lines += ["", "_Partial run. Later modules were not scored._"]
    return "\n".join(lines)


def _capstone(ctx: Context) -> str:
    lines = [
        _title(ctx),
        "",
        "Presentation time follows the official Capstone instructions: **20 minutes**, then **10 minutes** of questions. "
        "Some session slides say 30 + 15. This profile does not use those figures.",
        "",
        "Target shape: 10–12 slides plus an appendix. The tool does not drop a module to hit a page count.",
        "",
        _answer_first(ctx),
        "",
        _frame(ctx),
    ]
    for title, keys in CAPSTONE_BLOCKS:
        lines += ["", f"## {title}", ""]
        for key in keys:
            if key in ctx.results:
                lines += [_module(ctx.results[key]), ""]
    return "\n".join(lines)


def _title(ctx: Context) -> str:
    c = ctx.config
    demo = " Demo fixture: figures are synthetic." if ctx.demo else ""
    return (
        f"# Strategy analysis: {c.company}\n\n"
        f"**Market:** {c.market}  \n**Geography:** {c.geography}  \n**Profile:** {c.profile}.{demo}"
    )


def _answer_first(ctx: Context) -> str:
    frame = ctx.frame
    lines = ["## Answer first", ""]
    if frame:
        lines.append(f"**Decision question.** {frame.decision_question}")
        if frame.proposed:
            lines.append("The question was proposed by the tool because none was supplied. It is stated first so it can be approved.")
        lines.append("")
        lines.append(f"**Thesis.** {frame.thesis}")
        lines.append("")
    lines.append("**Insights.**")
    for card in ctx.notes.get("insights") or []:
        lines.append(f"- {card['finding']}")
    if not ctx.notes.get("insights"):
        lines.append("- None retained.")
    lines.append("")
    lines.append("**Recommendations.**")
    for rec in ctx.notes.get("recommendations") or []:
        lines.append(
            f"- {rec['action']} Owner: {rec['owner']}. KPI: {rec['kpi']} target {rec['kpi_target']} by {rec['kpi_date']}. "
            f"Impact: {rec['impact']} Risk: {rec['risk']}"
        )
    if not ctx.notes.get("recommendations"):
        lines.append("- None yet.")
    conf = ctx.notes.get("confidence") or {}
    if conf:
        lines += ["", f"**Confidence.** {conf['level']}. {conf['reason']}"]
    return "\n".join(lines)


def _frame(ctx: Context) -> str:
    frame = ctx.frame
    if not frame:
        return "## Decision question\n\nNo frame."
    lines = ["## Decision question", "", frame.decision_question, "", "### Thesis", "", frame.thesis, "",
             "### Sub-claims", ""]
    for claim in frame.sub_claims:
        lines.append(
            f"- {claim.text} Metric: {claim.metric}. Threshold: {claim.threshold} {claim.unit}. "
            f"Kill: {claim.kill} {cite(claim.evidence_ids)}"
        )
    lines += ["", "### Issue tree", ""]
    for branch in frame.issue_tree:
        lines.append(f"- **{branch.name}** ({branch.domain} → {branch.mapped_to}). {branch.question}")
    if frame.reframed:
        lines += ["", f"**Re-frame (once).** {frame.reframe_log}"]
    return "\n".join(lines)


def _module(result: Result) -> str:
    lines = [f"## {result.title}", "", result.so_what, "",
             f"**What is specific to the sector?** {result.sector_specific}",
             f"**What is specific to the company?** {result.company_specific}",
             f"**Why?** {result.why}", ""]
    lines.append(_data(result))
    if result.conclusion:
        lines += ["", _conclusion(result.conclusion)]
    return "\n".join(lines)


def _conclusion(c: Conclusion) -> str:
    return "\n".join([
        "### Conclusion",
        f"**Answer.** {c.answer}",
        f"**Evidence.** {c.evidence} {cite(c.evidence_ids)}",
        f"**Implication.** {c.implication}",
        f"**Action.** {c.action}",
        f"**Mechanism.** {c.mechanism}",
        f"**Confidence.** {c.confidence}. What would change it: {c.what_would_change}",
    ])


def _data(result: Result) -> str:
    data = result.data
    module = result.module
    if module == "industry":
        return _forces(data)
    if module == "capabilities":
        return _capabilities(data)
    if module == "benchmark":
        return _benchmark(data)
    if module == "saf":
        return _saf(data)
    if module == "stakeholders":
        return _stakeholders(data)
    if module == "pestel":
        return _pestel(data)
    if module == "corporate":
        return _corporate(data)
    if module == "csr":
        return _csr(data)
    if module == "change":
        return _change(data)
    if module == "positioning":
        return _positioning(data)
    if module == "scenarios":
        return _scenarios(data)
    if module == "gap":
        return _gap(data)
    if module == "options":
        return _options(data)
    if module == "purpose":
        return _purpose(data)
    if module == "process":
        return _process(data)
    if module == "practice":
        return _practice(data)
    return ""


def _forces(data: dict) -> str:
    lines = ["| Force | Score | Label | As of | Evidence |", "|---|---|---|---|---|"]
    for force in data.get("forces", []):
        score = "-" if force["score"] is None else f"{force['score']:.2f}"
        lines.append(
            f"| {force['title']} | {score} | {force['label']} | {force.get('as_of', '')} | {cite(force['evidence_ids'])} |"
        )
    lines.append("")
    lines.append(
        f"Attractiveness: **{data.get('attractiveness_label')}** "
        f"(convention score {data.get('attractiveness')}). Life cycle: **{data.get('life_cycle')}**. "
        f"Consistent with rivalry ({data.get('rivalry_label')}): **{data.get('life_cycle_consistent')}**."
    )
    hhi = data.get("hhi") or {}
    if hhi.get("value") is not None:
        lines.append(
            f"HHI lower bound {hhi['value']:.0f} ({hhi['band']}). Supplementary only. "
            "DOJ/FTC bands are not a course rule. " + cite(hhi.get("evidence_ids") or [])
        )
    definition = data.get("market_definition") or {}
    lines.append(f"Market definition: {definition.get('definition', 'missing')}.")
    missing = definition.get("missing_players") or []
    lines.append("Missing-player check: " + (", ".join(missing) if missing else "none named") + ".")
    lines += ["", "Key success factors implied by strong forces:", ""]
    for row in data.get("ksf") or []:
        lines.append(f"- {row['force']} ({row['label']}): " + "; ".join(row["ksf"]))
    axes = data.get("axes") or {}
    lines.append("")
    lines.append(
        f"Strategic groups use sector-specific axes, not customer segments: {axes.get('x')} × {axes.get('y')}."
    )
    for group in data.get("groups") or []:
        lines.append(f"- {group['name']}: {group.get('x')} / {group.get('y')} ({group.get('note', '')})")
    return "\n".join(lines)


def _capabilities(data: dict) -> str:
    lines = ["| Capability | Tag | Implication | Economic performance | Versus | As of |", "|---|---|---|---|---|---|"]
    for cap in data.get("capabilities", []):
        lines.append(
            f"| {cap.get('name', 'insufficient evidence')} | {cap.get('tag', 'insufficient evidence')} | "
            f"{cap.get('implication', 'insufficient evidence')} | {cap.get('economic_performance', 'insufficient evidence')} | "
            f"{', '.join(cap.get('vs') or [])} | {cap.get('as_of', '')} |"
        )
        lines.append(f"| | rebuild? {cap.get('can_rebuild')} | level {cap.get('level')} | | | {cite(cap.get('evidence_ids'))} |")
    drift = data.get("drift") or {}
    lines += ["", f"Strategic drift flag: {drift.get('flag')} {cite(drift.get('evidence_ids') or [])}."]
    return "\n".join(lines)


def _benchmark(data: dict) -> str:
    lines = [
        "Ratios and gaps, at two dates. A rival in another currency or another metric definition is excluded.",
        "",
    ]
    for table in data.get("metrics", []):
        if table.get("insufficient"):
            lines.append(f"**{table['metric']}.** Insufficient evidence.")
            continue
        lines.append(
            f"**{table['metric']}** ({table.get('unit', '')}, {table.get('years', ('', ''))[0]}–{table.get('years', ('', ''))[1]})."
        )
        lines.append("")
        lines.append("| Entity | Then | Now | Growth |")
        lines.append("|---|---|---|---|")
        lines.append(
            f"| Company | {table['company_then']:.4g} | {table['company_now']:.4g} | {table['company_growth']:.2%} |"
        )
        for rival in table.get("rivals", []):
            lines.append(f"| {rival['entity']} | {rival['then']:.4g} | {rival['now']:.4g} | {rival['growth']:.2%} |")
        lines.append("")
        gap = table.get("gap_vs_best")
        med = table.get("median")
        lines.append(
            f"Gap versus best ({table.get('best_entity')}): {gap:.4g}. "
            f"Gap versus the rival median ({med:.4g}): {table.get('gap_vs_median'):.4g}. "
            f"Direction of the gap: {table.get('trend')}. "
            f"Level ratio, latest over earliest: {table.get('level_ratio_then'):.3f} → {table.get('level_ratio_now'):.3f}. "
            + cite(table.get("evidence_ids") or [])
        )
        for ex in table.get("excluded") or []:
            lines.append(f"Excluded {ex['entity']}: {ex['reason']} {cite([ex['evidence_id']])}.")
        for name in table.get("missing") or []:
            lines.append(f"Kept with insufficient evidence (not dropped): {name}.")
        lines.append("")
    return "\n".join(lines)


def _saf(data: dict) -> str:
    lines = ["| Option | Suitability | Acceptability | Feasibility |", "|---|---|---|---|"]
    for opt in data.get("options", []):
        lines.append(f"| {opt['name']} | {opt['suitability']} | {opt['acceptability']} | {opt['feasibility']} |")
    lines += ["", "Shortlist: " + ", ".join(data.get("shortlist") or []) + "."]
    lines.append("Rejected: " + ", ".join(data.get("rejected") or []) + ".")
    lines.append("Ranking is by fails, then partials. Scores are not averaged.")
    for opt in data.get("options", []):
        numbers = opt.get("numbers") or {}
        if numbers.get("roce") is not None:
            lines.append(f"{opt['name']} ROCE {numbers['roce']:.2f}, payback {numbers.get('payback')} years. NPV: {numbers.get('npv')}.")
        elif numbers.get("npv"):
            lines.append(f"{opt['name']} NPV: {numbers['npv']}.")
    return "\n".join(lines)


def _stakeholders(data: dict) -> str:
    lines = ["| Stakeholder | Power | Attention | Quadrant | Action |", "|---|---|---|---|---|"]
    for row in data.get("stakeholders", []):
        lines.append(f"| {row['name']} | {row['power']} | {row['attention']} | {row['quadrant']} | {row['action']} |")
    lines += ["", f"CSR stance: **{data.get('stance')}** ({data.get('stance_matched_rows')} of 5 rows)."]
    gov = data.get("governance") or {}
    if gov:
        lines.append(f"Governance: {gov.get('claim', '')} {cite([gov['evidence_id']]) if gov.get('evidence_id') else ''}")
    return "\n".join(lines)


def _pestel(data: dict) -> str:
    lines = ["| Factor | Signal | Claim |", "|---|---|---|"]
    for row in data.get("factors", []):
        lines.append(f"| {row['factor']} | {row.get('signal', '')} | {row['claim']} |")
    lines += ["", "Pivotal variables (impact × uncertainty):", ""]
    for row in data.get("pivotal", []):
        lines.append(
            f"- {row['name']}: impact {row['impact']} × uncertainty {row['uncertainty']} = {row['score']}. "
            f"Direction: {row['direction']}. {row.get('effect_on_structure', '')}"
        )
    if data.get("dropped"):
        lines.append("")
        lines.append("Dropped:")
        for row in data["dropped"]:
            lines.append(f"- {row['name']} (score {row['score']}).")
    return "\n".join(lines)


def _corporate(data: dict) -> str:
    lines = ["| Move | Ansoff | Questionable motive |", "|---|---|---|"]
    for move in data.get("moves", []):
        lines.append(f"| {move.get('name', 'insufficient evidence')} | {move.get('ansoff', 'insufficient evidence')} | {move.get('questionable_motive')} |")
    lines += ["", "BCG, with the four limits printed beside it: " + "; ".join(data.get("bcg_limits") or []) + ".", ""]
    lines.append("| SBU | Relative share | Growth | Market growth | Quadrant | Action |")
    lines.append("|---|---|---|---|---|---|")
    for row in data.get("portfolio", []):
        lines.append(
            f"| {row['sbu']} | {row['relative_share']:.2f} | {row['growth_pct']:.2f}% | {row['market_growth_pct']:.2f}% | "
            f"{row['quadrant']} | {row['action']} |"
        )
    dev = data.get("development") or {}
    if dev:
        lines.append("")
        lines.append(
            f"Development method: urgency {dev.get('urgency')}, uncertainty {dev.get('uncertainty')}, "
            f"resources {dev.get('resources')} → **{dev.get('recommendation')}**."
        )
    parent = data.get("parenting") or {}
    if parent:
        lines.append(f"Parenting style: {parent.get('style')}.")
    gap = data.get("allocation_gap")
    if gap:
        lines.append(
            f"Stated {gap['metric']} {gap['stated']} versus actual {gap['actual']} "
            f"(difference {gap['difference']}). {cite(gap['evidence_ids'])}"
        )
    synergy = data.get("synergy") or {}
    if synergy.get("claim"):
        lines.append(f"Synergy: {synergy['claim']} {cite(synergy.get('evidence_ids') or [])}")
    ma = data.get("ma_option") or {}
    if ma.get("failure_evidence_ids"):
        lines.append(
            "The sources disagree on the acquisition failure rate, with a range from above 50% "
            f"to around 75% {cite(ma['failure_evidence_ids'])}, so this report does not adopt a single figure."
        )
    return "\n".join(lines)


def _csr(data: dict) -> str:
    lines = ["| Claim | Status | Trend | Judgement |", "|---|---|---|---|"]
    for claim in data.get("claims", []):
        lines.append(f"| {claim['claim']} | {claim['status']} | {claim['trend']} | {claim.get('judgement', '')} |")
    lines.append("")
    lines.append(data.get("human_judgement", ""))
    lines.append(f"Embedded in strategy or only in communications: {data.get('embedded')}.")
    return "\n".join(lines)


def _change(data: dict) -> str:
    lines = ["| Feature | Rating |", "|---|---|"]
    for row in data.get("features", []):
        lines.append(f"| {row['feature']} | {row['rating']} |")
    lines += ["", f"Style: **{data.get('style')}**. Type: {data.get('change_type')}. "
              f"Transformational-with-low-power flag: {data.get('transformational_flag')}."]
    def _label(item) -> str:
        if isinstance(item, str):
            return item
        if isinstance(item, dict):
            return str(item.get("name") or item.get("text") or "insufficient evidence")
        return "insufficient evidence"

    lines.append("Blockers: " + "; ".join(_label(x) for x in (data.get("blockers") or [])) + ".")
    lines.append("Facilitators: " + "; ".join(_label(x) for x in (data.get("facilitators") or [])) + ".")
    lines.append(f"Quick win: {data.get('quick_win', '')}")
    evidenced = [s["step"] for s in data.get("kotter") or [] if s.get("evidence_id")]
    lines.append("Kotter steps with evidence: " + (", ".join(evidenced) if evidenced else "none") + ".")
    return "\n".join(lines)


def _positioning(data: dict) -> str:
    lines = ["SBUs:"]
    for sbu in data.get("sbus", []):
        proposed = " (proposed, not confirmed by the user)" if sbu.get("proposed") else ""
        lines.append(f"- {sbu['name']}{proposed}: {sbu.get('justification', '')}")
    generic = data.get("generic_strategy") or {}
    lines.append(f"Generic strategy: {generic.get('choice', '')}.")
    errc = data.get("errc") or {}
    if errc:
        lines.append(
            f"ERRC: eliminate {errc.get('eliminate')}; reduce {errc.get('reduce')}; "
            f"raise {errc.get('raise')}; create {errc.get('create')}."
        )
    lines.append("")
    lines.append("| Entity | Year | Value | Price | Zone |")
    lines.append("|---|---|---|---|---|")
    for row in data.get("clock", []):
        lines.append(f"| {row['entity']} | {row.get('year')} | {row['value']} | {row['price']} | {row['zone']} |")
    capture = data.get("value_capture") or {}
    if capture and "firm_share" in capture:
        lines.append(
            f"Value split: created {capture['created']:.0f}, firm {capture['firm']:.0f}, "
            f"buyer {capture['buyer']:.0f}, firm share {capture['firm_share']:.2f}."
        )
    bm = data.get("business_model") or {}
    if bm:
        lines.append(f"Business model: creation — {bm.get('creation')} Configuration — {bm.get('configuration')} Capture — {bm.get('capture')}")
    return "\n".join(lines)


def _scenarios(data: dict) -> str:
    lines = [f"Forecast type: **{data.get('forecast')}** (top uncertainty {data.get('uncertainty')}).", ""]
    for row in data.get("scenarios", []):
        lines.append(f"- **{row['name']}.** {row.get('assumptions', '')} Impact: {row.get('impact', '')} "
                     f"Early warning: {row.get('early_warning', '')}.")
    lines.append("Robust: " + ", ".join(data.get("robust") or []) + ".")
    contingent = ", ".join(c["option"] for c in data.get("contingent") or [])
    lines.append("Contingent: " + contingent + ".")
    return "\n".join(lines)


def _gap(data: dict) -> str:
    lines = [f"Window: {data.get('window_years')} years.", ""]
    for row in data.get("metrics", []):
        lines.append(f"**{row['metric']}** actual {row['actual']} {row.get('unit', '')}.")
        for label, key in (("objective", "vs_objective"), ("own past", "vs_past"), ("peer", "vs_peer")):
            ref = row.get(key)
            if ref:
                lines.append(f"- Versus {label}: reference {ref['reference']}, gap {ref['gap']}.")
        if row.get("series"):
            series = ", ".join(f"{p['year']}:{p['value']}" for p in row["series"])
            lines.append(f"- Series: {series}.")
    return "\n".join(lines)


def _options(data: dict) -> str:
    lines = ["SWOT items come from upstream results.", ""]
    for row in data.get("swot", []):
        lines.append(f"- ({row.get('kind')}) {row.get('item')} ← {row.get('result_id')}")
    lines.append("")
    for opt in data.get("options", []):
        lines.append(f"- **{opt['name']}** [{opt.get('tows')} {opt.get('tows_label')}]. {opt.get('text', '')}")
    if data.get("rejected_without_upstream"):
        lines.append("Rejected with no upstream id: " + ", ".join(data["rejected_without_upstream"]))
    return "\n".join(lines)


def _purpose(data: dict) -> str:
    lines = ["| Rung | Statement | Stated vs evidenced | Level |", "|---|---|---|---|"]
    for row in data.get("statements", []):
        lines.append(f"| {row['label']} | {row['text']} | {row['stated_vs_evidenced']} | {row['level']} |")
    frery = data.get("frery") or {}
    lines += ["", f"Fréry — value: {frery.get('value', '')}",
              f"Fréry — imitation: {frery.get('imitation', '')}",
              f"Fréry — perimeter: {frery.get('perimeter', '')}"]
    return "\n".join(lines)


def _process(data: dict) -> str:
    lines = ["| Move | Kind | Year |", "|---|---|---|"]
    for row in data.get("moves", []):
        lines.append(f"| {row.get('name', 'insufficient evidence')} | {row.get('kind', '')} | {row.get('year', '')} |")
    lines.append("")
    lines.append(f"Style: {data.get('style')}.")
    return "\n".join(lines)


def _practice(data: dict) -> str:
    lines = ["| Actor | Role |", "|---|---|"]
    for row in data.get("actors", []):
        lines.append(f"| {row['actor']} | {row['role']} |")
    lines += ["", data.get("tool_role", ""), "", f"Issue-selling: {data.get('issue_selling', '')}"]
    lines.append("Bias risks: " + "; ".join(data.get("bias_risks") or []) + ".")
    return "\n".join(lines)


def _reasoning(ctx: Context) -> str:
    lines = ["## Reasoning", ""]
    drivers = ctx.notes.get("drivers") or {}
    if drivers:
        lines += ["### Pivotal drivers", ""]
        for row in drivers.get("kept") or []:
            lines.append(f"- Kept {row['name']}: impact {row['impact']} × uncertainty {row['uncertainty']} = {row['impact'] * row['uncertainty']}.")
        for row in drivers.get("dropped") or []:
            lines.append(f"- Dropped {row['name']}: {row.get('why_dropped', '')}.")
        lines += ["", "### Causal chain", ""]
        for link in drivers.get("chain") or []:
            lines.append(
                f"- {link.get('driver')} → {link.get('mechanism')} → {link.get('effect')} "
                f"[{link.get('status')}, {link.get('economic_quantity')}] {cite(link.get('evidence_ids') or [])}"
            )
        lines += ["", "### Counterfactuals", ""]
        for row in drivers.get("counterfactuals") or []:
            lines.append(f"- Remove {row['removed']}: {row['effect_on_thesis']}")
    bench = ctx.results.get("benchmark")
    if bench and "### Benchmark" not in "\n".join(lines):
        lines += ["", "### Benchmark", "", "The full ratio table is in the benchmark section above." if ctx.config.profile == "strategy-report"
                  else "", _benchmark(bench.data)]
    tensions = ctx.notes.get("tensions_shown") or []
    lines += ["", "### Tensions", ""]
    if not tensions:
        lines.append("No module conflict was detected.")
    for tension in tensions:
        lines.append(
            f"- **{tension['code']}** ({tension['module_a']} vs {tension['module_b']}). "
            f"{tension['claim_a']} / {tension['claim_b']} "
            f"Resolution: {tension.get('resolution') or tension.get('data_request')} "
            f"Effect on the thesis: {tension.get('effect_on_thesis', '')} {cite(tension.get('evidence_ids') or [])}"
        )
    lines += ["", "### Insights", ""]
    baseline = ctx.notes.get("insights_baseline")
    if baseline:
        lines.append(f"Baseline summary (subtracted): {baseline}")
        lines.append("")
    for card in ctx.notes.get("insights") or []:
        lines += [
            f"**Finding.** {card['finding']}",
            f"**Mechanism.** {card['mechanism']}",
            f"**So what.** {card['so_what']}",
            f"**Why now.** {card['why_now']}",
            f"**What would change my mind.** {card['change_my_mind']}",
            f"**Confidence.** {card['confidence']}. Differs from the baseline on: {card['difference']}.",
            "",
        ]
    for dropped in ctx.notes.get("insights_discarded") or []:
        lines.append("Discarded insight: " + "; ".join(dropped.get("problems") or []))
    lines += ["", "## Recommendations", "", "### Why we might be wrong", ""]
    if ctx.notes.get("tie"):
        lines.append("Suitability, acceptability and feasibility tie. The tool reports a tie, not a winner.")
    else:
        lines.append(ctx.notes.get("steelman") or "The case against the recommendation is insufficient evidence.")
    for cause in ctx.notes.get("premortem") or []:
        lines.append(f"- Pre-mortem: {cause['cause']} (mapped to {cause['mapped_to']}).")
    sens = ctx.notes.get("sensitivity") or {}
    if sens.get("insufficient"):
        lines.append("Sensitivity: insufficient evidence. Confidence is lowered because the sourced growth series is missing.")
    elif sens.get("growth_minus_20") is not None:
        lines.append(
            f"Sensitivity: growth at −20% is {sens['growth_minus_20']:.2%}; break-even growth is {sens['break_even_growth']:.2%}. "
            f"The recommendation survives: {sens['survives']}. It flips when {sens['flips_when']}"
        )
    for hit in ctx.notes.get("disconfirming") or []:
        lines.append(
            f"Disconfirming search `{hit['query']}` checked {hit.get('sources_checked', 0)} sources. "
            f"Found: {hit.get('found')} Material: {hit.get('material')}."
        )
    if not ctx.notes.get("disconfirming"):
        lines.append("No disconfirming search was logged.")
    conf = ctx.notes.get("confidence") or {}
    if conf:
        lines.append(f"Confidence: **{conf['level']}**. {conf['reason']}")
    for rec in ctx.notes.get("recommendations") or []:
        lines.append(
            f"- Action: {rec['action']}. Owner: {rec['owner']}. KPI: {rec['kpi']} = {rec['kpi_target']} by {rec['kpi_date']}. "
            f"Impact: {rec['impact']} Prerequisite: {rec['prerequisite']} Risk: {rec['risk']} Trigger: {rec['trigger']}."
        )
    return "\n".join(lines)


def _human(ctx: Context) -> str:
    lines = ["## Needs human judgement", "",
             "The tool does not decide the following. A person does.",
             ""]
    lines.append("- Whether each advantage is still sustainable next year.")
    lines.append("- Whether the recommended option would actually be executed well.")
    lines.append("- Whether a CSR gap is ambition-outpacing-delivery or deliberate greenwashing.")
    conf = (ctx.notes.get("confidence") or {}).get("level")
    if conf == "Low":
        lines.append("- The recommendation itself, because confidence is Low.")
    else:
        lines.append("- Any later recommendation whose confidence falls to Low.")
    lines += ["", ctx.notes.get("ai_footer", "")]
    return "\n".join(lines)


def _appendix(ctx: Context, lint: bool) -> str:
    lines = ["## Appendix", "", "### Assumptions and conventions", ""]
    for item in ctx.assumptions:
        lines.append(f"- Assumption: {item}")
    lines.append("")
    lines.append("What I could not verify:")
    for item in ctx.unverified:
        lines.append(f"- {item}")
    lines += ["", "Conventions (not course doctrine):", ""]
    for item in ctx.conventions:
        lines.append(f"- [CONVENTION] {item}")
    lines += ["", "## Verification ledger", ""]
    lines.append("| Claim | Check | Result | Load-bearing | Detail |")
    lines.append("|---|---|---|---|---|")
    for row in ctx.ledger:
        lines.append(f"| {row.claim_id} | {row.check} | {row.result} | {row.load_bearing} | {row.detail} |")
    disagreements = ctx.notes.get("disagreements") or []
    if disagreements:
        lines += ["", "Second-pass disagreements:", ""]
        for row in disagreements:
            lines.append(f"- {row['claim_id']}: {row['note']}")
    else:
        lines += ["", "Second pass: no deficiency beyond the strength of the cited sources."]
    lines += ["", "### Sources", ""]
    if ctx.notes.get("source_warning"):
        lines.append(ctx.notes["source_warning"])
        lines.append("")
    for source in ctx.sources.values():
        lines.append(f"- {source.id}. [{source.title}]({source.url})")
    lines += ["", "### Glossary", "",
              "English paraphrases of the textbook glossary. French verbatim definitions were not in the design spec, so only the French headword is stored. The slide governs scoring.",
              ""]
    lines.append("| English | French | Paraphrase | Page |")
    lines.append("|---|---|---|---|")
    for term in all_terms():
        lines.append(f"| {term['en']} | {term['fr']} | {term['en_paraphrase']} | {term['page']} |")
    if lint:
        lines += ["", "## Lint results", "",
                  "| Code | Status | Detail |", "|---|---|---|"]
        for row in summarise(ctx.flags):
            detail = " ".join(row["messages"]) if row["messages"] else "No finding."
            lines.append(f"| {row['code']} | {row['status']} | {detail} |")
    return "\n".join(lines)
