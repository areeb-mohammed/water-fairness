"""Score fixed training programs on Ky8 without tuning them there."""

import argparse
import csv
import json
from pathlib import Path

from wf.baselines import evaluate
from wf.candidate import parameters, run
from wf.candidate_input import network_info

TRAINING_NETWORKS = ("L-Town", "Ky1", "Ky6")
EXPECTED = {(network, seed) for network in TRAINING_NETWORKS for seed in (1, 2, 3)}


def training_trials(directories: list[Path]) -> dict[tuple[str, int], Path | None]:
    """Reject contaminated or duplicate inputs and retain failed training attempts."""
    for location in Path("runs").glob("**/archive.json"):
        if json.loads(location.read_text(encoding="utf-8"))["network"] == "Ky8":
            raise ValueError(f"Discovery used Ky8 in {location}")
    trials: dict[tuple[str, int], Path | None] = {}
    for directory in directories:
        archive = json.loads((directory / "archive.json").read_text(encoding="utf-8"))
        key = archive["network"], int(archive["seed"])
        if key not in EXPECTED or key in trials or archive.get("historical"):
            raise ValueError(f"Invalid or repeated training run {key}")
        best = archive["best"]
        trials[key] = directory / "candidates" / best["path"] if best else None
    return trials


def transfer(directories: list[Path], partial: bool = False) -> Path:
    """Evaluate one fixed default per available program and identify missing seeds."""
    trials = training_trials(directories)
    if not partial and trials.keys() != EXPECTED:
        raise ValueError("Supply all nine training archives for the full experiment")
    net = network_info("Ky8")
    output = Path("runs/summary") / (
        "transfer-partial.csv" if partial else "transfer.csv"
    )
    rows = []
    for network in TRAINING_NETWORKS:
        for seed in (1, 2, 3):
            key = network, seed
            path = trials.get(key)
            if path is None:
                status = "no accepted parent" if key in trials else "pending"
                rows.append((network, seed, status, "", "", "", "", ""))
                continue
            defaults = {
                name: (low + high) / 2 for name, (low, high) in parameters(path).items()
            }
            result = evaluate("Ky8", run(path, net, defaults))
            rows.append(
                (
                    network,
                    seed,
                    "accepted" if result.score else "rejected",
                    path.name,
                    json.dumps(defaults, sort_keys=True),
                    result.score.equity if result.score else "",
                    result.score.worst_decile if result.score else "",
                    "; ".join(result.rejected),
                )
            )
    with output.open("w", newline="", encoding="utf-8") as target:
        writer = csv.writer(target)
        writer.writerow(
            (
                "training_network",
                "seed",
                "status",
                "candidate",
                "defaults",
                "equity",
                "worst_decile",
                "rejected",
            )
        )
        writer.writerows(rows)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="+", type=Path)
    parser.add_argument("--partial", action="store_true")
    args = parser.parse_args()
    print(transfer(args.archive, args.partial))
