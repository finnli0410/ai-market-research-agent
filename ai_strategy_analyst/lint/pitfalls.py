"""Automatic pitfall checks. Each one emits Flag{code, severity, module, message}."""
from __future__ import annotations

import re

from ..context import Context, Flag
from ..demo.fingerprints import FIXTURE_PHRASES
from ..reasoning.benchmark import RELATIVE_WORDS, sentence_has_ratio
from ..reasoning.conclude import validate_conclusion
from ..reasoning.frame import flags_for
from ..reasoning.insights import insight_problems

P_CODES = tuple(f"P{i}" for i in range(1, 25))

MODULE_KEYS = (
    "purpose", "pestel", "scenarios", "industry", "stakeholders", "capabilities",
    "positioning", "corporate", "process", "options", "gap", "saf", "csr", "change", "practice",
)


def _has(flags: list[Flag], code: str) -> bool:
    return any(f.code == code for f in flags)


def check_context(ctx: Context) -> list[Flag]:
    flags: list[Flag] = []
    flags += flags_for(ctx.frame, ctx.config.company)
    caps = ctx.results.get("capabilities")
    if caps:
        for cap in caps.data.get("capabilities", []):
            if cap.get("status") == "insufficient evidence":
                continue
            if not cap.get("valid_level"):
                flags.append(Flag(
                    "P1", "error", "capabilities",
                    f"VRIO for '{cap.get('name')}' needs level=capability, an as-of date, and named rivals. "
                    f"Got level={cap.get('level')!r}, as_of={cap.get('as_of')!r}, vs={cap.get('vs')!r}.",
                ))
    if not ctx.partial:
        for key in MODULE_KEYS:
            result = ctx.results.get(key)
            if result is None:
                flags.append(Flag("P5", "error", key, "Module did not run, so it has no so-what."))
                continue
            if not (result.sector_specific and result.company_specific and result.why):
                flags.append(Flag(
                    "P2", "warn", key,
                    "Every module needs one sector-specific statement, one company-specific statement, and a why.",
                ))
            if not result.so_what:
                flags.append(Flag("P5", "error", key, "Module has no so-what."))
        for key, result in ctx.results.items():
            if result and not result.so_what:
                if not _has(flags, "P5"):
                    flags.append(Flag("P5", "error", key, "Module has no so-what."))
    else:
        for key, result in ctx.results.items():
            if result and not result.so_what:
                flags.append(Flag("P5", "error", key, "Module has no so-what."))
    for item in ctx.evidence:
        if item.scope == "generic" and not item.background:
            flags.append(Flag("P2", "warn", "evidence", f"{item.id} is scoped generic outside the appendix."))
            break
    corporate = ctx.results.get("corporate")
    if corporate:
        synergy = corporate.data.get("synergy") or {}
        if synergy.get("claim") and not synergy.get("evidence_ids"):
            flags.append(Flag("P3", "warn", "corporate", "Synergy or parenting is claimed, not evidenced."))
        gap = corporate.data.get("allocation_gap")
        if gap and abs(gap["difference"]) > 0:
            flags.append(Flag(
                "P3", "warn", "corporate",
                f"Stated {gap['metric']} {gap['stated']} versus actual {gap['actual']} ({', '.join(gap['evidence_ids'])}).",
            ))
    csr = ctx.results.get("csr")
    if csr:
        for claim in csr.data.get("claims", []):
            if claim.get("status") == "stated only" or not claim.get("series") or claim.get("trend") == "insufficient evidence":
                flags.append(Flag(
                    "P4", "warn", "csr",
                    f"CSR claim '{claim['claim']}' is {claim.get('status')} with trend {claim.get('trend')}. "
                    "A person must judge ambition-outpacing-delivery versus deliberate greenwashing. The tool does not decide.",
                ))
    if not ctx.conventions or not ctx.assumptions or not ctx.unverified:
        flags.append(Flag("P6", "error", "report", "The report must list conventions, assumptions, and what could not be verified."))
    for item in ctx.evidence:
        if item.background or item.value is None:
            continue
        if isinstance(item.value, (int, float)) and (not item.unit or not item.year or not item.source_id):
            flags.append(Flag("P7", "error", "evidence", f"{item.id} is a number without unit, year, and source."))
            break
    positioning = ctx.results.get("positioning")
    if positioning:
        ev = ctx.evidence_map()
        for eid in positioning.evidence_ids:
            item = ev.get(eid)
            if item and item.level == "corporate":
                flags.append(Flag("P8", "warn", "positioning", f"{eid} is a corporate-level fact inside the SBU section."))
                break
        axes = (positioning.data.get("axes") or {})
        # axes live on the industry result; checked below
    industry = ctx.results.get("industry")
    if industry:
        axes = industry.data.get("axes") or {}
        if axes.get("generic"):
            flags.append(Flag("P18", "warn", "industry", "Strategic-group axes look generic. They must be specific to the sector."))
        groups = " ".join(str(g.get("note", "")) for g in industry.data.get("groups") or [])
        if re.search(r"segment", groups, re.I):
            flags.append(Flag("P8", "warn", "industry", "Strategic groups (companies) are mixed up with segments (customers)."))
        definition = industry.data.get("market_definition") or {}
        if isinstance(definition, str):
            definition = {"definition": definition}
        hhi = industry.data.get("hhi") or {}
        if hhi.get("value") is not None and not definition.get("definition"):
            flags.append(Flag("P9", "error", "industry", "HHI is reported without a market-definition record."))
        elif hhi.get("value") is not None and not definition.get("checked_missing_players", False):
            flags.append(Flag("P9", "error", "industry", "Market sizing has no missing-player check."))
        elif definition.get("missing_players"):
            flags.append(Flag(
                "P9", "warn", "industry",
                "Missing players named by the check: " + ", ".join(definition["missing_players"]),
            ))
        year = industry.data.get("latest_annual_report_year")
        as_of = str(industry.data.get("as_of") or "")
        if year and as_of and as_of.isdigit() and int(as_of) < int(year):
            flags.append(Flag("P11", "warn", "industry", f"Force scores are as of {as_of}, older than the {year} annual report."))
    if caps:
        year = (industry.data.get("latest_annual_report_year") if industry else None)
        for cap in caps.data.get("capabilities", []):
            as_of = str(cap.get("as_of") or "")
            if year and as_of.isdigit() and int(as_of) < int(year):
                flags.append(Flag("P11", "warn", "capabilities", f"VRIO for {cap['name']} is as of {as_of}."))
                break
    saf = ctx.results.get("saf")
    if saf:
        recs = ctx.notes.get("recommendations") or []
        if len(recs) > 4:
            flags.append(Flag("P10", "warn", "saf", "More than four recommendations. Prefer a few coherent actions."))
        for opt in saf.data.get("options", []):
            if opt["name"] in (saf.data.get("shortlist") or []) and not opt.get("evidence_ids"):
                flags.append(Flag("P10", "warn", "saf", f"{opt['name']} is recommended without S/A/F evidence."))
        if "options" in ctx.completed:
            needed = {"pestel", "scenarios", "industry", "stakeholders"}
            if not needed <= set(ctx.completed):
                flags.append(Flag("P12", "error", "options", "Options ran before M2–M5. Do not rush to an answer."))
        for opt in saf.data.get("options", []):
            if not opt.get("inorganic"):
                continue
            checks = opt.get("ma_checks") or {}
            missing = [name for name, eid in checks.items() if not eid]
            if missing:
                flags.append(Flag(
                    "P23", "warn", "saf",
                    f"Inorganic option '{opt['name']}' has no evidence yet on: " + "; ".join(missing),
                ))
    if not ctx.notes.get("ai_footer"):
        flags.append(Flag(
            "P13", "error", "report",
            "The footer must say what was machine-extracted and what still needs human judgement.",
        ))
    tensions = ctx.notes.get("tensions") or []
    for tension in tensions:
        if not tension.get("resolution") and not tension.get("data_request"):
            flags.append(Flag("P19", "error", "tensions", f"Unresolved tension {tension.get('code')} has no data request."))
    for card in ctx.notes.get("insights") or []:
        if insight_problems(card):
            flags.append(Flag("P20", "error", "insights", "An insight does not clear the baseline-subtraction test."))
            break
    for result in ctx.results.values():
        if result.conclusion is None:
            if not ctx.partial:
                flags.append(Flag("P21", "error", result.module, "Section has no conclusion."))
            continue
        problems = validate_conclusion(result.conclusion)
        if problems:
            flags.append(Flag("P21", "error", result.module, "Conclusion is an assertion: " + ", ".join(problems)))
    return flags


def fixture_leak_flags(text: str, demo: bool) -> list[Flag]:
    """Block a live report that still contains fixture copy, and any empty citation."""
    flags = []
    if re.search(r"\[\]", text):
        flags.append(Flag(
            "P24", "error", "report",
            "Empty citation [] is not allowed. A missing source must be written as insufficient evidence.",
        ))
    if demo:
        return flags
    lowered = text.lower()
    for phrase in FIXTURE_PHRASES:
        if phrase.lower() in lowered:
            flags.append(Flag(
                "P24", "error", "report",
                f"Live report contains fixture text ({phrase}). Demo copy is reachable only with --demo.",
            ))
    return flags


def scan_prose(text: str, rival_names: list[str]) -> list[Flag]:
    flags = []
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        if any(re.search(rf"\b{word}\b", sentence, re.I) for word in RELATIVE_WORDS):
            if not sentence_has_ratio(sentence, rival_names):
                flags.append(Flag(
                    "P14", "error", "benchmark",
                    "Relative claim without a ratio against a named rival: " + sentence[:180],
                ))
        if re.search(r"\b(merger|acquisition)s?\b", sentence, re.I) and re.search(r"fail", sentence, re.I):
            percents = re.findall(r"\d+(?:\.\d+)?\s*%", sentence)
            if percents and not re.search(r"\[E\d+", sentence):
                flags.append(Flag("P22", "error", "corporate", "An M&A failure rate is quoted without a source."))
            if len(set(percents)) == 1 and re.search(r"\b(50|75)\b", sentence) and "disagree" not in text.lower():
                flags.append(Flag(
                    "P22", "error", "corporate",
                    "A single M&A failure rate is used where the cited sources disagree.",
                ))
        if re.search(r"alliance with non-competitors", sentence, re.I):
            flags.append(Flag("P18", "warn", "corporate", "An alliance is between competitors. Non-competitors are a partnership."))
        if re.search(r"strategic groups?.{0,60}market segment", sentence, re.I):
            flags.append(Flag("P18", "warn", "industry", "Strategic group and market segment are different constructs."))
    if re.search(r"\b(50|75)\s*%", text) and re.search(r"fail", text, re.I):
        if "disagree" not in text.lower() and "range" not in text.lower():
            flags.append(Flag("P22", "error", "corporate", "Failure-rate sources disagree, but the report states one figure."))
    return flags


def summarise(flags: list[Flag]) -> list[dict]:
    rows = []
    for code in P_CODES:
        related = [f for f in flags if f.code == code]
        if any(f.severity == "error" for f in related):
            status = "fail"
        elif related:
            status = "warn"
        else:
            status = "pass"
        rows.append({
            "code": code,
            "status": status,
            "messages": [f.message for f in related],
        })
    return rows
