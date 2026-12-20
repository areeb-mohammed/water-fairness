import pytest

from wf.networks import load_zones, network_names
from wf.sim import simulate


@pytest.mark.parametrize("network", network_names())
def test_each_demand_node_has_one_zone(network: str) -> None:
    nodes = [node for zone in load_zones(network) for node in zone.demand_nodes]
    assert len(nodes) == len(set(nodes))
    assert set(nodes) == simulate(network, []).demand_m3.keys()


@pytest.mark.parametrize("network", ["Net1", "L-Town"])
def test_closed_zone_has_no_withdrawal(network: str) -> None:
    closed, *open_zones = load_zones(network)
    schedule = [(zone.id, 0, 1440) for zone in open_zones]
    result = simulate(network, schedule)
    assert all(result.delivered_m3[node] == 0 for node in closed.demand_nodes)
    assert all(
        result.delivered_m3[node] > 0
        for zone in open_zones
        for node in zone.demand_nodes
    )
