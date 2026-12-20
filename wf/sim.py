"""Pressure-driven supply with household storage."""

import itertools
import warnings
from collections import defaultdict
from dataclasses import replace
from math import gcd, isfinite
from typing import cast

from epyt import epanet  # type: ignore[import-untyped]

from wf.evaluation_budget import count_evaluation
from wf.networks import load_zones, open_network
from wf.types import DemandScenario, Schedule, SupplyResult

DAY_S = 86400
STEP_S = 900
PRESSURE_HEAD_M = 15.0
REFILL_FACTOR = 3.0
METRES_PER_FOOT = 0.3048
PSI_PER_METRE = 1.42233433
KPA_PER_METRE = 9.80665
FLOW_M3_PER_S = {
    "CFS": 0.028316846592,
    "GPM": 0.003785411784 / 60,
    "MGD": 3785.411784 / DAY_S,
    "IMGD": 4546.09 / DAY_S,
    "AFD": 1233.48183754752 / DAY_S,
    "LPS": 0.001,
    "LPM": 0.001 / 60,
    "MLD": 1000 / DAY_S,
    "CMH": 1 / 3600,
    "CMD": 1 / DAY_S,
    "CMS": 1.0,
}
US_FLOW_UNITS = {"CFS", "GPM", "MGD", "IMGD", "AFD"}


class HydraulicError(RuntimeError):
    """A hydraulic solve could not produce a result for the full day."""


def schedule_windows(
    schedule: Schedule, zones: set[str]
) -> dict[str, list[tuple[int, int]]]:
    """Validate non-overlapping, minute-based windows and convert to seconds."""
    windows: dict[str, list[tuple[int, int]]] = defaultdict(list)
    for zone, opening, closing in schedule:
        if zone not in zones:
            raise ValueError(f"Unknown supply zone {zone!r}")
        if (
            type(opening) is not int
            or type(closing) is not int
            or not 0 <= opening < closing <= 1440
        ):
            raise ValueError(f"Invalid supply window for {zone}")
        windows[zone].append((opening * 60, closing * 60))
    for zone, periods in windows.items():
        periods.sort()
        if any(end > start for (_, end), (start, _) in itertools.pairwise(periods)):
            raise ValueError(f"Overlapping supply windows for {zone}")
    return windows


def simulate(
    network: str, schedule: Schedule, demand_scenario: DemandScenario | None = None
) -> SupplyResult:
    """Run one day from empty household storage and source initial conditions."""
    count_evaluation()
    with open_network(network) as model:
        node_zones = {
            node: zone.id for zone in load_zones(network) for node in zone.demand_nodes
        }
        with warnings.catch_warnings(record=True) as issues:
            warnings.simplefilter("always", UserWarning)
            result = _simulate(model, schedule, demand_scenario or {}, node_zones)
        hydraulic = tuple(
            sorted(
                {
                    str(issue.message)
                    for issue in issues
                    if any(
                        phrase in str(issue.message).lower()
                        for phrase in (
                            "hydraulically",
                            "cannot deliver enough",
                            "disconnected",
                            "negative pressures",
                            "cannot deliver flow",
                        )
                    )
                }
            )
        )
        for issue in issues:
            if str(issue.message) not in hydraulic:
                warnings.warn_explicit(
                    issue.message, issue.category, issue.filename, issue.lineno
                )
        return replace(result, hydraulic_warnings=hydraulic)


def _simulate(
    model: epanet,
    schedule: Schedule,
    scenario: DemandScenario,
    node_zones: dict[str, str],
) -> SupplyResult:
    units = model.getFlowUnits()
    flow_conversion = FLOW_M3_PER_S[units]
    pressure_conversion = {
        "PSI": 1 / PSI_PER_METRE,
        "KPA": 1 / KPA_PER_METRE,
        "METERS": 1.0,
    }[model.getOptionsPressureUnits()]
    node_ids = model.getNodeNameID()
    categories = model.getNodeBaseDemands()
    pattern_ids = model.getNodeDemandPatternIndex()
    default_pattern = int(model.getOptionsDemandPattern())
    patterns = model.getPattern()
    lengths = model.getPatternLengths()
    pattern_step = model.getTimePatternStep()
    pattern_start = model.getTimePatternStart()
    multiplier = model.getOptionsPatternDemandMultiplier()
    demand_nodes = {
        index: node_ids[index - 1]
        for index in model.getNodeJunctionIndex()
        if any(values[index - 1] > 0 for values in categories.values())
    }
    unknown = set(scenario) - set(demand_nodes.values())
    if unknown or any(not isfinite(scale) or scale < 0 for scale in scenario.values()):
        raise ValueError(
            "Demand scenario needs known demand nodes and finite nonnegative factors"
        )

    if set(demand_nodes.values()) != node_zones.keys():
        raise ValueError("Zone assignments must cover every demand node")
    zones = {index: node_zones[name] for index, name in demand_nodes.items()}
    windows = schedule_windows(schedule, set(zones.values()))
    boundaries = [
        second
        for periods in windows.values()
        for period in periods
        for second in period
    ]
    step = gcd(STEP_S, pattern_step, *boundaries)
    demand = dict.fromkeys(demand_nodes, 0.0)
    delivered = dict.fromkeys(demand_nodes, 0.0)
    minimum: dict[int, float | None] = dict.fromkeys(demand_nodes)
    storage = dict.fromkeys(demand_nodes, 0.0)
    requested = dict.fromkeys(demand_nodes, 0.0)
    base_categories: dict[int, list[tuple[int, float, int]]] = {}
    for index, name in demand_nodes.items():
        factor = scenario.get(name, 1.0)
        base_categories[index] = [
            (
                category,
                float(values[index - 1]) * factor,
                int(pattern_ids[category][index - 1]) or default_pattern,
            )
            for category, values in categories.items()
            if values[index - 1] > 0
        ]
    capacity = {
        index: sum(
            float(values[index - 1])
            for values in categories.values()
            if values[index - 1] > 0
        )
        * 21600
        * multiplier
        for index in demand_nodes
    }
    total_supplied = 0.0
    model.setDemandModel("PDA", 0, PRESSURE_HEAD_M / pressure_conversion, 0.5)
    model.setTimeSimulationDuration(DAY_S)
    model.setTimeHydraulicStep(step)
    model.openHydraulicAnalysis()
    try:
        model.initializeHydraulicAnalysis(0)
        time_s = 0
        previous: dict[tuple[int, int], float] = {}
        while time_s < DAY_S:
            period = (time_s + pattern_start) // pattern_step
            active = {
                zone
                for zone, periods in windows.items()
                if any(start <= time_s < end for start, end in periods)
            }
            for index, values in base_categories.items():
                rate = (
                    sum(
                        base
                        * (
                            float(patterns[pattern - 1][period % lengths[pattern - 1]])
                            if pattern > 0
                            else 1.0
                        )
                        for _, base, pattern in values
                    )
                    * multiplier
                )
                requested[index] = rate
                refill = (
                    min(
                        REFILL_FACTOR,
                        1 + (capacity[index] - storage[index]) / (rate * step),
                    )
                    if rate
                    else 1.0
                )
                for category, base, _ in values:
                    target = base * refill if zones[index] in active else 0.0
                    key = index, category
                    if previous.get(key) != target:
                        model.api.ENsetbasedemand(index, category, target)
                        previous[key] = target
            solved = cast(int, model.runHydraulicAnalysis())
            if solved != time_s:
                raise HydraulicError(
                    f"EPANET returned {solved} s for a step at {time_s} s"
                )
            flows = model.getNodeActualDemand()
            pressures = model.getNodePressure()
            elapsed = cast(int, model.nextHydraulicAnalysisStep())
            if elapsed <= 0:
                raise HydraulicError(
                    f"EPANET stopped before the end of the daily simulation at {time_s} s"
                )
            for index in demand_nodes:
                supply = (
                    max(0.0, float(flows[index - 1])) * elapsed
                    if zones[index] in active
                    else 0.0
                )
                need = requested[index] * elapsed
                available = storage[index] + supply
                served = min(need, available)
                storage[index] = min(capacity[index], available - served)
                total_supplied += supply
                demand[index] += need
                delivered[index] += served
                if supply > 1e-9:
                    pressure = float(pressures[index - 1]) * pressure_conversion
                    previous_minimum = minimum[index]
                    minimum[index] = (
                        pressure
                        if previous_minimum is None
                        else min(pressure, previous_minimum)
                    )
            time_s += elapsed
    finally:
        model.closeHydraulicAnalysis()
    return SupplyResult(
        {name: demand[index] * flow_conversion for index, name in demand_nodes.items()},
        {
            name: delivered[index] * flow_conversion
            for index, name in demand_nodes.items()
        },
        {name: minimum[index] for index, name in demand_nodes.items()},
        total_supplied * flow_conversion,
        len(schedule) * 2,
    )
