"""Pluggable chat backend. The default is the repo's OpenAI-compatible client.

Environment (new names take precedence over the original RESEARCH_LLM_* names):
  STRATEGY_LLM_PROVIDER    default openai_compatible
  STRATEGY_LLM_API_KEY     or RESEARCH_LLM_API_KEY
  STRATEGY_LLM_BASE_URL    or RESEARCH_LLM_BASE_URL (default https://api.openai.com/v1)
  STRATEGY_LLM_MODEL       or RESEARCH_LLM_MODEL (default gpt-4o-mini)
  STRATEGY_LLM_TEMPERATURE a number, or "omit" / "none" to leave the field out.
                           If the server rejects temperature, the client retries once without it.
"""
from __future__ import annotations

import json
import os
import re
from typing import Protocol

import requests


class LLMNotConfigured(RuntimeError):
    pass


class ChatBackend(Protocol):
    name: str

    def chat_json(self, system: str, user: str, timeout: float = 120) -> dict: ...

    def chat_text(self, system: str, user: str, timeout: float = 120) -> str: ...


def env_first(*names: str, default: str | None = None) -> str | None:
    for name in names:
        value = os.getenv(name)
        if value:
            return value
    return default


def configured() -> bool:
    return bool(env_first("STRATEGY_LLM_API_KEY", "RESEARCH_LLM_API_KEY"))


def parse_json(content: str) -> dict:
    """Accept raw JSON or JSON wrapped in a ```json fence."""
    m = re.search(r"```(?:json)?\s*(.*?)```", content, re.S)
    return json.loads(m.group(1) if m else content)


class OpenAICompatibleBackend:
    """Current provider: any server that speaks the OpenAI chat-completions API."""

    name = "openai_compatible"

    def __init__(self, api_key: str | None = None, base_url: str | None = None, model: str | None = None):
        self.api_key = api_key if api_key is not None else env_first("STRATEGY_LLM_API_KEY", "RESEARCH_LLM_API_KEY")
        self.base_url = (base_url or env_first(
            "STRATEGY_LLM_BASE_URL", "RESEARCH_LLM_BASE_URL", default="https://api.openai.com/v1")).rstrip("/")
        self.model = model or env_first("STRATEGY_LLM_MODEL", "RESEARCH_LLM_MODEL", default="gpt-4o-mini")
        self.omit_temperature = False

    def temperature(self) -> float | None:
        """None means the request must not include temperature."""
        if self.omit_temperature:
            return None
        raw = (os.getenv("STRATEGY_LLM_TEMPERATURE") or "0.2").strip().lower()
        if raw in {"omit", "none", "off", ""}:
            return None
        return float(raw)

    def _post(self, body: dict, timeout: float):
        return requests.post(
            f"{self.base_url}/chat/completions", timeout=timeout,
            headers={"Authorization": f"Bearer {self.api_key}"}, json=body,
        )

    def _complete(self, system: str, user: str, timeout: float) -> str:
        if not self.api_key:
            raise LLMNotConfigured("Set STRATEGY_LLM_API_KEY (or RESEARCH_LLM_API_KEY) or pass --demo")
        body = {"model": self.model, "messages": [
            {"role": "system", "content": system}, {"role": "user", "content": user},
        ]}
        temp = self.temperature()
        if temp is not None:
            body["temperature"] = temp
        r = self._post(dict(body), timeout)
        if r.status_code == 400 and "temperature" in (r.text or "").lower() and "temperature" in body:
            self.omit_temperature = True
            body.pop("temperature", None)
            r = self._post(dict(body), timeout)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]

    def chat_text(self, system: str, user: str, timeout: float = 120) -> str:
        return self._complete(system, user, timeout)

    def chat_json(self, system: str, user: str, timeout: float = 120) -> dict:
        return parse_json(self._complete(system, user, timeout))


PROVIDERS: dict[str, type] = {"openai_compatible": OpenAICompatibleBackend}


def register_provider(name: str, cls: type) -> None:
    PROVIDERS[name] = cls


def get_backend() -> ChatBackend:
    name = os.getenv("STRATEGY_LLM_PROVIDER", "openai_compatible")
    if name not in PROVIDERS:
        known = ", ".join(sorted(PROVIDERS))
        raise LLMNotConfigured(f"Unknown STRATEGY_LLM_PROVIDER '{name}'. Known: {known}")
    return PROVIDERS[name]()


def chat_json(system: str, user: str, timeout: float = 120) -> dict:
    return get_backend().chat_json(system, user, timeout)
