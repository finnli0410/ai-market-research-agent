"""Deprecated demo. Use ``ai-strategy-analyst run --demo``."""
from ai_strategy_analyst.context import RunConfig
from ai_strategy_analyst.pipeline import run


def main() -> None:
    text, _ctx = run(RunConfig(
        company="Example Company", market="the relevant market", geography="unspecified", demo=True,
    ))
    print(text)


if __name__ == "__main__":
    main()
