import pytest

from wf.baselines import evaluate, rotation
from wf.optimise import optimise


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_net1_search_beats_rotation(seed: int) -> None:
    best, trace = optimise("Net1", 12, seed)
    reference = evaluate("Net1", rotation("Net1"))
    assert reference.score is not None
    assert best is not None and len(trace) == 12
    assert (
        max(item.score.equity for item in trace if item.score) > reference.score.equity
    )


def test_seed_repeats_the_schedule_and_scores() -> None:
    assert optimise("Net1", 12, 1) == optimise("Net1", 12, 1)
