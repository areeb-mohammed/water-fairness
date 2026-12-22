"""Calculate the six-town slider results locally without tuning or ranking."""

import csv
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

from wf.networks import network_names
from wf.preview import CLOSINGS, preview


def measure(job: tuple[str, int]) -> dict[str, object]:
    """Keep rejected outcomes visible without assigning equity."""
    network, closing = job
    trial = preview(network, closing)
    result = trial.result
    return {
        "network": network,
        "closing": closing,
        "equity": trial.score.equity if trial.score else None,
        "worst_decile": trial.score.worst_decile if trial.score else None,
        "volume": result.total_supplied_m3,
        "pressure": min(p for p in result.minimum_pressure_m.values() if p is not None),
        "rejected": "; ".join(trial.rejected),
    }


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(measure, product(network_names(), CLOSINGS), chunksize=8))
    with Path("runs/summary/schedule-preview.csv").open(
        "w", newline="", encoding="utf-8"
    ) as target:
        writer = csv.DictWriter(target, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Recorded {len(rows)} hydraulic previews")
