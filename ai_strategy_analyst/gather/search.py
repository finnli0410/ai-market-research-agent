"""Pluggable search. Free DuckDuckGo HTML is the default, with retries and fallbacks.

Paid adapters run only when their API key is set:
  TAVILY_API_KEY, SERPER_API_KEY, BRAVE_API_KEY.
Set STRATEGY_SEARCH_PROVIDER to force one provider (duckduckgo, wikipedia, tavily, serper, brave).
Results are cached under STRATEGY_CACHE_DIR (default .cache/ai-strategy-analyst).
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import requests

UA = {"User-Agent": "Mozilla/5.0 (ai-strategy-analyst; research)"}
_RESULT = re.compile(r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', re.S)
_TAG = re.compile(r"<[^>]+>")


def _clean_url(href: str) -> str:
    if "uddg=" in href:
        return unquote(parse_qs(urlparse(href).query).get("uddg", [href])[0])
    return href


def parse_results(page: str, limit: int) -> list[tuple[str, str]]:
    out = []
    for href, title in _RESULT.findall(page):
        out.append((html.unescape(_TAG.sub("", title)).strip(), _clean_url(html.unescape(href))))
        if len(out) >= limit:
            break
    return out


def extract_text(page: str, max_chars: int = 8000) -> str:
    page = re.sub(r"(?is)<(script|style|nav|footer|header).*?</\1>", " ", page)
    text = html.unescape(_TAG.sub(" ", page))
    return re.sub(r"\s+", " ", text).strip()[:max_chars]


@dataclass
class SearchHit:
    title: str
    url: str
    provider: str


class SearchError(RuntimeError):
    pass


class DuckDuckGoProvider:
    name = "duckduckgo"

    def search(self, query: str, limit: int, timeout: float = 15) -> list[SearchHit]:
        r = requests.post("https://html.duckduckgo.com/html/", data={"q": query}, headers=UA, timeout=timeout)
        r.raise_for_status()
        return [SearchHit(t, u, self.name) for t, u in parse_results(r.text, limit)]


class WikipediaProvider:
    """Free fallback. OpenSearch needs no key."""

    name = "wikipedia"

    def search(self, query: str, limit: int, timeout: float = 15) -> list[SearchHit]:
        r = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={"action": "opensearch", "search": query, "limit": str(limit), "namespace": "0", "format": "json"},
            headers=UA, timeout=timeout,
        )
        r.raise_for_status()
        payload = r.json()
        titles, _desc, urls = payload[1], payload[2], payload[3]
        return [SearchHit(t, u, self.name) for t, u in zip(titles, urls)][:limit]


class TavilyProvider:
    name = "tavily"

    def __init__(self, api_key: str):
        self.api_key = api_key

    def search(self, query: str, limit: int, timeout: float = 20) -> list[SearchHit]:
        r = requests.post(
            "https://api.tavily.com/search", timeout=timeout,
            json={"api_key": self.api_key, "query": query, "max_results": limit},
        )
        r.raise_for_status()
        return [SearchHit(h.get("title") or h.get("url", ""), h["url"], self.name)
                for h in r.json().get("results", []) if h.get("url")][:limit]


class SerperProvider:
    name = "serper"

    def __init__(self, api_key: str):
        self.api_key = api_key

    def search(self, query: str, limit: int, timeout: float = 20) -> list[SearchHit]:
        r = requests.post(
            "https://google.serper.dev/search", timeout=timeout,
            headers={"X-API-KEY": self.api_key, "Content-Type": "application/json"},
            json={"q": query, "num": limit},
        )
        r.raise_for_status()
        organic = r.json().get("organic", [])
        return [SearchHit(h.get("title") or h["link"], h["link"], self.name) for h in organic if h.get("link")][:limit]


class BraveProvider:
    name = "brave"

    def __init__(self, api_key: str):
        self.api_key = api_key

    def search(self, query: str, limit: int, timeout: float = 20) -> list[SearchHit]:
        r = requests.get(
            "https://api.search.brave.com/res/v1/web/search", timeout=timeout,
            headers={"X-Subscription-Token": self.api_key, "Accept": "application/json"},
            params={"q": query, "count": str(limit)},
        )
        r.raise_for_status()
        web = (r.json().get("web") or {}).get("results", [])
        return [SearchHit(h.get("title") or h["url"], h["url"], self.name) for h in web if h.get("url")][:limit]


def paid_providers() -> list:
    found = []
    if os.getenv("TAVILY_API_KEY"):
        found.append(TavilyProvider(os.environ["TAVILY_API_KEY"]))
    if os.getenv("SERPER_API_KEY"):
        found.append(SerperProvider(os.environ["SERPER_API_KEY"]))
    if os.getenv("BRAVE_API_KEY"):
        found.append(BraveProvider(os.environ["BRAVE_API_KEY"]))
    return found


def default_providers() -> list:
    """Free providers always remain available. Paid ones join only when a key is set."""
    forced = os.getenv("STRATEGY_SEARCH_PROVIDER")
    free = [DuckDuckGoProvider(), WikipediaProvider()]
    if forced:
        pool = {p.name: p for p in free + paid_providers()}
        if forced not in pool:
            raise SearchError(
                f"STRATEGY_SEARCH_PROVIDER={forced} is not available. "
                "Paid providers need their API key in the environment."
            )
        rest = [p for p in free if p.name != forced]
        return [pool[forced], *rest]
    # Keys opt in. Paid providers are tried after the free default returns nothing.
    return free + paid_providers()


class FileCache:
    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, query: str) -> Path:
        digest = hashlib.sha256(query.encode()).hexdigest()[:20]
        return self.root / f"{digest}.json"

    def get(self, query: str) -> list[SearchHit] | None:
        path = self._path(query)
        if not path.exists():
            return None
        data = json.loads(path.read_text())
        return [SearchHit(**h) for h in data]

    def put(self, query: str, hits: list[SearchHit]) -> None:
        self._path(query).write_text(json.dumps([h.__dict__ for h in hits]))


def cache_dir() -> Path:
    return Path(os.getenv("STRATEGY_CACHE_DIR", ".cache/ai-strategy-analyst")) / "search"


def search(query: str, limit: int = 6, providers: list | None = None,
           cache: FileCache | None = None, sleeper=time.sleep, attempts: int = 3) -> list[SearchHit]:
    store = cache if cache is not None else FileCache(cache_dir())
    cached = store.get(query)
    if cached is not None:
        return cached[:limit]
    last_error: Exception | None = None
    for provider in providers if providers is not None else default_providers():
        for attempt in range(attempts):
            try:
                hits = provider.search(query, limit)
                if hits:
                    store.put(query, hits)
                    return hits
                break
            except (requests.RequestException, ValueError, KeyError, TimeoutError, OSError) as exc:
                last_error = exc
                if attempt + 1 < attempts:
                    sleeper(0.2 * (2 ** attempt))
    if last_error and not (providers if providers is not None else []):
        return []
    return []


def search_broad(query: str, limit: int = 5, providers: list | None = None,
                 cache: FileCache | None = None, sleeper=time.sleep, attempts: int = 3) -> list[SearchHit]:
    """Ask every configured provider and merge the hits.

    Paid adapters are included whenever their API key is set. They are not held
    back until the free providers return nothing.
    """
    store = cache if cache is not None else FileCache(cache_dir())
    cached = store.get("broad:" + query)
    if cached is not None:
        return cached[:limit]
    found: list[SearchHit] = []
    seen = set()
    pool = providers if providers is not None else default_providers()
    for provider in pool:
        hits: list[SearchHit] = []
        for attempt in range(attempts):
            try:
                hits = provider.search(query, limit)
                break
            except (requests.RequestException, ValueError, KeyError, TimeoutError, OSError):
                if attempt + 1 < attempts:
                    sleeper(0.2 * (2 ** attempt))
        for hit in hits:
            if hit.url in seen:
                continue
            seen.add(hit.url)
            found.append(hit)
    if found:
        store.put("broad:" + query, found)
    return found[: max(limit, len(found))]


def read(url: str, timeout: float = 15) -> str:
    try:
        r = requests.get(url, headers=UA, timeout=timeout)
        r.raise_for_status()
        return extract_text(r.text)
    except requests.RequestException:
        return ""
