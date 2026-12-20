"""Run the Bayesian timing baseline on each requested benchmark and seed."""

import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from time import perf_counter

import optuna

from scripts.run_baselines import FIELDS, SUMMARY, result_row
from wf.networks import network_names
from wf.optimise import default_budget, optimise_evaluation


def run_trial(job: tuple[str, int, int]) -> tuple[dict[str, object], dict[str, object]]:
    """Evaluate one network and seed independently."""
    network, seed, budget = job
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    start = perf_counter()
    best, trace = optimise_evaluation(network, budget, seed)
    row = (
        result_row(network, "bayes_opt", best)
        if best
        else {"network": network, "method": "bayes_opt"}
    )
    row["runtime_s"] = perf_counter() - start
    return row, {
        "network": network,
        "seed": seed,
        "evaluations": len(trace),
        "best": asdict(best) if best else None,
        "trace": [asdict(item) for item in trace],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("network", nargs="*", metavar="NETWORK")
    parser.add_argument("--budget-evals", type=int, default=default_budget())
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    names = args.network or list(network_names())
    if unknown := set(names) - set(network_names()):
        parser.error(f"Unknown networks: {', '.join(sorted(unknown))}")
    path = SUMMARY / "baselines.csv"
    with path.open(newline="", encoding="utf-8") as source:
        rows = [row for row in csv.DictReader(source) if row["method"] != "bayes_opt"]
    jobs = [
        (network, seed, args.budget_evals) for network in names for seed in (1, 2, 3)
    ]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(run_trial, jobs))
    with path.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows([*rows, *(row for row, _ in results)])
    (SUMMARY / "optimiser.json").write_text(
        json.dumps([evidence for _, evidence in results], indent=2) + "\n",
        encoding="utf-8",
    )
