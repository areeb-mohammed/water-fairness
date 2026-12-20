"""Shared schedule and result types."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import TypeAlias

Schedule: TypeAlias = list[tuple[str, int, int]]
DemandScenario: TypeAlias = Mapping[str, float]


@dataclass(frozen=True)
class ZoneInfo:
    id: str
    demand_m3: float
    elevation_m: float
    distance_links: int


@dataclass(frozen=True)
class NetworkInfo:
    name: str
    zones: tuple[ZoneInfo, ...]
    supply_window: tuple[int, int]
    budget_m3: float


@dataclass(frozen=True)
class SupplyResult:
    demand_m3: dict[str, float]
    delivered_m3: dict[str, float]
    minimum_pressure_m: dict[str, float | None]
    total_supplied_m3: float
    valve_operations: int
    hydraulic_warnings: tuple[str, ...] = ()
