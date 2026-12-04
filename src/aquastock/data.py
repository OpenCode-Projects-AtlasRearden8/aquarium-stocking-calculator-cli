"""Built-in freshwater species reference data and lookup helpers."""

from __future__ import annotations

import re
from difflib import get_close_matches

from .models import Species


def _species(
    key: str,
    name: str,
    scientific_name: str,
    adult_size_in: float,
    temp: tuple[float, float],
    ph: tuple[float, float],
    min_tank_gallons: float,
    min_school: int,
    temperament: str,
    waste_factor: float,
    *,
    fin_nipper: bool = False,
    long_fins: bool = False,
    predator: bool = False,
    prey_risk: bool = True,
    note: str = "",
    aliases: tuple[str, ...] = (),
) -> Species:
    return Species(
        key=key,
        name=name,
        scientific_name=scientific_name,
        adult_size_in=adult_size_in,
        temp_min_f=temp[0],
        temp_max_f=temp[1],
        ph_min=ph[0],
        ph_max=ph[1],
        min_tank_gallons=min_tank_gallons,
        min_school=min_school,
        temperament=temperament,
        waste_factor=waste_factor,
        fin_nipper=fin_nipper,
        long_fins=long_fins,
        predator=predator,
        prey_risk=prey_risk,
        note=note,
        aliases=aliases,
    )


SPECIES: tuple[Species, ...] = (
    _species(
        "neon-tetra",
        "Neon Tetra",
        "Paracheirodon innesi",
        1.5,
        (68, 79),
        (6.0, 7.5),
        10,
        6,
        "community",
        0.9,
        aliases=("neon", "neon tetras"),
    ),
    _species(
        "cardinal-tetra",
        "Cardinal Tetra",
        "Paracheirodon axelrodi",
        2.0,
        (73, 82),
        (5.5, 7.0),
        15,
        6,
        "community",
        0.9,
        aliases=("cardinal",),
    ),
    _species(
        "rummy-nose-tetra",
        "Rummy-Nose Tetra",
        "Hemigrammus rhodostomus",
        2.5,
        (75, 82),
        (5.5, 7.0),
        20,
        6,
        "community",
        0.9,
        aliases=("rummy nose", "rummynose", "rummy nose tetra"),
    ),
    _species(
        "black-neon-tetra",
        "Black Neon Tetra",
        "Hyphessobrycon herbertaxelrodi",
        1.5,
        (70, 79),
        (5.5, 7.5),
        10,
        6,
        "community",
        0.85,
        aliases=("black neon",),
    ),
    _species(
        "guppy",
        "Guppy",
        "Poecilia reticulata",
        2.0,
        (68, 82),
        (6.8, 8.0),
        10,
        3,
        "community",
        0.85,
        long_fins=True,
        aliases=("fancy guppy", "guppies"),
    ),
    _species(
        "endlers-livebearer",
        "Endler's Livebearer",
        "Poecilia wingei",
        1.0,
        (68, 82),
        (7.0, 8.5),
        10,
        6,
        "community",
        0.6,
        aliases=("endler", "endlers", "endler livebearer"),
    ),
    _species(
        "betta",
        "Betta",
        "Betta splendens",
        3.0,
        (76, 82),
        (6.0, 8.0),
        5,
        1,
        "semi-aggressive",
        1.1,
        fin_nipper=True,
        long_fins=True,
        aliases=("betta fish", "siamese fighting fish"),
    ),
    _species(
        "honey-gourami",
        "Honey Gourami",
        "Trichogaster chuna",
        2.0,
        (72, 82),
        (6.0, 7.5),
        10,
        1,
        "community",
        1.0,
        long_fins=True,
        aliases=("honey", "honey dwarf gourami"),
    ),
    _species(
        "dwarf-gourami",
        "Dwarf Gourami",
        "Trichogaster lalius",
        3.5,
        (72, 82),
        (6.0, 7.5),
        10,
        1,
        "semi-aggressive",
        1.1,
        long_fins=True,
        aliases=("dwarf",),
    ),
    _species(
        "angelfish",
        "Angelfish",
        "Pterophyllum scalare",
        6.0,
        (76, 84),
        (6.0, 7.5),
        30,
        1,
        "semi-aggressive",
        1.3,
        long_fins=True,
        predator=True,
        note="Adults can eat fish that fit in their mouth.",
        aliases=("angel", "freshwater angelfish"),
    ),
    _species(
        "discus",
        "Discus",
        "Symphysodon aequifasciatus",
        8.0,
        (82, 88),
        (6.0, 7.0),
        75,
        5,
        "semi-aggressive",
        1.4,
        note="Advanced species; groups of five or more are recommended.",
        aliases=("discus fish",),
    ),
    _species(
        "bronze-cory",
        "Bronze Corydoras",
        "Corydoras aeneus",
        3.0,
        (72, 82),
        (6.0, 8.0),
        20,
        6,
        "community",
        1.1,
        aliases=("cory", "corydoras", "bronze corydoras"),
    ),
    _species(
        "panda-cory",
        "Panda Corydoras",
        "Corydoras panda",
        2.0,
        (72, 79),
        (6.0, 7.5),
        15,
        6,
        "community",
        1.0,
        aliases=("panda cory", "panda corydoras"),
    ),
    _species(
        "bristlenose-pleco",
        "Bristlenose Pleco",
        "Ancistrus cirrhosus",
        5.0,
        (74, 82),
        (6.0, 7.5),
        30,
        1,
        "community",
        1.2,
        aliases=("bn pleco", "bristlenose", "bristlenose plecostomus", "bushynose pleco"),
    ),
    _species(
        "common-pleco",
        "Common Pleco",
        "Hypostomus plecostomus",
        18.0,
        (74, 82),
        (6.5, 8.0),
        125,
        1,
        "community",
        1.3,
        note="Grows very large; most beginners should choose a bristlenose instead.",
        aliases=("pleco", "common plecostomus"),
    ),
    _species(
        "zebra-danio",
        "Zebra Danio",
        "Danio rerio",
        2.0,
        (64, 77),
        (6.5, 7.5),
        10,
        6,
        "community",
        0.8,
        aliases=("zebra fish", "zebrafish", "zebra danios"),
    ),
    _species(
        "harlequin-rasbora",
        "Harlequin Rasbora",
        "Trigonostigma heteromorpha",
        2.0,
        (72, 82),
        (6.0, 7.5),
        10,
        6,
        "community",
        0.85,
        aliases=("harlequin",),
    ),
    _species(
        "cherry-barb",
        "Cherry Barb",
        "Puntius titteya",
        2.0,
        (72, 82),
        (6.0, 7.5),
        15,
        6,
        "community",
        0.9,
        aliases=("cherry",),
    ),
    _species(
        "tiger-barb",
        "Tiger Barb",
        "Puntigrus tetrazona",
        2.5,
        (76, 82),
        (6.0, 7.5),
        20,
        6,
        "semi-aggressive",
        1.0,
        fin_nipper=True,
        note="Known fin nipper; keep a group of six or more.",
        aliases=("tiger", "tiger barbs"),
    ),
    _species(
        "mollie",
        "Mollie",
        "Poecilia sphenops",
        4.0,
        (72, 82),
        (7.0, 8.5),
        20,
        1,
        "semi-aggressive",
        1.2,
        aliases=("molly", "mollies"),
    ),
    _species(
        "platy",
        "Platy",
        "Xiphophorus maculatus",
        2.5,
        (68, 82),
        (7.0, 8.5),
        10,
        3,
        "community",
        1.0,
        aliases=("platies", "platy fish"),
    ),
    _species(
        "white-cloud-minnow",
        "White Cloud Mountain Minnow",
        "Tanichthys albonubes",
        1.5,
        (57, 72),
        (6.5, 7.5),
        10,
        6,
        "community",
        0.6,
        note="A cool-water species; do not mix with tropical fish that need 76 F or more.",
        aliases=("white cloud", "wcmm", "white cloud mountain minnows"),
    ),
    _species(
        "kuhli-loach",
        "Kuhli Loach",
        "Pangio kuhlii",
        4.0,
        (72, 82),
        (5.5, 7.5),
        15,
        5,
        "community",
        0.8,
        aliases=("kuhli", "coolie loach"),
    ),
    _species(
        "otocinclus",
        "Otocinclus",
        "Otocinclus vittatus",
        2.0,
        (72, 82),
        (6.0, 7.5),
        15,
        6,
        "community",
        0.6,
        aliases=("oto", "otos", "oto cat", "otocinclus catfish"),
    ),
    _species(
        "nerite-snail",
        "Nerite Snail",
        "Neritina natalensis",
        1.0,
        (68, 84),
        (7.0, 8.5),
        5,
        1,
        "community",
        0.25,
        prey_risk=False,
        note="Low waste, but a tight lid is needed because nerites can climb out.",
        aliases=("nerite", "nerite snails"),
    ),
    _species(
        "amano-shrimp",
        "Amano Shrimp",
        "Caridina multidentata",
        2.0,
        (68, 82),
        (6.5, 8.0),
        10,
        3,
        "community",
        0.2,
        note="Sensitive to copper; keep a group and provide hiding places.",
        aliases=("amano", "yamato shrimp", "amano shrimp"),
    ),
)

_NON_ALNUM = re.compile(r"[^a-z0-9]+")


def normalize_name(value: str) -> str:
    """Lowercase a name and remove spaces, punctuation, and apostrophes."""
    return _NON_ALNUM.sub("", value.casefold())


class SpeciesCatalog:
    """Case-insensitive lookup for species keys, names, and aliases."""

    def __init__(self, species: tuple[Species, ...] = SPECIES) -> None:
        self.species = tuple(sorted(species, key=lambda item: item.name.casefold()))
        self._lookup: dict[str, Species] = {}
        for item in self.species:
            names = (item.key, item.name, item.scientific_name, *item.aliases)
            for name in names:
                normalized = normalize_name(name)
                if not normalized:
                    continue
                existing = self._lookup.get(normalized)
                if existing is not None and existing.key != item.key:
                    raise ValueError(
                        f"Species alias '{name}' is ambiguous between "
                        f"'{existing.key}' and '{item.key}'."
                    )
                self._lookup[normalized] = item

    def find(self, query: str) -> Species | None:
        if not query or not query.strip():
            return None
        return self._lookup.get(normalize_name(query))

    def require(self, query: str) -> Species:
        found = self.find(query)
        if found is not None:
            return found
        normalized = normalize_name(query)
        suggestions = get_close_matches(normalized, list(self._lookup), n=3, cutoff=0.55)
        suggestion_names = [self._lookup[item].name for item in suggestions]
        if suggestion_names:
            hint = " Did you mean: " + ", ".join(suggestion_names) + "?"
        else:
            hint = " Run --list-species to see every supported species."
        raise KeyError(f"Unknown species '{query}'.{hint}")

    def names(self) -> tuple[str, ...]:
        return tuple(item.name for item in self.species)


DEFAULT_CATALOG = SpeciesCatalog()
