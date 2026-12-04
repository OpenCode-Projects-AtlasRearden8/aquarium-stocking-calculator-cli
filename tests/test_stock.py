import pytest

from aquastock.errors import InputError
from aquastock.stock import parse_stock_entries


def test_parse_equals_form():
    parsed = parse_stock_entries(["neon tetra=8"])
    assert len(parsed) == 1
    assert parsed[0].species.key == "neon-tetra"
    assert parsed[0].count == 8


def test_parse_colon_space_and_bare_forms():
    parsed = parse_stock_entries(
        ["bronze cory:6", "honey gourami x 1", "betta", "zebra danio 4"]
    )
    assert [(item.species.key, item.count) for item in parsed] == [
        ("bronze-cory", 6),
        ("honey-gourami", 1),
        ("betta", 1),
        ("zebra-danio", 4),
    ]


def test_parse_comma_separated_and_merge_duplicates():
    parsed = parse_stock_entries(
        ["neon tetra=4, bronze cory=3", "neon tetra=2"]
    )
    assert [(item.species.key, item.count) for item in parsed] == [
        ("neon-tetra", 6),
        ("bronze-cory", 3),
    ]


@pytest.mark.parametrize(
    "entry",
    ["neon tetra=0", "neon tetra=-2", "neon tetra=two", "neon tetra="],
)
def test_reject_bad_counts(entry):
    with pytest.raises(InputError):
        parse_stock_entries([entry])


def test_reject_empty_stock():
    with pytest.raises(InputError):
        parse_stock_entries([])


def test_reject_unknown_species_with_suggestion():
    with pytest.raises(InputError) as error:
        parse_stock_entries(["neon tetr=2"])
    assert "Neon Tetra" in str(error.value)


def test_reject_count_over_limit():
    with pytest.raises(InputError):
        parse_stock_entries(["neon tetra=1001"])
