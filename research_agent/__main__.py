"""Deprecated entry point. Use ``ai-strategy-analyst run``."""
import sys

from ai_strategy_analyst.cli import main as new_main


def main(argv: list[str] | None = None) -> int:
    print("research_agent has moved to ai-strategy-analyst. This command forwards a demo run.", file=sys.stderr)
    argv = list(sys.argv[1:] if argv is None else argv)
    subject = "the company"
    demo = "--demo" in argv
    out = None
    if "--out" in argv:
        out = argv[argv.index("--out") + 1]
    positionals = [a for a in argv if not a.startswith("--") and a != out]
    if positionals:
        subject = positionals[0]
    forwarded = ["run", "--company", subject, "--market", subject, "--geo", "unspecified"]
    if demo or "--demo" in argv:
        forwarded.append("--demo")
    if out:
        forwarded += ["--out", out]
    return new_main(forwarded)


if __name__ == "__main__":
    raise SystemExit(main())
