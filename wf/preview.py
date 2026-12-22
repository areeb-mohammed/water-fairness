"""Preview closing times independently of recorded candidate scores."""

from functools import lru_cache

from wf.baselines import Evaluation, evaluate
from wf.frozen import frozen_schedule

CLOSINGS = range(30, 1441, 30)


@lru_cache(maxsize=6)
def _openings(network: str) -> tuple[tuple[str, int], ...]:
    return tuple((zone, start) for zone, start, _ in frozen_schedule(network))


def preview(network: str, closing: int) -> Evaluation:
    """Keep every opening fixed and apply a common half-hour cutoff."""
    if closing not in CLOSINGS:
        raise ValueError("Select a half-hour closing time from 00:30 to 24:00")
    return evaluate(
        network, [(zone, start, closing) for zone, start in _openings(network)]
    )
