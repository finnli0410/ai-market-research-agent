"""Backwards-compatible LLM client. Prefer ai_strategy_analyst.llm."""
from ai_strategy_analyst.llm import LLMNotConfigured, chat_json, configured, parse_json

__all__ = ["LLMNotConfigured", "chat_json", "configured", "parse_json"]
