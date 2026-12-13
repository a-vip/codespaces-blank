"""Command-line entry point for reproducible research runs."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ai_research_observatory import __version__
from ai_research_observatory.errors import ObservatoryError
from ai_research_observatory.pipeline import run_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-research",
        description="Run the version-controlled AI Research Observatory analysis plan.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="ingest configured sources and generate a report")
    run.add_argument("--catalog", type=Path, default=Path("config/sources.yml"))
    run.add_argument("--plan", type=Path, default=Path("config/research-plan.yml"))
    run.add_argument("--output", type=Path, default=Path("docs/reports"))
    run.add_argument(
        "--project-root",
        type=Path,
        default=Path("."),
        help="root used to resolve local source paths",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = run_pipeline(
            args.catalog,
            args.plan,
            args.project_root,
            args.output,
        )
    except ObservatoryError as exc:
        print(f"Research run failed: {exc}", file=sys.stderr)
        return 2
    print(
        f"Research run complete: {result['data_quality']['row_count']} rows; "
        f"reports written to {args.output / 'latest.md'} and {args.output / 'latest.json'}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
