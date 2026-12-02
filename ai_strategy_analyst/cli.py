"""One command: ai-strategy-analyst run ..."""
from __future__ import annotations

import argparse
import sys

from .context import ReportBlocked, RunConfig
from .llm import LLMNotConfigured, configured
from .pipeline import run
from .render.pdf import markdown_to_pdf


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ai-strategy-analyst",
        description="General-purpose strategy analysis. One command produces the chained report.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    run_p = sub.add_parser("run", help="run the full analysis")
    run_p.add_argument("--company", required=True)
    run_p.add_argument("--market", required=True)
    run_p.add_argument("--geo", required=True)
    run_p.add_argument("--sbu", action="append", default=[], help="repeat for each SBU")
    run_p.add_argument("--competitor", action="append", default=[], help="repeat for each named rival")
    run_p.add_argument("--question", default=None)
    run_p.add_argument("--docs", default=None, help="folder of documents to read")
    run_p.add_argument("--profile", choices=("strategy-report", "capstone"), default="strategy-report")
    run_p.add_argument("--out", default=None, help="write Markdown, or PDF when the path ends in .pdf")
    run_p.add_argument("--demo", action="store_true", help="offline fixture, no API key")
    run_p.add_argument("--resume", action="store_true", help="reload the cached run")
    run_p.add_argument("--only", default=None, help="stop after this module or reasoning stage")
    run_p.add_argument("--glossary-fr", action="store_true", help="add the French headword after the first use of each term")
    args = parser.parse_args(argv)
    if not args.demo and not args.resume and not configured():
        print("No LLM key set. Pass --demo for the offline fixture, or set STRATEGY_LLM_API_KEY.", file=sys.stderr)
        return 2
    config = RunConfig(
        company=args.company, market=args.market, geography=args.geo, sbus=list(args.sbu),
        competitors=list(args.competitor), question=args.question, docs=args.docs,
        profile=args.profile, demo=args.demo, glossary_fr=args.glossary_fr,
        only=args.only, resume=args.resume, out=args.out,
    )
    try:
        text, _ctx = run(config)
    except ReportBlocked as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except (LLMNotConfigured, FileNotFoundError, RuntimeError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if args.out and args.out.endswith(".pdf"):
        with open(args.out, "wb") as fh:
            fh.write(markdown_to_pdf(text))
    elif args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
