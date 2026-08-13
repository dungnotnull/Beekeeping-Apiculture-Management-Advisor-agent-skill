"""CLI entry point: ``python -m beekeep_advisor "<query>"``.

Prints the structured response envelope as JSON to stdout. Logs go to stderr.
"""

from __future__ import annotations

import argparse
import json
import sys

from .runner import Runner


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="beekeep_advisor",
        description="Beekeeping & Apiculture Management Advisor skill runtime.",
    )
    parser.add_argument("query", nargs="?", help="A beekeeping question to answer.")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON output.")
    parser.add_argument("--summary", action="store_true",
                        help="Print only the summary text (human-friendly).")
    parser.add_argument("--advisors", action="store_true", help="List registered advisors and exit.")
    parser.add_argument("--tools", action="store_true", help="List registered tool definitions and exit.")
    args = parser.parse_args()

    runner = Runner()

    if args.advisors:
        print("\n".join(runner.list_advisors()))
        return 0
    if args.tools:
        print(json.dumps(runner.tool_definitions(), indent=2))
        return 0
    if not args.query:
        parser.error("a query is required (or use --advisors/--tools)")

    env = runner.run(args.query)
    if args.summary:
        print(env["output"]["summary"])
    else:
        print(json.dumps(env, indent=2 if args.pretty else None, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
