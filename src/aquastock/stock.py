"""Parse and validate ``--stock`` command-line entries."""

from __future__ import annotations

import re

from .data import DEFAULT_CATALOG, SpeciesCatalog
from .errors import InputError
from .models import StockRequest

_TRAILING_COUNT = re.compile(r"^\s*(?P<name>.+?)\s+(?:x\s*)?(?P<count>\d+)\s*$", re.IGNORECASE)
_MAX_COUNT = 1000


def _split_count(token: str) -> tuple[str, int]:
    if "=" in token:
        name, raw_count = token.split("=", 1)
        if not name.strip() or not raw_count.strip():
            raise InputError(f"Invalid stock entry '{token}'. Use 'species=count'.")
        try:
            return name.strip(), int(raw_count)
        except ValueError as exc:
            raise InputError(f"Count in '{token}' must be a whole number.") from exc

    if ":" in token:
        name, raw_count = token.split(":", 1)
        if not name.strip() or not raw_count.strip():
            raise InputError(f"Invalid stock entry '{token}'. Use 'species=count'.")
        try:
            return name.strip(), int(raw_count)
        except ValueError as exc:
            raise InputError(f"Count in '{token}' must be a whole number.") from exc

    trailing = _TRAILING_COUNT.match(token)
    if trailing:
        return trailing.group("name").strip(), int(trailing.group("count"))

    return token.strip(), 1


def parse_stock_entries(
    raw_entries: list[str] | tuple[str, ...],
    catalog: SpeciesCatalog = DEFAULT_CATALOG,
) -> tuple[StockRequest, ...]:
    """Turn repeated ``--stock`` values into merged, validated requests.

    Accepted forms: ``neon tetra=8``, ``neon tetra:8``, ``neon tetra x 8``,
    ``neon tetra 8``, or a bare species name for a single fish. Commas may
    separate multiple entries inside one option value.
    """
    if not raw_entries:
        raise InputError(
            "Add at least one --stock entry, for example: "
            '--stock "neon tetra=8".'
        )

    merged: dict[str, StockRequest] = {}
    order: list[str] = []

    for raw in raw_entries:
        for token in str(raw).split(","):
            token = token.strip()
            if not token:
                continue
            name, count = _split_count(token)
            if count < 1:
                raise InputError(f"Count for '{name}' must be at least 1.")
            if count > _MAX_COUNT:
                raise InputError(f"Count for '{name}' is limited to {_MAX_COUNT}.")
            try:
                species = catalog.require(name)
            except KeyError as exc:
                raise InputError(str(exc).strip("'\"")) from exc

            if species.key in merged:
                previous = merged[species.key]
                total = previous.count + count
                if total > _MAX_COUNT:
                    raise InputError(
                        f"Combined count for '{species.name}' is limited to {_MAX_COUNT}."
                    )
                merged[species.key] = StockRequest(species=species, count=total)
            else:
                merged[species.key] = StockRequest(species=species, count=count)
                order.append(species.key)

    if not merged:
        raise InputError(
            "Add at least one --stock entry, for example: "
            '--stock "neon tetra=8".'
        )

    return tuple(merged[key] for key in order)
