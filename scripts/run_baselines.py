"""Run the two fixed baselines and write one CSV row per network and method."""

import argparse
import csv
import json
from pathlib import Path

from wf.baselines import Evaluation, all_open, evaluate, rotation
from wf.networks import network_names

SUMMARY = Path("runs/summary")
FIELDS = (
    "network",
    "method",
    "equity",
    "worst_decile",
    "gini",
    "volume_used",
    "valve_ops",
    "runtime_s",
)


def result_row(network: str, method: str, evaluation: Evaluation) -> dict[str, object]:
    """Build a CSV row and leave rejected scores blank."""
    return {
        "network": network,
        "method": method,
        "equity": evaluation.score.equity if evaluation.score else "",
        "worst_decile": evaluation.score.worst_decile if evaluation.score else "",
        "gini": evaluation.score.gini if evaluation.score else "",
        "volume_used": evaluation.result.total_supplied_m3,
        "valve_ops": evaluation.result.valve_operations,
        "runtime_s": evaluation.runtime_s,
    }


def run(names: list[str], output: Path = SUMMARY) -> int:
    """Write baseline evidence and return the number of rejected schedules."""
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    rejected = {}
    for network in names:
        for method in (all_open, rotation):
            outcome = evaluate(network, method(network))
            rows.append(result_row(network, method.__name__, outcome))
            if outcome.rejected:
                rejected[f"{network}/{method.__name__}"] = outcome.rejected
    with (output / "baselines.csv").open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    (output / "baselines-rejected.json").write_text(
        json.dumps(rejected, indent=2) + "\n", encoding="utf-8"
    )
    for label, reasons in rejected.items():
        print(f"{label}: {', '.join(reasons)}")
    return len(rejected)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("network", nargs="*", metavar="NETWORK")
    args = parser.parse_args()
    if unknown := set(args.network) - set(network_names()):
        parser.error(f"Unknown networks: {', '.join(sorted(unknown))}")
    raise SystemExit(bool(run(args.network or list(network_names()))))
