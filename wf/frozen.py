"""Evaluate the archived L-Town winner without any model service or tuning."""

import json
import tomllib
from functools import lru_cache
from pathlib import Path

from wf.baselines import Evaluation, evaluate
from wf.candidate import run
from wf.candidate_input import network_info
from wf.limits import BUDGETS_PATH
from wf.networks import load_zones
from wf.scenarios import scenarios
from wf.types import DemandScenario, Schedule

REFERENCE = Path(__file__).resolve().parents[1] / "runs/summary/ltown-reference"


def frozen_schedule(network: str) -> Schedule:
    """Run the exact winning source with its recorded parameters."""
    best = json.loads((REFERENCE / "archive.json").read_text(encoding="utf-8"))["best"]
    schedule = run(
        REFERENCE / "candidates" / best["path"], network_info(network), best["params"]
    )
    if not schedule or any((start, end) != (0, 1140) for _, start, end in schedule):
        raise ValueError("The recorded midnight to 19:00 rule changed")
    return schedule


@lru_cache(maxsize=6)
def nominal(network: str) -> Evaluation:
    """Return the fixed program's nominal simulation including rejected results."""
    return evaluate(network, frozen_schedule(network))


def demand_samples(network: str, count: int) -> list[DemandScenario]:
    """Use the same node order, seed and demand spread for study and replay."""
    spread = tomllib.loads(BUDGETS_PATH.read_text())["search"]["scenario_spread"]
    nodes = (n for zone in load_zones(network) for n in zone.demand_nodes)
    return scenarios(nodes, count, 1, spread)
