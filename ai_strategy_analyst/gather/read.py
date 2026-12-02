"""Fetch a URL again for the verification gate. Demo pages never touch the network."""
from __future__ import annotations

import requests

from ..context import FetchResult
from ..textutil import host_of
from .search import UA, extract_text


def http_fetch(url: str, timeout: float = 15) -> FetchResult:
    try:
        r = requests.get(url, headers=UA, timeout=timeout, allow_redirects=True)
    except requests.RequestException as exc:
        return FetchResult(0, url, url, "", str(exc))
    ctype = r.headers.get("content-type", "")
    text = extract_text(r.text) if "html" in ctype or r.text.lstrip().startswith("<") else r.text[:20000]
    return FetchResult(r.status_code, url, r.url, text)


def fixture_fetcher(pages: dict[str, str]):
    def fetch(url: str) -> FetchResult:
        if url not in pages:
            return FetchResult(404, url, url, "", "not in fixture")
        return FetchResult(200, url, url, pages[url])
    return fetch


def redirected_unrelated(result: FetchResult) -> bool:
    if not result.final_url or result.final_url == result.url:
        return False
    return host_of(result.final_url) != host_of(result.url)
