from aquastock.data import DEFAULT_CATALOG, SPECIES, SpeciesCatalog, normalize_name


def test_species_keys_and_names_are_unique():
    keys = [item.key for item in SPECIES]
    names = [item.name.casefold() for item in SPECIES]
    assert len(keys) == len(set(keys))
    assert len(names) == len(set(names))


def test_species_ranges_are_sane():
    for item in SPECIES:
        assert item.adult_size_in > 0
        assert item.temp_min_f < item.temp_max_f
        assert item.ph_min < item.ph_max
        assert item.min_tank_gallons > 0
        assert item.min_school >= 1
        assert item.temperament in {"community", "semi-aggressive", "aggressive"}
        assert item.waste_factor > 0
        assert isinstance(item.prey_risk, bool)


def test_catalog_finds_key_name_alias_and_scientific_name():
    assert DEFAULT_CATALOG.find("neon-tetra").key == "neon-tetra"
    assert DEFAULT_CATALOG.find("Neon Tetra").key == "neon-tetra"
    assert DEFAULT_CATALOG.find("neon").key == "neon-tetra"
    assert DEFAULT_CATALOG.find("Paracheirodon innesi").key == "neon-tetra"
    assert DEFAULT_CATALOG.find("BN PLEco").key == "bristlenose-pleco"


def test_catalog_returns_none_for_unknown_and_require_has_hint():
    assert DEFAULT_CATALOG.find("not a fish") is None
    try:
        DEFAULT_CATALOG.require("neon tetr")
    except KeyError as exc:
        message = str(exc)
        assert "Neon Tetra" in message
    else:
        raise AssertionError("Expected KeyError")


def test_normalize_name():
    assert normalize_name("  Neon-Tetra's ") == "neontetras"


def test_catalog_handles_empty_query():
    assert DEFAULT_CATALOG.find("") is None
    assert DEFAULT_CATALOG.find("   ") is None


def test_custom_catalog_sorts_by_name():
    catalog = SpeciesCatalog(SPECIES)
    names = [item.name for item in catalog.species]
    assert names == sorted(names, key=str.casefold)
