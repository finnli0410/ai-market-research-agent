"""Backwards-compatible search helpers. Prefer ai_strategy_analyst.gather.search."""
from ai_strategy_analyst.gather.search import extract_text, parse_results
from ai_strategy_analyst.gather.search import read as _read
from ai_strategy_analyst.gather.search import search as _search


def search(query: str, limit: int = 6, timeout: float = 15):
    return [(hit.title, hit.url) for hit in _search(query, limit)]


def read(url: str, timeout: float = 15) -> str:
    return _read(url, timeout)


__all__ = ["extract_text", "parse_results", "search", "read"]
