"""Render AquaStock analyses as text, Markdown, or JSON."""

from __future__ import annotations

import json
import textwrap

from . import __version__
from .data import SpeciesCatalog
from .models import Analysis, Schedule

DISCLAIMER = (
    "Education only. AquaStock is a planning estimate, not veterinary advice "
    "and not a replacement for a liquid test kit. Fish health depends on cycling, "
    "temperature stability, water changes, and observation."
)


def _wrap(text: str, indent: str = "  ") -> str:
    return textwrap.fill(
        text,
        width=88,
        initial_indent=indent,
        subsequent_indent=indent,
        break_long_words=False,
        break_on_hyphens=False,
    )


def _temp_text(analysis: Analysis) -> str:
    if analysis.temp_overlap is None:
        return "no shared range (see finding above)"
    low, high = analysis.temp_overlap
    target = (
        f"{analysis.target_temp_f:g} F"
        if analysis.target_temp_f is not None
        else "not available"
    )
    return f"target {target} (shared range {low:g}-{high:g} F)"


def _ph_text(analysis: Analysis) -> str:
    if analysis.ph_overlap is None:
        return "no shared range (see finding above)"
    low, high = analysis.ph_overlap
    target = f"{analysis.target_ph:g}" if analysis.target_ph is not None else "not available"
    return f"target {target} (shared range {low:g}-{high:g})"


def _change_text(week) -> str:
    if week.changes > 1:
        return (
            f"{week.changes} x {week.percent}% changes "
            f"({week.total_gallons:g} gal total, {week.gallons_per_change:g} gal each)"
        )
    return f"{week.percent}% change ({week.gallons_per_change:g} gal)"


def build_payload(
    analysis: Analysis,
    schedule: Schedule,
    explanation: str | None = None,
    explanation_error: str | None = None,
) -> dict:
    """Return a stable, serializable report dictionary."""
    payload = {
        "schema_version": 1,
        "tool": {
            "name": "AquaStock",
            "version": __version__,
            "author": "Asdale Dynamics, LLC",
            "education_only": True,
        },
        "tank": {
            "gallons": analysis.gallons,
            "filter_gph": analysis.filter_gph,
            "filter_assumed": analysis.filter_assumed,
            "turnover_per_hour": analysis.turnover_per_hour,
            "capacity_units": analysis.capacity_units,
        },
        "stocking": [
            {
                "key": line.species.key,
                "name": line.species.name,
                "scientific_name": line.species.scientific_name,
                "count": line.count,
                "adult_size_in": line.species.adult_size_in,
                "load_per_fish_units": line.load_per_fish,
                "total_load_units": line.total_load,
            }
            for line in analysis.lines
        ],
        "bioload": {
            "total_units": analysis.total_load,
            "capacity_units": analysis.capacity_units,
            "percent": analysis.load_percent,
            "status": analysis.load_status,
            "status_code": analysis.load_status_code,
        },
        "water": {
            "temperature": {
                "target_f": analysis.target_temp_f,
                "shared_min_f": analysis.temp_overlap[0] if analysis.temp_overlap else None,
                "shared_max_f": analysis.temp_overlap[1] if analysis.temp_overlap else None,
            },
            "ph": {
                "target": analysis.target_ph,
                "shared_min": analysis.ph_overlap[0] if analysis.ph_overlap else None,
                "shared_max": analysis.ph_overlap[1] if analysis.ph_overlap else None,
            },
        },
        "findings": [
            {"severity": item.severity, "code": item.code, "message": item.message}
            for item in analysis.findings
        ],
        "status": {"label": analysis.status, "code": analysis.status_code},
        "schedule": {
            "new_tank": schedule.new_tank,
            "nitrate_target_ppm": schedule.nitrate_target_ppm,
            "weeks": [
                {
                    "week": week.week,
                    "water_change_percent": week.percent,
                    "changes": week.changes,
                    "gallons_per_change": week.gallons_per_change,
                    "total_gallons": week.total_gallons,
                    "tests": list(week.tests),
                    "note": week.note,
                }
                for week in schedule.weeks
            ],
        },
        "explanation": explanation,
        "explanation_error": explanation_error,
        "disclaimer": DISCLAIMER,
    }
    return payload


def render_json(
    analysis: Analysis,
    schedule: Schedule,
    explanation: str | None = None,
    explanation_error: str | None = None,
) -> str:
    return json.dumps(
        build_payload(analysis, schedule, explanation, explanation_error),
        indent=2,
        ensure_ascii=False,
    )


def render_text(
    analysis: Analysis,
    schedule: Schedule,
    explanation: str | None = None,
    explanation_error: str | None = None,
) -> str:
    lines: list[str] = [
        f"AquaStock {__version__} - freshwater stocking report",
        "=" * 52,
        _wrap(DISCLAIMER),
        "",
        "TANK",
        f"  Volume: {analysis.gallons:g} gallons",
    ]
    if analysis.filter_assumed:
        lines.append(
            f"  Filter: {analysis.filter_gph:g} GPH assumed "
            f"({analysis.turnover_per_hour:.2f}x turnover)"
        )
    else:
        lines.append(
            f"  Filter: {analysis.filter_gph:g} GPH "
            f"({analysis.turnover_per_hour:.2f}x turnover)"
        )
    lines.append(f"  Bioload capacity: {analysis.capacity_units:g} units")
    lines.append("")

    lines.append("STOCKING")
    if analysis.lines:
        width = max(len(line.species.name) for line in analysis.lines)
        for line in analysis.lines:
            lines.append(
                f"  {line.species.name:<{width}}  {line.count:>3} x "
                f"{line.load_per_fish:>5.2f} = {line.total_load:>6.2f}"
            )
    fish_count = sum(line.count for line in analysis.lines)
    lines.append(
        f"  TOTAL: {fish_count} fish, {len(analysis.lines)} species - "
        f"{analysis.total_load:g}/{analysis.capacity_units:g} units "
        f"({analysis.load_percent:.1f}%) - {analysis.load_status}"
    )
    lines.append("")

    lines.append("WATER PARAMETERS")
    lines.append(f"  Temperature: {_temp_text(analysis)}")
    lines.append(f"  pH: {_ph_text(analysis)}")
    lines.append("")

    lines.append("FINDINGS")
    if analysis.findings:
        for finding in analysis.findings:
            lines.append(f"  [{finding.label}] {finding.message}")
    else:
        lines.append("  No load, water-parameter, or compatibility issues detected.")
    lines.append("")

    if explanation is not None:
        lines.append("PLAIN-ENGLISH EXPLANATION")
        lines.append(_wrap(explanation))
        lines.append("")
    elif explanation_error is not None:
        lines.append("PLAIN-ENGLISH EXPLANATION")
        lines.append(_wrap(f"Not available: {explanation_error}"))
        lines.append("")

    tank_type = "new / cycling tank" if schedule.new_tank else "established tank"
    label = "WATER-CHANGE & TESTING PLAN"
    lines.append(f"{label} ({len(schedule.weeks)} weeks, {tank_type})")
    for week in schedule.weeks:
        lines.append(
            f"  Week {week.week}: {_change_text(week)} - test "
            f"{', '.join(week.tests)}"
        )
        lines.append(_wrap(week.note, indent="    "))
    lines.append(
        f"  Nitrate target: keep below {schedule.nitrate_target_ppm} ppm. "
        "Increase the change size if nitrate keeps rising."
    )
    lines.append("")
    lines.append(f"Overall: {analysis.status}")
    lines.append(
        "Generated by AquaStock, an Asdale Dynamics, LLC project. "
        "MIT licensed. Education only."
    )
    return "\n".join(lines)


def _md_escape(value: str) -> str:
    return value.replace("|", "\\|")


def render_markdown(
    analysis: Analysis,
    schedule: Schedule,
    explanation: str | None = None,
    explanation_error: str | None = None,
) -> str:
    lines: list[str] = [
        "# AquaStock freshwater stocking report",
        "",
        f"> {DISCLAIMER}",
        "",
        "## Tank",
        "",
        "| Item | Value |",
        "| --- | --- |",
        f"| Volume | {analysis.gallons:g} gallons |",
        f"| Filter | {analysis.filter_gph:g} GPH "
        f"({'assumed' if analysis.filter_assumed else 'supplied'}) |",
        f"| Turnover | {analysis.turnover_per_hour:.2f}x per hour |",
        f"| Bioload capacity | {analysis.capacity_units:g} units |",
        "",
        "## Stocking",
        "",
        "| Species | Count | Adult size | Load/fish | Total load |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for line in analysis.lines:
        lines.append(
            f"| {_md_escape(line.species.name)} | {line.count} | "
            f"{line.species.adult_size_in:g} in | {line.load_per_fish:.2f} | "
            f"{line.total_load:.2f} |"
        )
    fish_count = sum(line.count for line in analysis.lines)
    lines.extend(
        [
            "",
            f"**Total:** {fish_count} fish across {len(analysis.lines)} species. "
            f"Estimated load **{analysis.total_load:g} / {analysis.capacity_units:g} "
            f"units ({analysis.load_percent:.1f}%)** - **{analysis.load_status}**.",
            "",
            "## Water parameters",
            "",
            f"- **Temperature:** {_temp_text(analysis)}.",
            f"- **pH:** {_ph_text(analysis)}.",
            "",
            "## Findings",
            "",
        ]
    )
    if analysis.findings:
        for finding in analysis.findings:
            lines.append(f"- **{finding.label}:** {finding.message}")
    else:
        lines.append("- No load, water-parameter, or compatibility issues detected.")
    lines.append("")

    if explanation is not None:
        lines.extend(
            [
                "## Plain-English explanation",
                "",
                explanation,
                "",
            ]
        )
    elif explanation_error is not None:
        lines.extend(
            [
                "## Plain-English explanation",
                "",
                f"Not available: {explanation_error}",
                "",
            ]
        )

    tank_type = "new / cycling tank" if schedule.new_tank else "established tank"
    lines.extend(
        [
            f"## Water-change and testing plan ({len(schedule.weeks)} weeks, {tank_type})",
            "",
            "| Week | Water change | Tests | Notes |",
            "| ---: | --- | --- | --- |",
        ]
    )
    for week in schedule.weeks:
        lines.append(
            f"| {week.week} | {_md_escape(_change_text(week))} | "
            f"{_md_escape(', '.join(week.tests))} | {_md_escape(week.note)} |"
        )
    lines.extend(
        [
            "",
            f"**Nitrate target:** keep below {schedule.nitrate_target_ppm} ppm. "
            "Increase the change size if nitrate keeps rising.",
            "",
            "## Method",
            "",
            "Load per fish = `(adult size in inches / 2)^2 * species waste factor`. "
            "Tank capacity is the smaller of the nominal gallons and filter GPH / 5, "
            "so an underpowered filter reduces capacity. Temperature and pH use the "
            "shared overlap of every species' safe range. This is a planning model, "
            "not a test-kit reading.",
            "",
            "## Overall",
            "",
            f"**{analysis.status}.** Generated by AquaStock, an Asdale Dynamics, LLC "
            "project. MIT licensed. Education only.",
            "",
        ]
    )
    return "\n".join(lines)


def species_payload(catalog: SpeciesCatalog) -> dict:
    return {
        "schema_version": 1,
        "tool": {
            "name": "AquaStock",
            "version": __version__,
            "author": "Asdale Dynamics, LLC",
            "education_only": True,
        },
        "species": [
            {
                "key": item.key,
                "name": item.name,
                "scientific_name": item.scientific_name,
                "adult_size_in": item.adult_size_in,
                "temp_min_f": item.temp_min_f,
                "temp_max_f": item.temp_max_f,
                "ph_min": item.ph_min,
                "ph_max": item.ph_max,
                "min_tank_gallons": item.min_tank_gallons,
                "min_school": item.min_school,
                "temperament": item.temperament,
                "waste_factor": item.waste_factor,
                "fin_nipper": item.fin_nipper,
                "long_fins": item.long_fins,
                "predator": item.predator,
                "prey_risk": item.prey_risk,
                "note": item.note,
            }
            for item in catalog.species
        ],
    }


def render_species_json(catalog: SpeciesCatalog) -> str:
    return json.dumps(species_payload(catalog), indent=2, ensure_ascii=False)


def render_species_text(catalog: SpeciesCatalog) -> str:
    lines = [
        f"Supported freshwater species: {len(catalog.species)}",
        "",
    ]
    for item in catalog.species:
        school = f", school {item.min_school}" if item.min_school > 1 else ""
        lines.append(
            f"{item.name} ({item.key}) - {item.adult_size_in:g} in, "
            f"{item.temp_min_f:g}-{item.temp_max_f:g} F, "
            f"pH {item.ph_min:g}-{item.ph_max:g}, "
            f"{item.min_tank_gallons:g} gal min{school}, {item.temperament}"
        )
        if item.note:
            lines.append(f"  Note: {item.note}")
    return "\n".join(lines)


def render_species_markdown(catalog: SpeciesCatalog) -> str:
    lines = [
        "# AquaStock supported species",
        "",
        "| Species | Key | Adult size | Temp (F) | pH | Min tank | School | Temperament |",
        "| --- | --- | ---: | --- | --- | ---: | ---: | --- |",
    ]
    for item in catalog.species:
        lines.append(
            f"| {_md_escape(item.name)} | `{item.key}` | {item.adult_size_in:g} in | "
            f"{item.temp_min_f:g}-{item.temp_max_f:g} | "
            f"{item.ph_min:g}-{item.ph_max:g} | {item.min_tank_gallons:g} gal | "
            f"{item.min_school} | {item.temperament} |"
        )
    lines.append("")
    lines.append("Education only. Verify care details with a current species-specific source.")
    return "\n".join(lines)
