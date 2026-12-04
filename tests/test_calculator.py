from dataclasses import replace

import pytest

from aquastock.calculator import analyze_stocking, per_fish_load, validate_inputs
from aquastock.data import DEFAULT_CATALOG
from aquastock.errors import InputError
from aquastock.models import StockRequest


def stock(*pairs):
    return [StockRequest(DEFAULT_CATALOG.require(name), count) for name, count in pairs]


def test_per_fish_load_uses_body_area_and_waste():
    neon = DEFAULT_CATALOG.require("neon tetra")
    assert per_fish_load(neon) == pytest.approx((1.5 / 2) ** 2 * 0.9)


def test_balanced_community_tank_is_comfortable():
    analysis = analyze_stocking(
        29,
        stock(("neon tetra", 10), ("bronze cory", 6), ("honey gourami", 1)),
        filter_gph=150,
    )
    assert analysis.capacity_units == 29
    assert analysis.total_load == pytest.approx(20.91, abs=0.01)
    assert analysis.load_percent == pytest.approx(72.1, abs=0.1)
    assert analysis.load_status == "Comfortable"
    assert analysis.status_code == "ok"
    assert analysis.temp_overlap == (72, 79)
    assert analysis.target_temp_f == 75.5
    assert analysis.ph_overlap == (6.0, 7.5)


def test_underpowered_filter_reduces_capacity_and_flags():
    analysis = analyze_stocking(20, stock(("neon tetra", 20)), filter_gph=50)
    assert analysis.capacity_units == 10
    assert analysis.turnover_per_hour == 2.5
    assert analysis.load_percent > 100
    codes = {item.code for item in analysis.findings}
    assert "filter_very_weak" in codes
    assert "bioload_over" in codes
    assert analysis.status_code == "needs_changes"


def test_assumed_filter_is_reported():
    analysis = analyze_stocking(20, stock(("neon tetra", 6)))
    assert analysis.filter_assumed is True
    assert analysis.filter_gph == 100
    assert analysis.turnover_per_hour == 5
    assert any(item.code == "filter_assumed" for item in analysis.findings)


def test_strong_filter_warns_but_does_not_error():
    analysis = analyze_stocking(20, stock(("neon tetra", 6)), filter_gph=300)
    assert analysis.turnover_per_hour == 15
    assert any(item.code == "filter_strong" for item in analysis.findings)
    assert analysis.status_code == "review"


def test_temperature_conflict_between_cool_and_tropical_species():
    analysis = analyze_stocking(
        75,
        stock(("white cloud", 6), ("discus", 5)),
        filter_gph=375,
    )
    assert analysis.temp_overlap is None
    assert analysis.target_temp_f is None
    finding = next(item for item in analysis.findings if item.code == "temp_conflict")
    assert "White Cloud" in finding.message
    assert "Discus" in finding.message
    assert analysis.status_code == "needs_changes"


def test_target_temperature_outside_shared_range_warns():
    analysis = analyze_stocking(
        20,
        stock(("neon tetra", 6), ("bronze cory", 6)),
        filter_gph=100,
        temp_f=82,
    )
    assert analysis.temp_overlap == (72, 79)
    assert any(item.code == "temp_target_outside" for item in analysis.findings)


def test_ph_conflict_uses_shared_range():
    cardinal = replace(
        DEFAULT_CATALOG.require("cardinal tetra"), key="test-acid", ph_min=5.0, ph_max=6.0
    )
    livebearer = replace(
        DEFAULT_CATALOG.require("guppy"), key="test-alkaline", ph_min=7.5, ph_max=8.0
    )
    analysis = analyze_stocking(
        30,
        [StockRequest(cardinal, 6), StockRequest(livebearer, 3)],
        filter_gph=150,
    )
    assert analysis.ph_overlap is None
    assert any(item.code == "ph_conflict" for item in analysis.findings)


def test_ph_target_outside_shared_range_warns():
    analysis = analyze_stocking(
        20,
        stock(("neon tetra", 6), ("bronze cory", 6)),
        filter_gph=100,
        ph=8.0,
    )
    assert analysis.ph_overlap == (6.0, 7.5)
    assert any(item.code == "ph_target_outside" for item in analysis.findings)


def test_tank_too_small_is_an_error():
    analysis = analyze_stocking(20, stock(("angelfish", 1)), filter_gph=100)
    codes = {item.code for item in analysis.findings}
    assert "tank_too_small:angelfish" in codes
    assert analysis.status_code == "needs_changes"


def test_schooling_minimum_is_a_warning():
    analysis = analyze_stocking(10, stock(("neon tetra", 3)), filter_gph=50)
    codes = {item.code for item in analysis.findings}
    assert "school_too_small:neon-tetra" in codes
    assert analysis.status_code == "review"


def test_fin_nipping_pair_is_flagged():
    analysis = analyze_stocking(
        20,
        stock(("betta", 1), ("guppy", 3)),
        filter_gph=100,
    )
    codes = {item.code for item in analysis.findings}
    assert "fin_nipping:betta:guppy" in codes


def test_two_semi_aggressive_species_warn():
    analysis = analyze_stocking(
        30,
        stock(("angelfish", 1), ("dwarf gourami", 1)),
        filter_gph=150,
    )
    codes = {item.code for item in analysis.findings}
    assert any(code.startswith("semi_aggressive:") for code in codes)


def test_predator_warning_for_angelfish_and_small_fish():
    analysis = analyze_stocking(
        30,
        stock(("angelfish", 1), ("neon tetra", 6)),
        filter_gph=150,
    )
    codes = {item.code for item in analysis.findings}
    assert "predator:angelfish:neon-tetra" in codes


def test_angelfish_does_not_flag_shelled_snail_as_prey():
    analysis = analyze_stocking(
        30,
        stock(("angelfish", 1), ("nerite snail", 2)),
        filter_gph=150,
    )
    codes = {item.code for item in analysis.findings}
    assert "predator:angelfish:nerite-snail" not in codes


def test_angelfish_flags_small_shrimp_as_prey():
    analysis = analyze_stocking(
        30,
        stock(("angelfish", 1), ("amano shrimp", 3)),
        filter_gph=150,
    )
    codes = {item.code for item in analysis.findings}
    assert "predator:angelfish:amano-shrimp" in codes


def test_multiple_bettas_are_an_error():
    analysis = analyze_stocking(20, stock(("betta", 2)), filter_gph=100)
    assert any(item.code == "betta_group" for item in analysis.findings)
    assert analysis.status_code == "needs_changes"


def test_bioload_high_warning_band():
    analysis = analyze_stocking(10, stock(("neon tetra", 18)), filter_gph=50)
    assert 90 < analysis.load_percent <= 100
    assert any(item.code == "bioload_high" for item in analysis.findings)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"gallons": 0},
        {"gallons": -1},
        {"gallons": 20, "filter_gph": 0},
        {"gallons": 20, "filter_gph": -5},
        {"gallons": 20, "temp_f": 120},
        {"gallons": 20, "ph": 15},
        {"gallons": 20, "weeks": 0},
        {"gallons": 20, "weeks": 53},
    ],
)
def test_validate_inputs_rejects_bad_values(kwargs):
    with pytest.raises(InputError):
        validate_inputs(**kwargs)


def test_analysis_requires_at_least_one_species():
    with pytest.raises(InputError):
        analyze_stocking(20, [], filter_gph=100)


def test_filter_at_four_x_is_not_weak():
    analysis = analyze_stocking(20, stock(("neon tetra", 6)), filter_gph=80)
    assert not any(item.code in {"filter_weak", "filter_very_weak"} for item in analysis.findings)
