"""Small string helpers shared by scoring, lint, and verification."""
from __future__ import annotations

import re


def norm_ws(text: str) -> str:
    """Collapse whitespace. Quote match uses this and keeps case."""
    return re.sub(r"\s+", " ", text or "").strip()


def cite(ids: list[str] | tuple[str, ...] | None) -> str:
    """Render source ids. Blank ids are omitted so a missing citation is not printed as []."""
    return "".join(f"[{i}]" for i in (ids or []) if i)


def host_of(url: str) -> str:
    m = re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://([^/?#]+)", url or "")
    return (m.group(1) if m else "").lower().removeprefix("www.")


def same_site(a: str, b: str) -> bool:
    return host_of(a) == host_of(b)


def contains_number(text: str) -> bool:
    return bool(re.search(r"\d", text or ""))


DECISION_VERBS = (
    "should", "invest", "divest", "partner", "acquire", "build", "hold", "fund",
    "abandon", "pilot", "defer", "narrow", "exit", "enter", "keep", "shift",
    "monitor", "reject", "choose", "prioritise", "prioritize", "reallocate",
    "stop", "ally", "defend", "test",
)


def has_decision_verb(text: str) -> bool:
    low = (text or "").lower()
    return any(re.search(rf"\b{v}\b", low) for v in DECISION_VERBS)
