"""Seeded Bayesian search over zone opening and closing times."""

import tomllib
from collections.abc import Callable
from dataclasses import dataclass

import optuna

from wf.baselines import Evaluation, evaluate
from wf.limits import BUDGETS_PATH, load_limits
from wf.networks import load_zones
from wf.score import Score
from wf.sim import HydraulicError
from wf.types import Schedule

ParameterBounds = dict[str, tuple[float, float]]


@dataclass(frozen=True)
class TrialResult:
    parameters: dict[str, float]
    schedule: Schedule
    score: Score | None
    rejected: list[str]


def default_budget() -> int:
    """Return the shared hydraulic evaluation budget."""
    data = tomllib.loads(BUDGETS_PATH.read_text())
    return int(data["search"]["evaluations"])


def ranking(result: Evaluation) -> tuple[float, float]:
    """Rank accepted scores lexicographically and rejected results last."""
    if result.score is None:
        return (-1.0, -1.0)
    return result.score.equity, result.score.worst_decile


def search(
    network: str,
    budget_evals: int,
    seed: int,
    bounds: ParameterBounds,
    make_schedule: Callable[[dict[str, float]], Schedule],
    initial: dict[str, float],
    *,
    discrete: bool = False,
) -> tuple[Evaluation | None, list[TrialResult]]:
    """Tune parameters while counting each simulated trial once."""
    if budget_evals < 1:
        raise ValueError("The search needs at least one evaluation")
    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(sampler=sampler, direction="maximize")
    study.enqueue_trial(initial)
    trace: list[TrialResult] = []
    best = None
    for _ in range(budget_evals):
        trial = study.ask()
        if discrete:
            parameters = {
                key: float(trial.suggest_int(key, int(low), int(high)))
                for key, (low, high) in bounds.items()
            }
        else:
            parameters = {
                key: trial.suggest_float(key, low, high)
                for key, (low, high) in bounds.items()
            }
        schedule = make_schedule(parameters)
        try:
            result = evaluate(network, schedule)
        except (HydraulicError, ValueError) as error:
            trace.append(TrialResult(parameters, schedule, None, [str(error)]))
            study.tell(trial, -1.0)
            continue
        trace.append(TrialResult(parameters, schedule, result.score, result.rejected))
        study.tell(trial, ranking(result)[0])
        if result.score is not None and (
            best is None or ranking(result) > ranking(best)
        ):
            best = result
    return best, trace


def optimise(
    network: str, budget_evals: int, seed: int
) -> tuple[Schedule | None, list[TrialResult]]:
    """Search zone timing on a grid of up to 15 minutes."""
    best, trace = optimise_evaluation(network, budget_evals, seed)
    return best.schedule if best else None, trace


def optimise_evaluation(
    network: str, budget_evals: int, seed: int
) -> tuple[Evaluation | None, list[TrialResult]]:
    """Return the winning result without a further hydraulic evaluation."""
    start, end = load_limits(network).supply_window
    zones = load_zones(network)
    edges = list(range(start, end, 15)) + [end]
    last = len(edges) - 1
    bounds = {
        f"{zone.id}_{side}": (0.0, float(last))
        for zone in zones
        for side in ("open", "close")
    }
    initial = {
        key: 0.0 if key.endswith("_open") else float(last // 2) for key in bounds
    }

    def schedule(parameters: dict[str, float]) -> Schedule:
        slots = []
        for zone in zones:
            a, b = sorted(
                (
                    int(parameters[f"{zone.id}_open"]),
                    int(parameters[f"{zone.id}_close"]),
                )
            )
            if a == b:
                a, b = min(a, last - 1), min(b + 1, last)
            slots.append((zone.id, edges[a], edges[b]))
        return slots

    return search(network, budget_evals, seed, bounds, schedule, initial, discrete=True)
