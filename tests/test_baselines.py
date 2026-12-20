from itertools import pairwise

import pytest

from wf.baselines import all_open, evaluate, rotation
from wf.limits import load_limits
from wf.networks import load_zones, network_names


@pytest.mark.parametrize("network", network_names())
def test_rotation_covers_supply_window_in_equal_slots(network: str) -> None:
    schedule = rotation(network)
    start, end = load_limits(network).supply_window
    assert schedule[0][1] == start
    assert schedule[-1][2] == end
    assert all(left[2] == right[1] for left, right in pairwise(schedule))
    durations = [closing - opening for _, opening, closing in schedule]
    assert max(durations) - min(durations) <= 1
    assert {zone for zone, _, _ in schedule} == {
        zone.id for zone in load_zones(network)
    }


@pytest.mark.parametrize("baseline", [all_open, rotation])
def test_net1_baselines_pass_limits(baseline) -> None:
    outcome = evaluate("Net1", baseline("Net1"))
    assert not outcome.rejected
    assert outcome.score is not None
