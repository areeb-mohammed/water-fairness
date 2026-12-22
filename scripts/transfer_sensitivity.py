"""Check one frozen Ky8 transfer under the project's 200 demand draws."""

import argparse
import csv
import tomllib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from wf.baselines import evaluate
from wf.candidate import parameters, run
from wf.candidate_input import network_info
from wf.limits import BUDGETS_PATH
from wf.networks import load_zones
from wf.scenarios import scenarios
from wf.types import DemandScenario, Schedule


def assess(schedule: Schedule, sample: DemandScenario | None) -> tuple[object, ...]:
    """Record minimum pressure and rejection causes even when equity is undefined."""
    result = evaluate("Ky8", schedule, sample)
    pressure, node = min(
        (
            (p, name)
            for name, p in result.result.minimum_pressure_m.items()
            if p is not None
        ),
        default=(None, ""),
    )
    return (
        pressure,
        node,
        result.score.equity if result.score else None,
        "; ".join(result.rejected),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    root = Path("runs/summary")
    path = root / "ltown-reference/candidates/candidate_001.py"
    defaults = {key: (lo + hi) / 2 for key, (lo, hi) in parameters(path).items()}
    schedule = run(path, network_info("Ky8"), defaults)
    spread = tomllib.loads(BUDGETS_PATH.read_text())["search"]["scenario_spread"]
    nodes = (node for zone in load_zones("Ky8") for node in zone.demand_nodes)
    samples = scenarios(nodes, 200, 1, spread)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(assess, [schedule] * len(samples), samples))
    with (root / "ky8-ltown-sensitivity.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.writer(f)
        writer.writerow(
            ("scenario", "minimum_pressure_m", "node", "equity", "rejections")
        )
        writer.writerow(("nominal", *assess(schedule, None)))
        writer.writerows((i, *row) for i, row in enumerate(rows, 1))
