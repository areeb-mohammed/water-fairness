"""Evaluate fixed, Bayesian and archived schedules under demand uncertainty."""

import argparse
import csv
import json
import tomllib
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib
import numpy as np

from wf.baselines import all_open, evaluate, rotation
from wf.limits import BUDGETS_PATH
from wf.networks import load_zones, network_names
from wf.scenarios import scenarios
from wf.sim import HydraulicError
from wf.types import Schedule

matplotlib.use("Agg")
from matplotlib import pyplot as plt

ROOT = Path("runs/summary")


def interval(values: list[float]) -> tuple[float, float, float]:
    """Return the median and central 95% empirical interval."""
    lower, median, upper = np.percentile(values, [2.5, 50, 97.5])
    return float(lower), float(median), float(upper)


def benchmark_schedules(network: str) -> dict[str, Schedule]:
    """Collect nominally accepted schedules with available evidence."""
    schedules = {"all_open": all_open(network), "rotation": rotation(network)}
    rejected = json.loads((ROOT / "baselines-rejected.json").read_text())
    for method in list(schedules):
        if f"{network}/{method}" in rejected:
            del schedules[method]
    results = json.loads((ROOT / "optimiser.json").read_text())
    bayes = [
        run["best"] for run in results if run["network"] == network and run["best"]
    ]
    if bayes:
        best = max(
            bayes,
            key=lambda item: (item["score"]["equity"], item["score"]["worst_decile"]),
        )
        schedules["bayes_opt"] = [tuple(slot) for slot in best["schedule"]]
    archived = []
    for path in [
        *Path("runs").glob("*/*/archive.json"),
        ROOT / "reference/archive.json",
    ]:
        if path.exists():
            record = json.loads(path.read_text(encoding="utf-8"))
            if (
                record["network"] == network
                and record["best"]
                and not record.get("historical")
            ):
                archived.append(record["best"]["evaluation"])
    if archived:
        best = max(
            archived,
            key=lambda item: (item["score"]["equity"], item["score"]["worst_decile"]),
        )
        schedules["codex"] = [tuple(slot) for slot in best["schedule"]]
    return schedules


def _assess(job: tuple[str, str, Schedule, int, int, float]) -> dict[str, object]:
    network, name, schedule, count, seed, spread = job
    nodes = (node for zone in load_zones(network) for node in zone.demand_nodes)
    values = []
    warnings: Counter[str] = Counter()
    for sample in scenarios(nodes, count, seed, spread):
        try:
            result = evaluate(network, schedule, sample)
        except HydraulicError as error:
            warnings[str(error)] += 1
            continue
        if result.score:
            values.append(result.score.equity)
        else:
            warnings.update(result.rejected)
    lower, median, upper = interval(values) if values else ("", "", "")
    return {
        "network": network,
        "method": name,
        "scenarios": count,
        "accepted": len(values),
        "lower": lower,
        "median": median,
        "upper": upper,
        "rejections": json.dumps(warnings, sort_keys=True),
    }


def draw(rows: list[dict[str, object]], output: Path) -> None:
    """Plot score intervals and identify rows with no accepted scenarios."""
    accepted = [row for row in rows if isinstance(row["median"], float)]
    fig, axis = plt.subplots(figsize=(8.5, max(3, len(accepted) * 0.32 + 1.3)))
    colors = {
        "all_open": "#1f5f8b",
        "rotation": "#b8741a",
        "bayes_opt": "#1b1d1f",
        "codex": "#a33a2e",
    }
    labels = {"all_open": "All open", "rotation": "Rotation", "bayes_opt": "Bayesian timing",
              "codex": "Codex discovery"}
    for index, row in enumerate(accepted):
        median = float(str(row["median"]))
        lower, upper = (float(str(row[key])) for key in ("lower", "upper"))
        axis.errorbar(
            median * 100,
            index,
            xerr=[[100 * (median - lower)], [100 * (upper - median)]],
            fmt="o",
            color=colors[str(row["method"])],
            capsize=3,
        )
    axis.set_yticks(
        list(range(len(accepted))),
        [f"{row['network']} · {labels[str(row['method'])]}" for row in accepted],
    )
    axis.set_xlabel("Equity (% of demand at worst-served node)")
    axis.set_xlim(0, 101)
    axis.invert_yaxis()
    axis.grid(axis="x", linewidth=0.5, color="#d9d6cf")
    fig.tight_layout()
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=200)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--network", action="append", choices=network_names())
    parser.add_argument(
        "--method",
        action="append",
        choices=("all_open", "rotation", "bayes_opt", "codex"),
    )
    parser.add_argument("--output", type=Path, default=ROOT / "robustness.csv")
    parser.add_argument("--figure", type=Path, default=Path("figures/robustness.png"))
    args = parser.parse_args()
    spread = tomllib.loads(BUDGETS_PATH.read_text())["search"]["scenario_spread"]
    jobs = [
        (network, method, schedule, args.count, args.seed, spread)
        for network in args.network or network_names()
        for method, schedule in benchmark_schedules(network).items()
        if not args.method or method in args.method
    ]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(_assess, jobs))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as output:
        columns = (
            "network",
            "method",
            "scenarios",
            "accepted",
            "lower",
            "median",
            "upper",
            "rejections",
        )
        writer = csv.DictWriter(output, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    draw(rows, args.figure)
