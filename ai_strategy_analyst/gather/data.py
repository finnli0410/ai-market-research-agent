"""Optional paid data adapter. It stays off unless both env vars are set.

  STRATEGY_DATA_API_KEY
  STRATEGY_DATA_BASE_URL   example: a Financial Modeling Prep compatible host

The tool never invents a vendor call when the key is absent.
"""
from __future__ import annotations

import os
from typing import Any

import requests


def configured() -> bool:
    return bool(os.getenv("STRATEGY_DATA_API_KEY") and os.getenv("STRATEGY_DATA_BASE_URL"))


def fetch_company_metrics(company: str, timeout: float = 20) -> dict[str, Any] | None:
    if not configured():
        return None
    base = os.environ["STRATEGY_DATA_BASE_URL"].rstrip("/")
    key = os.environ["STRATEGY_DATA_API_KEY"]
    r = requests.get(
        f"{base}/profile", timeout=timeout,
        params={"company": company},
        headers={"Authorization": f"Bearer {key}"},
    )
    r.raise_for_status()
    return r.json()
