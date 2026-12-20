import pytest

from wf.networks import load_zones
from wf.sim import simulate


@pytest.mark.parametrize("network", ["Net1", "L-Town"])
def test_all_open_balances_water_and_is_deterministic(network: str) -> None:
    zones = load_zones(network)
    schedule = [(zone.id, 0, 1440) for zone in zones]
    result = simulate(network, schedule)
    assert sum(result.delivered_m3.values()) <= result.total_supplied_m3 * 1.001
    assert result.total_supplied_m3 > 0
    assert result == simulate(network, schedule)
    for start, end in [(0, 720), (360, 1080)]:
        shorter = [(zone.id, start, end) for zone in zones]
        assert sum(result.delivered_m3.values()) >= sum(
            simulate(network, shorter).delivered_m3.values()
        )


@pytest.mark.parametrize("network", ["Net1", "L-Town"])
def test_closed_supply_delivers_no_water(network: str) -> None:
    result = simulate(network, [])
    assert sum(result.demand_m3.values()) > 0
    assert result.total_supplied_m3 == 0
    assert not any(result.delivered_m3.values())


def test_net3_uses_the_default_demand_pattern() -> None:
    # Net3.inp sets 190 GPM at junction 101 and uses default pattern 1.
    assert simulate("Net3", []).demand_m3["101"] == pytest.approx(1107.4638, abs=0.001)
