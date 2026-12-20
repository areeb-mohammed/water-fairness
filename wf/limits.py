"""Check a simulated schedule against its benchmark limits."""

import tomllib
from collections import Counter
from dataclasses import dataclass
from math import fsum, isfinite
from pathlib import Path

from wf.types import Schedule, SupplyResult

BUDGETS_PATH = Path(__file__).resolve().parents[1] / "data" / "budgets.toml"


@dataclass(frozen=True)
class Limits:
    volume_m3: float
    minimum_pressure_m: float
    supply_window: tuple[int, int]


def load_limits(network: str) -> Limits:
    """Load the network's volume, pressure and supply window."""
    data = tomllib.loads(BUDGETS_PATH.read_text())
    if network not in data or network == "search":
        raise ValueError(f"No budget for {network}")
    record = data[network]
    return Limits(
        record["volume_m3"],
        record["minimum_pressure_m"],
        tuple(record["supply_window"]),
    )


def violations(result: SupplyResult, schedule: Schedule, limits: Limits) -> list[str]:
    """Return reasons the simulated schedule cannot be scored."""
    problems = []
    if (
        not isfinite(result.total_supplied_m3)
        or not 0 <= result.total_supplied_m3 <= limits.volume_m3
    ):
        problems.append("daily volume exceeds budget or is invalid")
    if any(
        pressure is not None
        and (not isfinite(pressure) or pressure < limits.minimum_pressure_m)
        or pressure is None
        and result.delivered_m3.get(node, 0) > 0
        for node, pressure in result.minimum_pressure_m.items()
    ) or any(
        volume > 0 and node not in result.minimum_pressure_m
        for node, volume in result.delivered_m3.items()
    ):
        problems.append("served-node pressure below minimum or unavailable")
    if any(count > 1 for count in Counter(zone for zone, _, _ in schedule).values()):
        problems.append("more than two valve operations in a zone")
    elif result.valve_operations != 2 * len(schedule):
        problems.append("reported valve operations disagree with schedule")
    start, end = limits.supply_window
    if any(not start <= opening < closing <= end for _, opening, closing in schedule):
        problems.append("supply outside daily window")
    if result.hydraulic_warnings:
        problems.append("hydraulic solver reported instability or imbalance")
    volumes = result.delivered_m3.values()
    if any(not isfinite(volume) or volume < 0 for volume in volumes) or (
        isfinite(result.total_supplied_m3)
        and result.total_supplied_m3 >= 0
        and fsum(volumes) > result.total_supplied_m3 * 1.001
    ):
        problems.append("delivered water exceeds supply or is invalid")
    return problems
