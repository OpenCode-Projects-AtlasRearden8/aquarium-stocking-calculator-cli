from dataclasses import replace

import pytest

from aquastock.calculator import analyze_stocking
from aquastock.data import DEFAULT_CATALOG
from aquastock.errors import InputError
from aquastock.models import StockRequest
from aquastock.schedule import build_schedule


def analysis_for(gallons, pairs, filter_gph=None):
    requests = [StockRequest(DEFAULT_CATALOG.require(name), count) for name, count in pairs]
    return analyze_stocking(gallons, requests, filter_gph=filter_gph)


def test_light_tank_gets_weekly_twenty_percent_change():
    analysis = analysis_for(29, [("neon tetra", 6)], filter_gph=145)
    schedule = build_schedule(analysis, weeks=4)
    assert len(schedule.weeks) == 4
    for week in schedule.weeks:
        assert week.percent == 20
        assert week.changes == 1
        assert week.gallons_per_change == 5.8
        assert week.total_gallons == 5.8
        assert "nitrate" in week.tests


def test_first_week_has_full_test_panel():
    analysis = analysis_for(29, [("neon tetra", 6)], filter_gph=145)
    first = build_schedule(analysis, weeks=4).weeks[0]
    assert first.tests == ("ammonia", "nitrite", "nitrate", "pH", "GH/KH", "temperature")
    second = build_schedule(analysis, weeks=4).weeks[1]
    assert second.tests == ("nitrate", "temperature")


def test_high_load_tank_gets_larger_change():
    analysis = analysis_for(10, [("neon tetra", 18)], filter_gph=50)
    assert analysis.load_percent > 90
    schedule = build_schedule(analysis, weeks=4)
    assert schedule.weeks[0].percent == 35
    assert schedule.weeks[0].changes == 1
    assert schedule.weeks[0].gallons_per_change == 3.5


def test_severe_load_gets_two_changes_per_week():
    analysis = analysis_for(10, [("neon tetra", 30)], filter_gph=50)
    schedule = build_schedule(analysis, weeks=4)
    assert schedule.weeks[0].percent == 40
    assert schedule.weeks[0].changes == 2
    assert schedule.weeks[0].gallons_per_change == 4
    assert schedule.weeks[0].total_gallons == 8


def test_new_tank_uses_cycle_testing_and_notes():
    analysis = analysis_for(20, [("neon tetra", 6)], filter_gph=100)
    schedule = build_schedule(analysis, weeks=6, new_tank=True)
    assert schedule.new_tank is True
    assert len(schedule.weeks) == 6
    for week in schedule.weeks:
        assert week.percent >= 25
        assert "ammonia" in week.tests
        assert "nitrite" in week.tests
        assert "daily" in week.note
    assert "cycled" in schedule.weeks[-1].note


def test_high_load_tests_ammonia_every_week():
    analysis = analysis_for(10, [("neon tetra", 18)], filter_gph=50)
    schedule = build_schedule(analysis, weeks=3)
    for week in schedule.weeks:
        assert "ammonia" in week.tests
        assert "nitrite" in week.tests


def test_temp_conflict_note_appears():
    analysis = analysis_for(
        75,
        [("white cloud", 6), ("discus", 5)],
        filter_gph=375,
    )
    schedule = build_schedule(analysis, weeks=2)
    assert "shared temperature range" in schedule.weeks[0].note


@pytest.mark.parametrize("weeks", [0, -2, 53])
def test_reject_bad_week_counts(weeks):
    analysis = analysis_for(20, [("neon tetra", 6)], filter_gph=100)
    with pytest.raises(InputError):
        build_schedule(analysis, weeks=weeks)


def test_ph_conflict_note_appears():
    cardinal = replace(
        DEFAULT_CATALOG.require("cardinal tetra"),
        key="test-acid",
        name="Test Acid Tetra",
        ph_min=5.0,
        ph_max=6.0,
    )
    livebearer = replace(
        DEFAULT_CATALOG.require("guppy"),
        key="test-alkaline",
        name="Test Alkaline Guppy",
        ph_min=7.5,
        ph_max=8.0,
    )
    analysis = analyze_stocking(
        30,
        [StockRequest(cardinal, 6), StockRequest(livebearer, 3)],
        filter_gph=150,
    )
    schedule = build_schedule(analysis, weeks=2)
    assert "shared pH range" in schedule.weeks[0].note
