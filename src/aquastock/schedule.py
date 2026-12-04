"""Build a beginner-sized water-change and testing calendar."""

from __future__ import annotations

from .errors import InputError
from .models import Analysis, ChangeWeek, Schedule

NITRATE_TARGET_PPM = 20


def _routine_change(ratio: float) -> tuple[int, int]:
    if ratio <= 0.75:
        return (20, 1)
    if ratio <= 0.90:
        return (25, 1)
    if ratio <= 1.00:
        return (35, 1)
    if ratio <= 1.20:
        return (50, 1)
    return (40, 2)


def _routine_tests(week: int, total_weeks: int, ratio: float) -> tuple[str, ...]:
    tests: list[str] = []
    if week == 1 or week == total_weeks or ratio > 0.90:
        tests.extend(("ammonia", "nitrite"))
    tests.append("nitrate")
    if week == 1 or week == total_weeks:
        tests.append("pH")
    if week == 1:
        tests.append("GH/KH")
    tests.append("temperature")
    return tuple(tests)


def _new_tank_tests(week: int, total_weeks: int) -> tuple[str, ...]:
    tests: list[str] = ["ammonia", "nitrite", "nitrate"]
    if week == 1 or week == total_weeks:
        tests.append("pH")
    if week == 1:
        tests.append("GH/KH")
    tests.append("temperature")
    return tuple(tests)


def build_schedule(
    analysis: Analysis,
    weeks: int = 4,
    new_tank: bool = False,
) -> Schedule:
    """Create a week-by-week plan sized to the estimated bioload."""
    if not 1 <= weeks <= 52:
        raise InputError("Weeks must be between 1 and 52.")

    ratio = analysis.total_load / analysis.capacity_units
    percent, changes = _routine_change(ratio)
    if new_tank:
        percent = max(percent, 25)
        changes = max(changes, 1)

    calendar: list[ChangeWeek] = []
    for week in range(1, weeks + 1):
        tests = (
            _new_tank_tests(week, weeks)
            if new_tank
            else _routine_tests(week, weeks, ratio)
        )
        notes: list[str] = []
        if new_tank:
            notes.append(
                "Fish-in cycle: test ammonia and nitrite daily; change water if "
                "either is above 0.25 ppm. Never rinse filter media in tap water."
            )
            if week == weeks:
                notes.append(
                    "If ammonia and nitrite read 0 ppm for 7 straight days, the "
                    "tank is likely cycled. Add fish slowly."
                )
        else:
            notes.append(
                "Use dechlorinator, match the new water to tank temperature, and "
                "vacuum part of the substrate."
            )
            if week == 1:
                notes.append("Record baseline pH, GH, and KH before the first change.")
            if week == weeks:
                notes.append(
                    "Month-end review: check the nitrate trend before changing "
                    "stocking or filter maintenance."
                )

        if ratio > 0.90:
            notes.append(
                f"Test nitrate before and after. If it stays above "
                f"{NITRATE_TARGET_PPM} ppm, increase the change size or reduce stock."
            )
        if analysis.temp_overlap is None:
            notes.append(
                "Do not add fish until a single shared temperature range is chosen."
            )
        if analysis.ph_overlap is None:
            notes.append(
                "Do not add fish until a single shared pH range is chosen or the water "
                "is adjusted."
            )
        if analysis.load_percent > 100:
            notes.append("The estimated load is over capacity; fix stocking before adding more fish.")

        per_change = round(analysis.gallons * percent / 100, 2)
        total = round(per_change * changes, 2)
        calendar.append(
            ChangeWeek(
                week=week,
                percent=percent,
                changes=changes,
                gallons_per_change=per_change,
                total_gallons=total,
                tests=tests,
                note=" ".join(notes),
            )
        )

    return Schedule(weeks=tuple(calendar), new_tank=new_tank, nitrate_target_ppm=NITRATE_TARGET_PPM)
