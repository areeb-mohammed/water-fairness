"""Score the adequacy and distribution of household supply."""

from dataclasses import dataclass
from math import ceil, fsum, isfinite

from wf.types import SupplyResult


@dataclass(frozen=True)
class Score:
    equity: float
    worst_decile: float
    gini: float


def supply_ratios(result: SupplyResult) -> dict[str, float]:
    """Return capped delivery fractions for positive-demand nodes."""
    ratios = {}
    if result.delivered_m3.keys() != result.demand_m3.keys():
        raise ValueError("Demand and delivery must cover the same nodes")
    for node, demand in result.demand_m3.items():
        delivered = result.delivered_m3[node]
        if (
            not isfinite(demand)
            or not isfinite(delivered)
            or min(demand, delivered) < 0
        ):
            raise ValueError(f"Invalid volume for node {node}")
        if demand > 0:
            ratios[node] = min(1.0, delivered / demand)
    return ratios


def score(result: SupplyResult) -> Score:
    """Report minimum service, lower-decile service and Gini."""
    ratios = supply_ratios(result)
    if not ratios:
        raise ValueError("Equity requires at least one positive-demand node")
    values = sorted(ratios.values())
    count = len(values)
    cutoff_index = ceil(count / 10) - 1
    cutoff = values[cutoff_index]
    below = [node for node, ratio in ratios.items() if ratio < cutoff]
    tied = [node for node, ratio in ratios.items() if ratio == cutoff]
    tied_share = (cutoff_index + 1 - len(below)) / len(tied)
    tied_demand = tied_share * fsum(result.demand_m3[node] for node in tied)
    tail_volume = (
        fsum(ratios[node] * result.demand_m3[node] for node in below)
        + cutoff * tied_demand
    )
    tail_demand = fsum(result.demand_m3[node] for node in below) + tied_demand
    total_ratio = fsum(values)
    gini = (
        fsum((2 * i + 1 - count) * ratio for i, ratio in enumerate(values))
        / (count * total_ratio)
        if total_ratio > 0
        else 0.0
    )
    return Score(values[0], tail_volume / tail_demand, gini)
