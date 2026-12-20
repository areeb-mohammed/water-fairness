import pytest

from wf.sim import simulate


@pytest.mark.parametrize("network", ["Net1", "L-Town"])
def test_all_open_balances_water_and_is_deterministic(network: str) -> None:
    schedule = [("1", 0, 1440)]
    result = simulate(network, schedule)
    assert sum(result.delivered_m3.values()) <= result.total_supplied_m3 * 1.001
    assert result.total_supplied_m3 > 0
    assert result == simulate(network, schedule)
    for shorter in [[("1", 0, 720)], [("1", 360, 1080)]]:
        assert sum(result.delivered_m3.values()) >= sum(
            simulate(network, shorter).delivered_m3.values()
        )


@pytest.mark.parametrize("network", ["Net1", "L-Town"])
def test_closed_supply_delivers_no_water(network: str) -> None:
    result = simulate(network, [])
    assert sum(result.demand_m3.values()) > 0
    assert result.total_supplied_m3 == 0
    assert not any(result.delivered_m3.values())
