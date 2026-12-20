"""Shared schedule and result types."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import TypeAlias

Schedule: TypeAlias = list[tuple[str, int, int]]
DemandScenario: TypeAlias = Mapping[str, float]


@dataclass(frozen=True)
class SupplyResult:
    demand_m3: dict[str, float]
    delivered_m3: dict[str, float]
    minimum_pressure_m: dict[str, float | None]
    total_supplied_m3: float
    valve_operations: int
    hydraulic_warnings: tuple[str, ...] = ()
