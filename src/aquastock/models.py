"""Typed data structures used by AquaStock."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Species:
    key: str
    name: str
    scientific_name: str
    adult_size_in: float
    temp_min_f: float
    temp_max_f: float
    ph_min: float
    ph_max: float
    min_tank_gallons: float
    min_school: int
    temperament: str
    waste_factor: float
    fin_nipper: bool = False
    long_fins: bool = False
    predator: bool = False
    prey_risk: bool = True
    note: str = ""
    aliases: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class StockRequest:
    species: Species
    count: int


@dataclass(frozen=True)
class StockLine:
    species: Species
    count: int
    load_per_fish: float
    total_load: float


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    message: str

    @property
    def label(self) -> str:
        return self.severity.upper()


@dataclass(frozen=True)
class Analysis:
    gallons: float
    filter_gph: float
    filter_assumed: bool
    turnover_per_hour: float
    capacity_units: float
    lines: tuple[StockLine, ...]
    total_load: float
    load_percent: float
    load_status: str
    load_status_code: str
    temp_overlap: tuple[float, float] | None
    target_temp_f: float | None
    ph_overlap: tuple[float, float] | None
    target_ph: float | None
    findings: tuple[Finding, ...]
    status: str
    status_code: str


@dataclass(frozen=True)
class ChangeWeek:
    week: int
    percent: int
    changes: int
    gallons_per_change: float
    total_gallons: float
    tests: tuple[str, ...]
    note: str


@dataclass(frozen=True)
class Schedule:
    weeks: tuple[ChangeWeek, ...]
    new_tank: bool
    nitrate_target_ppm: int


@dataclass(frozen=True)
class ExplainResult:
    ok: bool
    text: str | None = None
    error: str | None = None
