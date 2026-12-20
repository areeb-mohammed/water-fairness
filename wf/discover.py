"""Run and replay budgeted hybrid schedule discovery."""

import argparse
import json
import os
import random
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from uuid import uuid4

import optuna

from wf import candidate
from wf.baselines import Evaluation, evaluate
from wf.candidate_input import network_info, worst_zones
from wf.codex_call import call, log_usage
from wf.evaluation_budget import (
    LEDGER_ENV,
    BudgetExhausted,
    first_check,
    remaining,
    start_budget,
)
from wf.limits import load_limits
from wf.networks import network_names
from wf.optimise import ranking, search
from wf.router import TaskKind, Usage, exceeded_budget, route, within_budget
from wf.sim import HydraulicError

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples" / "candidates"
PROMPTS = ROOT / "prompts"


@dataclass(frozen=True)
class ArchiveEntry:
    path: str
    parent: str | None
    family: str
    idea: str
    params: dict[str, float]
    evaluation: Evaluation
    evaluations: int


def _midpoints(bounds: dict[str, tuple[float, float]]) -> dict[str, float]:
    return {name: (low + high) / 2 for name, (low, high) in bounds.items()}


def _select(archive: list[ArchiveEntry]) -> list[ArchiveEntry]:
    ordered = sorted(archive, key=lambda entry: ranking(entry.evaluation), reverse=True)
    selected = ordered[:5]
    if len(selected) == 5 and len({entry.family for entry in selected}) == 1:
        other = next(
            (entry for entry in ordered[5:] if entry.family != selected[0].family), None
        )
        if other:
            selected[-1] = other
    return selected


def _write_run(
    directory: Path,
    network: str,
    seed: int,
    budget: int,
    used: int,
    usage: Usage,
    archive: list[ArchiveEntry],
    initial_acceptance: list[bool],
    budget_overrun: bool,
) -> None:
    best = max(archive, key=lambda entry: ranking(entry.evaluation), default=None)
    report = {
        "network": network,
        "seed": seed,
        "budget": budget,
        "evaluations": used,
        "created_at": datetime.now(UTC).isoformat(),
        "usage": asdict(usage),
        "best": asdict(best) if best else None,
        "archive": [asdict(entry) for entry in archive],
        "initial_acceptance": initial_acceptance,
        "budget_overrun": budget_overrun,
    }
    (directory / "archive.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )


def discover(
    network: str,
    budget: int,
    seed: int,
    directory: Path,
    *,
    executable: tuple[str, ...] = ("codex",),
    max_calls: int = 5,
    method: str = "codex_loop",
    effort: str | None = None,
    target_score: float = 1.0,
    cost_cap: float | None = None,
) -> Path:
    """Build a traceable archive and tune proposals within budget."""
    if network == "Ky8":
        raise ValueError("Ky8 is reserved for transfer evaluation")
    if budget < 3:
        raise ValueError("Discovery needs at least three evaluations")
    if method not in {"codex_loop", "single_call"}:
        raise ValueError("Unknown discovery method")
    if not 0 <= target_score <= 1 or max_calls < 0:
        raise ValueError("Check the target score and model call limit")
    directory = directory.resolve()
    files = directory / "candidates"
    files.mkdir(parents=True, exist_ok=False)
    ledger = directory / "evaluations.db"
    start_budget(ledger, budget)
    previous_ledger = os.environ.get(LEDGER_ENV)
    os.environ[LEDGER_ENV] = str(ledger)
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    rng = random.Random(seed)
    archive: list[ArchiveEntry] = []
    initial_acceptance: list[bool] = []
    usage = Usage()
    failures: dict[TaskKind, int] = {}
    usage_path = directory.parent / "usage.csv"
    log_path = directory / "log.md"
    log_path.write_text(
        f"# {network} discovery\n\nHydraulic budget {budget}.\n", encoding="utf-8"
    )
    try:
        net = network_info(network)
        for seed_path in sorted(EXAMPLES.glob("*.py")):
            path = files / seed_path.name
            shutil.copyfile(seed_path, path)
            params = _midpoints(candidate.parameters(path))
            outcome = evaluate(network, candidate.run(path, net, params))
            if outcome.score:
                archive.append(
                    ArchiveEntry(
                        path.name,
                        None,
                        path.stem,
                        "Hand-written seed",
                        params,
                        outcome,
                        1,
                    )
                )
        for i in range(max_calls):
            if (
                not archive
                or remaining(ledger) == 0
                or max(ranking(x.evaluation)[0] for x in archive) >= target_score
            ):
                break
            kind: TaskKind = "new_family" if i % 3 == 0 else "mutate"
            override = effort if effort == "max" or kind == "mutate" else None
            selected = route(kind, failures.get(kind, 0), override)
            if not within_budget(selected.model, usage, cost_cap):
                with log_path.open("a", encoding="utf-8") as log:
                    log.write(
                        "\nStopped at the reserved token or estimated cost budget.\n"
                    )
                break
            parent = rng.choice(_select(archive))
            path = files / f"candidate_{i + 1:03d}.py"
            before = ranking(parent.evaluation)[0]
            pre_calls = remaining(ledger)
            task_prompt = (PROMPTS / f"{kind}.md").read_text(encoding="utf-8")
            if method == "single_call":
                task_prompt = (
                    "Use the evolve-schedule skill to propose one schedule strategy. "
                    "Return Python source only, without fences. Do not run commands."
                )
            prompt = (
                task_prompt
                + f"\nNetwork {network}. Candidate path {path}. Python interpreter {sys.executable}.\n"
                + f"Limits {load_limits(network)}. Parent score {parent.evaluation.score}.\n"
                + f"Worst zones {worst_zones(network, parent.evaluation.result)}.\n\n"
                + (files / parent.path).read_text(encoding="utf-8")
            )
            result_usage = Usage()
            after = None
            message = ""
            first_tuning_check = False
            try:
                reply = call(
                    selected,
                    prompt,
                    directory / f"codex-{i + 1:03d}.txt",
                    read_only=method == "single_call",
                    executable=executable,
                )
                result_usage = reply.usage
                if reply.returncode != 0:
                    raise ValueError(f"Codex exited with status {reply.returncode}")
                if method == "single_call":
                    path.write_text(reply.message, encoding="utf-8")
                bounds = candidate.parameters(path)
                trials = min(10 if bounds else 1, remaining(ledger))
                if trials == 0:
                    raise BudgetExhausted("No evaluations remain for candidate tuning")
                best, trace = search(
                    network,
                    trials,
                    seed + i,
                    bounds,
                    partial(candidate.run, path, net),
                    _midpoints(bounds),
                )
                first_tuning_check = trace[0].score is not None
                if best is None:
                    raise ValueError("All trials failed validation or hydraulic limits")
                after = ranking(best)[0]
                best_trial = next(
                    trial
                    for trial in trace
                    if trial.schedule == best.schedule and trial.score == best.score
                )
                family = f"family-{i + 1}" if kind == "new_family" else parent.family
                idea = (
                    reply.message.strip()[:1200]
                    if method == "codex_loop"
                    else "Single model reply"
                )
                archive.append(
                    ArchiveEntry(
                        path.name,
                        parent.path,
                        family,
                        idea,
                        best_trial.parameters,
                        best,
                        pre_calls - remaining(ledger),
                    )
                )
                message = (
                    f"{kind} from {parent.path}, equity {before:.4f} to {after:.4f}."
                )
                failures[kind] = 0
            except (
                BudgetExhausted,
                HydraulicError,
                OSError,
                ValueError,
                subprocess.TimeoutExpired,
            ) as error:
                failures[kind] = failures.get(kind, 0) + 1
                message = (
                    f"{kind} from {parent.path} did not enter the archive. {error}"
                )
            finally:
                first = first_check(ledger, path)
                initial_acceptance.append(
                    first_tuning_check if first is None else first
                )
                usage = Usage(
                    usage.input_tokens + result_usage.input_tokens,
                    usage.cached_tokens + result_usage.cached_tokens,
                    usage.output_tokens + result_usage.output_tokens,
                    usage.cost_usd + result_usage.cost_usd,
                )
                log_usage(
                    usage_path, directory.name, selected, result_usage, before, after
                )
                budget_overrun = exceeded_budget(usage, cost_cap)
                with log_path.open("a", encoding="utf-8") as log:
                    log.write(
                        f"\n- {message} {remaining(ledger)} hydraulic evaluations remain.\n"
                    )
                    if budget_overrun:
                        log.write(
                            "\nStopped after the model reported usage above the configured budget.\n"
                        )
                _write_run(
                    directory,
                    network,
                    seed,
                    budget,
                    budget - remaining(ledger),
                    usage,
                    archive,
                    initial_acceptance,
                    budget_overrun,
                )
            if budget_overrun:
                break
    finally:
        if previous_ledger is None:
            os.environ.pop(LEDGER_ENV, None)
        else:
            os.environ[LEDGER_ENV] = previous_ledger
    _write_run(
        directory,
        network,
        seed,
        budget,
        budget - remaining(ledger),
        usage,
        archive,
        initial_acceptance,
        exceeded_budget(usage, cost_cap),
    )
    return directory / "archive.json"


def replay(directory: Path, relative_tolerance: float = 0.0) -> dict[str, object]:
    """Replay saved programs with their recorded parameters and compare scores."""
    archive = json.loads((directory / "archive.json").read_text(encoding="utf-8"))
    best = archive["best"]
    if not best:
        raise ValueError("The recorded run has no accepted candidate")
    net = network_info(archive["network"])
    replayed_best = None
    for entry in archive["archive"]:
        data = entry["evaluation"]
        schedule = candidate.run(
            directory / "candidates" / entry["path"], net, entry["params"]
        )
        if [list(slot) for slot in schedule] != data["schedule"]:
            raise ValueError(f"Replay schedule changed for {entry['path']}")
        result = evaluate(archive["network"], schedule)
        if not result.score or any(
            abs(value - data["score"][field])
            > relative_tolerance * abs(data["score"][field])
            for field, value in asdict(result.score).items()
        ):
            raise ValueError(f"Replay score changed for {entry['path']}")
        if entry["path"] == best["path"]:
            replayed_best = asdict(result.score)
    return {
        "network": archive["network"],
        "score": replayed_best,
        "evaluations": archive["evaluations"],
        "usage": archive["usage"],
    }


def main() -> int:
    """Run a discovery search or verify a recorded run."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--network", choices=network_names(), default="Net1")
    parser.add_argument("--budget-evals", type=int, default=50)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--max-calls", type=int, default=5)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    if args.replay:
        print(json.dumps(replay(args.replay), indent=2))
    else:
        directory = (
            args.output
            or Path("runs") / f"{args.network}-{args.seed}-{uuid4().hex[:8]}"
        )
        print(
            discover(
                args.network,
                args.budget_evals,
                args.seed,
                directory,
                max_calls=args.max_calls,
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
