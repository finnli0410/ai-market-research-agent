"""Glossary lookup. The slide governs scoring; this file governs wording."""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import yaml

PATH = Path(__file__).with_name("terms.yaml")


@lru_cache(maxsize=1)
def all_terms() -> tuple[dict, ...]:
    data = yaml.safe_load(PATH.read_text(encoding="utf-8"))
    return tuple(data)


def terms_for(module: str) -> list[dict]:
    return [t for t in all_terms() if module in t.get("modules", [])]


def prompt_block(module: str) -> str:
    rows = terms_for(module)
    if not rows:
        return ""
    lines = ["Use these course definitions. They are paraphrases of the textbook glossary, not slide scoring rules."]
    for term in rows:
        lines.append(f"- {term['en']} ({term['fr']}, p.{term['page']}): {term['en_paraphrase']}")
    return "\n".join(lines)


def french_for(english: str) -> str | None:
    for term in all_terms():
        if term["en"].lower() == english.lower():
            return term["fr"]
    return None


def annotate_french(text: str) -> str:
    """Insert the French headword after the first use of each English term. Report stays English."""
    # Longer terms first so "Strategic planning" wins over a shorter fragment.
    terms = sorted(all_terms(), key=lambda t: len(t["en"]), reverse=True)
    used = set()
    for term in terms:
        en, fr = term["en"], term["fr"]
        if en.lower() in used:
            continue
        match = re.search(rf"\b{re.escape(en)}\b", text, flags=re.I)
        if not match:
            continue
        original = match.group(0)
        text = text[:match.start()] + f"{original} ({fr})" + text[match.end():]
        used.add(en.lower())
    return text
