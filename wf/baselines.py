"""Reference supply schedules and their evaluated outcomes."""

from dataclasses import dataclass
from time import perf_counter

from wf.limits import load_limits, violations
from wf.networks import load_zones
from wf.score import Score, score
from wf.sim import simulate
from wf.types import DemandScenario, Schedule, SupplyResult


@dataclass(frozen=True)
class Evaluation:
    schedule: Schedule
    result: SupplyResult
    score: Score | None
    rejected: list[str]
    runtime_s: float


def all_open(network: str) -> Schedule:
    """Open every zone for the configured supply window."""
    start, end = load_limits(network).supply_window
    return [(zone.id, start, end) for zone in load_zones(network)]


def rotation(network: str) -> Schedule:
    """Give each zone a contiguous, equal share of the supply window."""
    start, end = load_limits(network).supply_window
    zones = load_zones(network)
    edges = [start + (end - start) * i // len(zones) for i in range(len(zones) + 1)]
    return [(zone.id, edges[i], edges[i + 1]) for i, zone in enumerate(zones)]


def evaluate(
    network: str, schedule: Schedule, scenario: DemandScenario | None = None
) -> Evaluation:
    """Simulate once and check the limits before computing any score."""
    start = perf_counter()
    result = simulate(network, schedule, scenario)
    rejected = violations(result, schedule, load_limits(network))
    return Evaluation(
        schedule,
        result,
        None if rejected else score(result),
        rejected,
        perf_counter() - start,
    )
