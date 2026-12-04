"""Command-line entry point for AquaStock."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import __version__
from .calculator import analyze_stocking, validate_inputs
from .data import DEFAULT_CATALOG
from .errors import InputError
from .explain import (
    DEFAULT_BASE_URL,
    DEFAULT_MODEL,
    DEFAULT_TIMEOUT,
    build_prompt,
    request_explanation,
)
from .models import Analysis, Schedule
from .report import (
    render_json,
    render_markdown,
    render_species_json,
    render_species_markdown,
    render_species_text,
    render_text,
)
from .schedule import build_schedule
from .stock import parse_stock_entries

DESCRIPTION = """\
Plan a beginner freshwater aquarium from tank volume, filter GPH, and species.
AquaStock estimates bioload, flags temperature/pH/temperament conflicts, and
builds a water-change and testing schedule. Markdown and JSON exports are built in.
Education only; not veterinary advice.
"""

EPILOG = """\
examples:
  aquastock --gallons 29 --filter-gph 150 --temp 77 \\
    --stock "neon tetra=10" --stock "bronze cory=6" --stock "honey gourami=1"

  aquastock --gallons 20 --filter-gph 100 --stock "zebra danio=6" \\
    --new-tank --weeks 6 --markdown plan.md --json plan.json

  aquastock --gallons 29 --filter-gph 150 --stock "neon tetra=8" \\
    --stock "betta=1" --explain

  aquastock --list-species
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aquastock",
        description=DESCRIPTION,
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--gallons", type=float, help="Tank volume in US gallons.")
    parser.add_argument(
        "--filter-gph",
        type=float,
        default=None,
        help="Filter flow in gallons per hour. Defaults to an assumed 5x turnover.",
    )
    parser.add_argument(
        "--stock",
        action="append",
        default=[],
        metavar="SPECIES=COUNT",
        help=(
            'Species and count, repeatable. Examples: --stock "neon tetra=8", '
            '--stock "bronze cory x 6", or --stock "betta".'
        ),
    )
    parser.add_argument(
        "--temp",
        type=float,
        default=None,
        help="Target temperature in F. Defaults to the middle of the shared range.",
    )
    parser.add_argument(
        "--ph",
        type=float,
        default=None,
        help="Target pH. Defaults to the middle of the shared range.",
    )
    parser.add_argument("--weeks", type=int, default=4, help="Schedule length in weeks (1-52).")
    parser.add_argument(
        "--new-tank",
        action="store_true",
        help="Use a fish-in cycling schedule with daily ammonia/nitrite testing.",
    )
    parser.add_argument(
        "--format",
        dest="output_format",
        choices=("text", "markdown", "json"),
        default="text",
        help="Format written to stdout or --output (default: text).",
    )
    parser.add_argument("--output", metavar="PATH", help="Write the selected format to a file.")
    parser.add_argument("--markdown", metavar="PATH", help="Also write a Markdown report.")
    parser.add_argument("--json", metavar="PATH", help="Also write a JSON report.")
    parser.add_argument(
        "--explain",
        action="store_true",
        help="Ask an OpenAI-compatible endpoint for a plain-English explanation.",
    )
    parser.add_argument(
        "--llm-base",
        default=os.environ.get("AQUASTOCK_LLM_BASE") or DEFAULT_BASE_URL,
        help=f"OpenAI-compatible base URL (default: {DEFAULT_BASE_URL}).",
    )
    parser.add_argument(
        "--llm-model",
        default=os.environ.get("AQUASTOCK_LLM_MODEL") or DEFAULT_MODEL,
        help=f"Model name (default: {DEFAULT_MODEL}).",
    )
    parser.add_argument(
        "--llm-timeout",
        type=float,
        default=DEFAULT_TIMEOUT,
        help=f"Explanation request timeout in seconds (default: {DEFAULT_TIMEOUT:g}).",
    )
    parser.add_argument(
        "--list-species",
        action="store_true",
        help="Print the built-in species table and exit.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def _render_species(output_format: str) -> str:
    if output_format == "json":
        return render_species_json(DEFAULT_CATALOG)
    if output_format == "markdown":
        return render_species_markdown(DEFAULT_CATALOG)
    return render_species_text(DEFAULT_CATALOG)


def _render_report(
    output_format: str,
    analysis: Analysis,
    schedule: Schedule,
    explanation: str | None,
    explanation_error: str | None,
) -> str:
    if output_format == "json":
        return render_json(analysis, schedule, explanation, explanation_error)
    if output_format == "markdown":
        return render_markdown(analysis, schedule, explanation, explanation_error)
    return render_text(analysis, schedule, explanation, explanation_error)


def _write_file(path: str, content: str) -> None:
    destination = Path(path)
    try:
        destination.write_text(content.rstrip() + "\n", encoding="utf-8")
    except OSError as exc:
        raise InputError(f"Could not write '{destination}': {exc}") from exc


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list_species:
        content = _render_species(args.output_format)
        try:
            if args.output:
                _write_file(args.output, content)
            else:
                print(content)
        except InputError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        return 0

    if args.gallons is None:
        print("error: --gallons is required unless --list-species is used.", file=sys.stderr)
        return 2

    try:
        validate_inputs(
            gallons=args.gallons,
            filter_gph=args.filter_gph,
            temp_f=args.temp,
            ph=args.ph,
            weeks=args.weeks,
        )
        requests = parse_stock_entries(args.stock)
        analysis = analyze_stocking(
            gallons=args.gallons,
            requests=requests,
            filter_gph=args.filter_gph,
            temp_f=args.temp,
            ph=args.ph,
        )
        schedule = build_schedule(analysis, weeks=args.weeks, new_tank=args.new_tank)
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    explanation: str | None = None
    explanation_error: str | None = None
    if args.explain:
        prompt = build_prompt(analysis, schedule)
        api_key = os.environ.get("AQUASTOCK_API_KEY")
        result = request_explanation(
            prompt,
            base_url=args.llm_base,
            model=args.llm_model,
            timeout=args.llm_timeout,
            api_key=api_key,
        )
        if result.ok:
            explanation = result.text
        else:
            explanation_error = result.error

    try:
        rendered = _render_report(
            args.output_format, analysis, schedule, explanation, explanation_error
        )
        if args.markdown:
            _write_file(
                args.markdown,
                render_markdown(analysis, schedule, explanation, explanation_error),
            )
        if args.json:
            _write_file(
                args.json,
                render_json(analysis, schedule, explanation, explanation_error),
            )
        if args.output:
            _write_file(args.output, rendered)
        else:
            print(rendered)
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    return 0
