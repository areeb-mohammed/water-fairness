"""Seeded demand scenarios for robustness experiments."""

from collections.abc import Iterable
from math import isfinite
from random import Random

from wf.types import DemandScenario


def scenarios(
    nodes: Iterable[str], count: int, seed: int, spread: float
) -> list[DemandScenario]:
    """Draw positive independent factors with median one."""
    if count < 1 or not isfinite(spread) or spread < 0:
        raise ValueError("Use a positive scenario count and finite nonnegative spread")
    rng = Random(seed)
    names = sorted(set(nodes))
    return [
        {node: rng.lognormvariate(0.0, spread) for node in names} for _ in range(count)
    ]
