"""Shared records passed down the pipeline. Reasoning reads these, never raw web text."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Callable


@dataclass
class Evidence:
    id: str
    claim: str
    quote: str
    source_id: str
    value: float | str | None = None
    unit: str = ""
    year: int | None = None
    scope: str = "company"          # company | sector | generic
    level: str = "business"         # corporate | business | functional | network
    metric: str = ""
    entity: str = ""
    as_of: str = ""
    background: bool = False

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Evidence":
        return cls(**{k: d.get(k) for k in cls.__dataclass_fields__})


@dataclass
class Source:
    id: str
    title: str
    url: str
    text: str = ""
    kind: str = "web"

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Source":
        return cls(**{k: d.get(k) for k in cls.__dataclass_fields__})


@dataclass
class Flag:
    code: str
    severity: str          # error | warn | info
    module: str
    message: str

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Flag":
        return cls(**d)


@dataclass
class Conclusion:
    answer: str
    evidence: str
    implication: str
    action: str
    confidence: str
    what_would_change: str
    mechanism: str
    evidence_ids: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Conclusion":
        return cls(**d)


@dataclass
class Result:
    module: str
    title: str
    data: dict
    so_what: str
    evidence_ids: list[str] = field(default_factory=list)
    conclusion: Conclusion | None = None
    sector_specific: str = ""
    company_specific: str = ""
    why: str = ""

    def to_dict(self) -> dict:
        d = asdict(self)
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Result":
        c = d.get("conclusion")
        return cls(
            module=d["module"], title=d["title"], data=d.get("data") or {},
            so_what=d.get("so_what", ""), evidence_ids=list(d.get("evidence_ids") or []),
            conclusion=Conclusion.from_dict(c) if c else None,
            sector_specific=d.get("sector_specific", ""),
            company_specific=d.get("company_specific", ""),
            why=d.get("why", ""),
        )


@dataclass
class SubClaim:
    text: str
    metric: str
    threshold: float | str
    unit: str
    kill: str
    evidence_ids: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "SubClaim":
        return cls(**d)


@dataclass
class Branch:
    name: str
    question: str
    domain: str
    mapped_to: str

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Branch":
        return cls(**d)


@dataclass
class Frame:
    decision_question: str
    thesis: str
    sub_claims: list[SubClaim]
    kill_criteria: list[str]
    issue_tree: list[Branch]
    proposed: bool = False
    reframed: bool = False
    reframe_log: str = ""

    def to_dict(self) -> dict:
        return {
            "decision_question": self.decision_question,
            "thesis": self.thesis,
            "sub_claims": [c.to_dict() for c in self.sub_claims],
            "kill_criteria": list(self.kill_criteria),
            "issue_tree": [b.to_dict() for b in self.issue_tree],
            "proposed": self.proposed,
            "reframed": self.reframed,
            "reframe_log": self.reframe_log,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Frame":
        return cls(
            decision_question=d["decision_question"], thesis=d["thesis"],
            sub_claims=[SubClaim.from_dict(x) for x in d.get("sub_claims", [])],
            kill_criteria=list(d.get("kill_criteria", [])),
            issue_tree=[Branch.from_dict(x) for x in d.get("issue_tree", [])],
            proposed=d.get("proposed", False), reframed=d.get("reframed", False),
            reframe_log=d.get("reframe_log", ""),
        )


@dataclass
class ComputedNumber:
    """A number that appears in the report and must be re-derived from evidence."""
    id: str
    label: str
    value: float
    unit: str
    op: str
    inputs: dict
    evidence_ids: list[str]
    claim_id: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "ComputedNumber":
        return cls(**d)


@dataclass
class CheckRecord:
    claim_id: str
    check: str
    result: str
    detail: str
    source_id: str = ""
    load_bearing: bool = False

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "CheckRecord":
        return cls(**d)


@dataclass
class RunConfig:
    company: str
    market: str
    geography: str
    sbus: list[str] = field(default_factory=list)
    competitors: list[str] = field(default_factory=list)
    question: str | None = None
    docs: str | None = None
    profile: str = "strategy-report"
    demo: bool = False
    glossary_fr: bool = False
    only: str | None = None
    resume: bool = False
    out: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "RunConfig":
        return cls(**{k: d.get(k) for k in (
            "company", "market", "geography", "sbus", "competitors", "question",
            "docs", "profile", "demo", "glossary_fr", "only", "resume", "out")})


Fetcher = Callable[[str], "FetchResult"]


@dataclass
class FetchResult:
    status: int
    url: str
    final_url: str
    text: str
    error: str = ""


@dataclass
class Context:
    config: RunConfig
    evidence: list[Evidence] = field(default_factory=list)
    sources: dict[str, Source] = field(default_factory=dict)
    results: dict[str, Result] = field(default_factory=dict)
    frame: Frame | None = None
    flags: list[Flag] = field(default_factory=list)
    computed: list[ComputedNumber] = field(default_factory=list)
    ledger: list[CheckRecord] = field(default_factory=list)
    conventions: list[str] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    unverified: list[str] = field(default_factory=list)
    completed: list[str] = field(default_factory=list)
    extracted: dict[str, Any] = field(default_factory=dict)
    partial: bool = False
    demo: bool = False
    pages: dict[str, str] = field(default_factory=dict)   # url → refetched text
    notes: dict[str, Any] = field(default_factory=dict)

    def ev(self, eid: str) -> Evidence:
        for e in self.evidence:
            if e.id == eid:
                return e
        raise KeyError(eid)

    def evidence_map(self) -> dict[str, Evidence]:
        return {e.id: e for e in self.evidence}

    def add_flag(self, code: str, severity: str, module: str, message: str) -> Flag:
        flag = Flag(code, severity, module, message)
        self.flags.append(flag)
        return flag

    def to_dict(self) -> dict:
        return {
            "config": self.config.to_dict(),
            "evidence": [e.to_dict() for e in self.evidence],
            "sources": {k: v.to_dict() for k, v in self.sources.items()},
            "results": {k: v.to_dict() for k, v in self.results.items()},
            "frame": self.frame.to_dict() if self.frame else None,
            "flags": [f.to_dict() for f in self.flags],
            "computed": [c.to_dict() for c in self.computed],
            "ledger": [c.to_dict() for c in self.ledger],
            "conventions": list(self.conventions),
            "assumptions": list(self.assumptions),
            "unverified": list(self.unverified),
            "completed": list(self.completed),
            "extracted": self.extracted,
            "partial": self.partial,
            "demo": self.demo,
            "pages": dict(self.pages),
            "notes": _jsonable({k: v for k, v in self.notes.items() if k not in {"fetcher", "challenger"}}),
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Context":
        ctx = cls(config=RunConfig.from_dict(d["config"]))
        ctx.evidence = [Evidence.from_dict(x) for x in d.get("evidence", [])]
        ctx.sources = {k: Source.from_dict(v) for k, v in (d.get("sources") or {}).items()}
        ctx.results = {k: Result.from_dict(v) for k, v in (d.get("results") or {}).items()}
        ctx.frame = Frame.from_dict(d["frame"]) if d.get("frame") else None
        ctx.flags = [Flag.from_dict(x) for x in d.get("flags", [])]
        ctx.computed = [ComputedNumber.from_dict(x) for x in d.get("computed", [])]
        ctx.ledger = [CheckRecord.from_dict(x) for x in d.get("ledger", [])]
        ctx.conventions = list(d.get("conventions") or [])
        ctx.assumptions = list(d.get("assumptions") or [])
        ctx.unverified = list(d.get("unverified") or [])
        ctx.completed = list(d.get("completed") or [])
        ctx.extracted = d.get("extracted") or {}
        ctx.partial = bool(d.get("partial"))
        ctx.demo = bool(d.get("demo"))
        ctx.pages = dict(d.get("pages") or {})
        ctx.notes = d.get("notes") or {}
        return ctx


def _jsonable(obj: Any) -> Any:
    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    if isinstance(obj, dict):
        return {str(k): _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    return str(obj)


class ReportBlocked(RuntimeError):
    def __init__(self, flags: list[Flag]):
        self.flags = flags
        lines = [f"{f.code} ({f.module}): {f.message}" for f in flags]
        super().__init__("Report blocked:\n" + "\n".join(lines))
