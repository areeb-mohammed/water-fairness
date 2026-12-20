"""Prepare local inputs and diagnostics for schedule candidates."""

from statistics import mean

from wf.limits import load_limits
from wf.networks import load_zones, open_network
from wf.sim import METRES_PER_FOOT, US_FLOW_UNITS, simulate
from wf.types import NetworkInfo, SupplyResult, ZoneInfo


def network_info(
    network: str, demand_reference: SupplyResult | None = None
) -> NetworkInfo:
    """Assemble the immutable data available to candidate code."""
    reference = demand_reference or simulate(network, [])
    with open_network(network) as model:
        units = model.getFlowUnits()
        factor = METRES_PER_FOOT if units in US_FLOW_UNITS else 1.0
        elevations = {
            node: float(elevation) * factor
            for node, elevation in zip(
                model.getNodeNameID(), model.getNodeElevations(), strict=True
            )
        }
    limits = load_limits(network)
    zones = tuple(
        ZoneInfo(
            zone.id,
            sum(reference.demand_m3[node] for node in zone.demand_nodes),
            mean(elevations[node] for node in zone.demand_nodes),
            zone.distance_links,
        )
        for zone in load_zones(network)
    )
    return NetworkInfo(network, zones, limits.supply_window, limits.volume_m3)


def worst_zones(network: str, result: SupplyResult) -> list[tuple[str, float]]:
    """Rank the five lowest zone-level delivered demand fractions."""
    ratios = []
    for zone in load_zones(network):
        demand = sum(result.demand_m3[node] for node in zone.demand_nodes)
        delivered = sum(
            min(result.delivered_m3[node], result.demand_m3[node])
            for node in zone.demand_nodes
        )
        if demand > 0:
            ratios.append((zone.id, delivered / demand))
    return sorted(ratios, key=lambda item: (item[1], item[0]))[:5]
