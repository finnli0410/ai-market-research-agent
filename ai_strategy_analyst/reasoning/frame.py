"""R1. A decision question, a falsifiable thesis, and an issue tree."""
from __future__ import annotations

import re

from ..context import Branch, Flag, Frame, SubClaim

DOMAINS = ("investigative", "speculative", "productive", "interpretive", "subjective")


def question_problems(question: str, company: str = "") -> list[str]:
    problems = []
    q = question.strip()
    if re.match(r"(?i)^(what is|describe|explain|overview of)\b", q):
        problems.append("the question is answerable by a description")
    has_should = re.search(r"(?i)\bshould\b", q) is not None
    has_company = bool(company) and company.lower() in q.lower()
    if not has_should and not has_company:
        problems.append("no decision-maker")
    if not re.search(r"(?i)\b(or|versus|vs\.?)\b", q):
        problems.append("fewer than two options")
    if not re.search(r"(?i)\b(\d+\s*years?|by 20\d\d|over the next)\b", q):
        problems.append("no horizon")
    return problems


def frame_problems(frame: Frame, company: str = "") -> list[str]:
    problems = question_problems(frame.decision_question, company)
    # decision-maker was checked loosely above; a Should-question passes the company test
    if len(frame.sub_claims) < 3:
        problems.append("fewer than three sub-claims")
    for claim in frame.sub_claims:
        if not claim.metric or claim.threshold is None or claim.threshold == "":
            problems.append(f"sub-claim without a metric and threshold: {claim.text}")
        if not claim.kill:
            problems.append(f"sub-claim without a kill criterion: {claim.text}")
    if not frame.kill_criteria:
        problems.append("no kill criterion")
    names = [b.name for b in frame.issue_tree]
    if len(names) != len(set(names)):
        problems.append("issue-tree branch names are not mutually exclusive")
    domains = {b.domain for b in frame.issue_tree}
    missing = [d for d in DOMAINS if d not in domains]
    if missing:
        problems.append("issue tree misses question domains: " + ", ".join(missing))
    for branch in frame.issue_tree:
        if not branch.mapped_to:
            problems.append(f"branch '{branch.name}' maps to nothing")
    if not frame.thesis or len(frame.thesis.split()) < 5:
        problems.append("thesis does not take a side in a full sentence")
    return problems


def flags_for(frame: Frame | None, company: str = "") -> list[Flag]:
    if frame is None:
        return [Flag("P17", "error", "frame", "No thesis and no decision question.")]
    problems = frame_problems(frame, company)
    if not problems:
        return []
    return [Flag("P17", "error", "frame", "Unfalsifiable framing: " + "; ".join(problems))]


def propose_question(company: str, market: str, geography: str) -> str:
    return (
        f"Should {company} commit to a strategic move in the {market} in {geography} over the next 3 years, "
        f"or defer until the missing evidence is sourced?"
    )


def default_tree(company: str) -> list[Branch]:
    return [
        Branch("Known position", f"What is known about {company}'s economics versus named rivals, and which figures are missing?",
               "investigative", "gap"),
        Branch("Futures", "What if the two most uncertain pivotal variables move together?",
               "speculative", "scenarios"),
        Branch("Resources", "Now what resources and sequence does the preferred option require?",
               "productive", "saf"),
        Branch("Implications", "So what does the rival gap change in the decision?",
               "interpretive", "insights"),
        Branch("Unsaid interests", "Whose interest is missing from the stakeholder map, and which bias is ours?",
               "subjective", "stakeholders"),
    ]
