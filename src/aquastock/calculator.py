"""Bioload, water-parameter, and compatibility analysis."""

from __future__ import annotations

import math
from itertools import combinations

from .errors import InputError
from .models import Analysis, Finding, Species, StockLine, StockRequest

FILTER_TURNOVER_TARGET = 5.0
LOAD_WARNING_RATIO = 0.90
LOAD_ERROR_RATIO = 1.00


def validate_inputs(
    gallons: float,
    filter_gph: float | None = None,
    temp_f: float | None = None,
    ph: float | None = None,
    weeks: int = 4,
) -> None:
    """Raise InputError when a value cannot produce a meaningful plan."""
    if not math.isfinite(gallons) or gallons <= 0:
        raise InputError("Tank volume must be a positive number of gallons.")
    if filter_gph is not None:
        if not math.isfinite(filter_gph) or filter_gph <= 0:
            raise InputError("Filter capacity must be a positive GPH number.")
    if temp_f is not None and (not math.isfinite(temp_f) or not 32 <= temp_f <= 110):
        raise InputError("Target temperature must be between 32 and 110 F.")
    if ph is not None and (not math.isfinite(ph) or not 0 <= ph <= 14):
        raise InputError("Target pH must be between 0 and 14.")
    if not 1 <= weeks <= 52:
        raise InputError("Weeks must be between 1 and 52.")


def per_fish_load(species: Species) -> float:
    """Estimate bioload units from adult body area and waste factor.

    The exponent is intentionally gentler than pure body volume: a fish twice
    as long is not eight times the waste of a beginner's small tetra. The
    result is a planning estimate, not a substitute for a test kit.
    """
    return ((species.adult_size_in / 2.0) ** 2) * species.waste_factor


def _shared_range(ranges: list[tuple[float, float]]) -> tuple[float, float] | None:
    if not ranges:
        return None
    low = max(item[0] for item in ranges)
    high = min(item[1] for item in ranges)
    if low > high:
        return None
    return (low, high)


def _names_at_minimum(species: list[Species], attribute: str, value: float) -> list[str]:
    return [item.name for item in species if getattr(item, attribute) == value]


def _status(ratio: float) -> tuple[str, str]:
    if ratio > LOAD_ERROR_RATIO:
        return ("Overstocked", "overstocked")
    if ratio > LOAD_WARNING_RATIO:
        return ("At capacity", "at_capacity")
    if ratio > 0.75:
        return ("Near capacity", "near_capacity")
    return ("Comfortable", "comfortable")


def analyze_stocking(
    gallons: float,
    requests: list[StockRequest] | tuple[StockRequest, ...],
    filter_gph: float | None = None,
    temp_f: float | None = None,
    ph: float | None = None,
) -> Analysis:
    """Build a complete analysis for a tank and proposed species list."""
    validate_inputs(gallons=gallons, filter_gph=filter_gph, temp_f=temp_f, ph=ph)
    requests = tuple(requests)
    if not requests:
        raise InputError("At least one species is required for an analysis.")

    findings: list[Finding] = []
    filter_assumed = filter_gph is None
    effective_filter = FILTER_TURNOVER_TARGET * gallons if filter_assumed else float(filter_gph)
    turnover = effective_filter / gallons
    capacity_units = min(gallons, effective_filter / FILTER_TURNOVER_TARGET)

    lines: list[StockLine] = []
    for request in requests:
        load = per_fish_load(request.species)
        lines.append(
            StockLine(
                species=request.species,
                count=request.count,
                load_per_fish=round(load, 4),
                total_load=round(load * request.count, 4),
            )
        )
    total_load = sum(line.total_load for line in lines)
    ratio = total_load / capacity_units
    load_percent = round(ratio * 100, 1)
    load_status, load_status_code = _status(ratio)

    if filter_assumed:
        findings.append(
            Finding(
                "info",
                "filter_assumed",
                f"No filter GPH supplied; assumed {FILTER_TURNOVER_TARGET:g}x "
                f"turnover ({effective_filter:g} GPH).",
            )
        )

    if turnover < 3:
        findings.append(
            Finding(
                "error",
                "filter_very_weak",
                f"Filter turnover is {turnover:.1f}x per hour, below the 3x "
                "minimum. Choose a larger filter or stock much more lightly.",
            )
        )
    elif turnover < 4:
        findings.append(
            Finding(
                "warning",
                "filter_weak",
                f"Filter turnover is {turnover:.1f}x per hour. Aim for about "
                "5x; 4x is a practical floor for most community tanks.",
            )
        )
    elif turnover > 12:
        findings.append(
            Finding(
                "warning",
                "filter_strong",
                f"Filter turnover is {turnover:.1f}x per hour. That is a lot "
                "of current for calm fish; check that they are not being blown around.",
            )
        )

    if ratio > LOAD_ERROR_RATIO:
        findings.append(
            Finding(
                "error",
                "bioload_over",
                f"Estimated bioload is {load_percent:.1f}% of capacity. Remove "
                "fish, upgrade filtration, or use a larger tank before adding more.",
            )
        )
    elif ratio > LOAD_WARNING_RATIO:
        findings.append(
            Finding(
                "warning",
                "bioload_high",
                f"Estimated bioload is {load_percent:.1f}% of capacity. The tank "
                "is at its practical limit; do not add more fish.",
            )
        )

    species_list = [request.species for request in requests]
    for request in requests:
        item = request.species
        if gallons < item.min_tank_gallons:
            findings.append(
                Finding(
                    "error",
                    f"tank_too_small:{item.key}",
                    f"{item.name} needs at least {item.min_tank_gallons:g} gallons; "
                    f"this tank is {gallons:g}.",
                )
            )
        if item.min_school > 1 and request.count < item.min_school:
            findings.append(
                Finding(
                    "warning",
                    f"school_too_small:{item.key}",
                    f"{item.name} should be kept in a group of at least "
                    f"{item.min_school}; you listed {request.count}.",
                )
            )
        if item.key == "betta" and request.count > 1:
            findings.append(
                Finding(
                    "error",
                    "betta_group",
                    "Bettas should be kept alone. Multiple bettas in one tank "
                    "will usually fight, even if they look calm at first.",
                )
            )

    temp_ranges = [(item.temp_min_f, item.temp_max_f) for item in species_list]
    temp_overlap = _shared_range(temp_ranges)
    if temp_overlap is None:
        low = max(item[0] for item in temp_ranges)
        high = min(item[1] for item in temp_ranges)
        warmest = _names_at_minimum(species_list, "temp_min_f", low)
        coolest = _names_at_minimum(species_list, "temp_max_f", high)
        findings.append(
            Finding(
                "error",
                "temp_conflict",
                f"No shared temperature: {', '.join(warmest)} needs at least "
                f"{low:g} F, but {', '.join(coolest)} is only comfortable up to "
                f"{high:g} F.",
            )
        )
        target_temp = temp_f
    else:
        low, high = temp_overlap
        target_temp = round((low + high) / 2, 1) if temp_f is None else temp_f
        if temp_f is not None and not (low <= temp_f <= high):
            findings.append(
                Finding(
                    "warning",
                    "temp_target_outside",
                    f"Target temperature {temp_f:g} F is outside the shared range "
                    f"of {low:g}-{high:g} F.",
                )
            )

    ph_ranges = [(item.ph_min, item.ph_max) for item in species_list]
    ph_overlap = _shared_range(ph_ranges)
    if ph_overlap is None:
        low = max(item[0] for item in ph_ranges)
        high = min(item[1] for item in ph_ranges)
        highest = _names_at_minimum(species_list, "ph_min", low)
        lowest = _names_at_minimum(species_list, "ph_max", high)
        findings.append(
            Finding(
                "warning",
                "ph_conflict",
                f"No shared pH range: {', '.join(highest)} needs at least pH "
                f"{low:g}, but {', '.join(lowest)} tops out at pH {high:g}.",
            )
        )
        target_ph = ph
    else:
        low, high = ph_overlap
        target_ph = round((low + high) / 2, 1) if ph is None else ph
        if ph is not None and not (low <= ph <= high):
            findings.append(
                Finding(
                    "warning",
                    "ph_target_outside",
                    f"Target pH {ph:g} is outside the shared range of "
                    f"{low:g}-{high:g}.",
                )
            )

    seen_pairs: set[tuple[str, str]] = set()
    for first, second in combinations(requests, 2):
        a, b = first.species, second.species
        pair_key = tuple(sorted((a.key, b.key)))
        if pair_key in seen_pairs:
            continue
        seen_pairs.add(pair_key)

        nipper = None
        long_fin = None
        if a.fin_nipper and b.long_fins:
            nipper, long_fin = a, b
        elif b.fin_nipper and a.long_fins:
            nipper, long_fin = b, a
        if nipper is not None and long_fin is not None:
            findings.append(
                Finding(
                    "warning",
                    f"fin_nipping:{nipper.key}:{long_fin.key}",
                    f"{nipper.name} may nip {long_fin.name}'s fins. Watch closely "
                    "or choose a different tankmate.",
                )
            )

        if (
            a.temperament == "semi-aggressive"
            and b.temperament == "semi-aggressive"
            and nipper is None
        ):
            findings.append(
                Finding(
                    "warning",
                    f"semi_aggressive:{a.key}:{b.key}",
                    f"{a.name} and {b.name} are both semi-aggressive. Provide "
                    "territory breaks and watch for chasing or torn fins.",
                )
            )

        for predator, prey in ((a, b), (b, a)):
            if (
                predator.predator
                and prey.prey_risk
                and prey.adult_size_in < predator.adult_size_in * 0.34
            ):
                findings.append(
                    Finding(
                        "warning",
                        f"predator:{predator.key}:{prey.key}",
                        f"{predator.name} may eat adult {prey.name} "
                        f"({prey.adult_size_in:g} in) once it grows.",
                    )
                )

    if any(item.severity == "error" for item in findings):
        status, status_code = ("Needs changes", "needs_changes")
    elif any(item.severity == "warning" for item in findings):
        status, status_code = ("Review warnings", "review")
    else:
        status, status_code = ("Looks workable", "ok")

    return Analysis(
        gallons=round(float(gallons), 2),
        filter_gph=round(effective_filter, 2),
        filter_assumed=filter_assumed,
        turnover_per_hour=round(turnover, 2),
        capacity_units=round(capacity_units, 2),
        lines=tuple(lines),
        total_load=round(total_load, 2),
        load_percent=load_percent,
        load_status=load_status,
        load_status_code=load_status_code,
        temp_overlap=temp_overlap,
        target_temp_f=target_temp,
        ph_overlap=ph_overlap,
        target_ph=target_ph,
        findings=tuple(findings),
        status=status,
        status_code=status_code,
    )
