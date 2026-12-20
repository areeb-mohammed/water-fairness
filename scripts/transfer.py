"""Score fixed training programs on Ky8 without tuning them there."""

import argparse
import csv
import json
from pathlib import Path

from wf.baselines import evaluate
from wf.candidate import parameters, run
from wf.candidate_input import network_info

TRAINING_NETWORKS = {"L-Town", "Ky1", "Ky6"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="+", type=Path)
    args = parser.parse_args()
    seen = set()
    trials = []
    for directory in args.archive:
        archive = json.loads((directory / "archive.json").read_text(encoding="utf-8"))
        network = archive["network"]
        if network not in TRAINING_NETWORKS or not archive["best"]:
            parser.error(
                f"{directory} is not an accepted training run from L-Town, Ky1 or Ky6"
            )
        seed = int(archive["seed"])
        if (network, seed) in seen:
            parser.error(f"Duplicate training network and seed: {network}, {seed}")
        seen.add((network, seed))
        trials.append(
            (network, seed, directory / "candidates" / archive["best"]["path"])
        )
    if seen != {(network, seed) for network in TRAINING_NETWORKS for seed in (1, 2, 3)}:
        parser.error(
            "Supply all nine accepted training archives for the transfer experiment"
        )
    for location in Path("runs").glob("**/archive.json"):
        if json.loads(location.read_text(encoding="utf-8"))["network"] == "Ky8":
            parser.error(f"Discovery used Ky8 in {location}")
    net = network_info("Ky8")
    with Path("runs/summary/transfer.csv").open(
        "w", newline="", encoding="utf-8"
    ) as output:
        writer = csv.writer(output)
        writer.writerow(
            (
                "training_network",
                "seed",
                "candidate",
                "equity",
                "worst_decile",
                "rejected",
            )
        )
        for network, seed, path in trials:
            defaults = {
                name: (low + high) / 2 for name, (low, high) in parameters(path).items()
            }
            result = evaluate("Ky8", run(path, net, defaults))
            writer.writerow(
                (
                    network,
                    seed,
                    path.name,
                    result.score.equity if result.score else "",
                    result.score.worst_decile if result.score else "",
                    "; ".join(result.rejected),
                )
            )
