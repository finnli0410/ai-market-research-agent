"""Deprecated. The staged pipeline lives in ai_strategy_analyst.pipeline."""
from ai_strategy_analyst.context import RunConfig
from ai_strategy_analyst.pipeline import run as run_pipeline


def run(subject: str, demo: bool = True, sample: str = ""):
    text, ctx = run_pipeline(RunConfig(
        company=subject, market=subject, geography="unspecified", demo=demo or not sample,
    ))
    return text, ctx
