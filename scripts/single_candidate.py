"""Run the frozen L-Town program on all benchmarks and 200 seeded draws each."""

import argparse
import csv
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np

from wf.baselines import evaluate
from wf.frozen import demand_samples, nominal
from wf.networks import network_names
from wf.sim import HydraulicError
from wf.types import DemandScenario, Schedule

ROOT = Path("runs/summary")


def assess(
    network: str, schedule: Schedule, sample: DemandScenario
) -> tuple[float | None, str]:
    """Keep every rejected scenario in the denominator."""
    try:
        trial = evaluate(network, schedule, sample)
    except HydraulicError as error:
        return None, str(error)
    return trial.score.equity if trial.score else None, "; ".join(trial.rejected)


def study(workers: int) -> None:
    """Save nominal outcomes and the conditional equity distribution."""
    rows = []
    draws = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for name in network_names():
            result = nominal(name)
            pressure, node = min(
                (p, n)
                for n, p in result.result.minimum_pressure_m.items()
                if p is not None
            )
            print(name, result.score, result.rejected, flush=True)
            samples = demand_samples(name, 200)
            trials = list(pool.map(partial(assess, name, result.schedule), samples))
            values = [value for value, _ in trials if value is not None]
            interval = (
                np.percentile(values, [2.5, 50, 97.5]) if values else ("", "", "")
            )
            reasons = Counter(reason for _, reason in trials if reason)
            print(name, len(values), interval, reasons, flush=True)
            draws.extend((name, i, *trial) for i, trial in enumerate(trials, 1))
            rows.append(
                {
                    "network": name,
                    "equity": result.score.equity if result.score else "",
                    "worst_decile": result.score.worst_decile if result.score else "",
                    "gini": result.score.gini if result.score else "",
                    "volume_used": result.result.total_supplied_m3,
                    "minimum_pressure_m": pressure,
                    "node": node,
                    "operations": result.result.valve_operations,
                    "rejections": "; ".join(result.rejected),
                    "accepted": len(values),
                    "scenarios": len(samples),
                    "lower": interval[0],
                    "median": interval[1],
                    "upper": interval[2],
                }
            )
    with (ROOT / "single-candidate.csv").open(
        "w", encoding="utf-8", newline=""
    ) as target:
        writer = csv.DictWriter(target, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with (ROOT / "single-draws.csv").open("w", encoding="utf-8", newline="") as target:
        out = csv.writer(target)
        out.writerow(("network", "scenario", "equity", "rejections"))
        out.writerows(draws)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4)
    study(parser.parse_args().workers)
