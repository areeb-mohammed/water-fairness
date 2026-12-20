"""Run a candidate against the benchmark hydraulics and limits."""

# ruff: noqa: N999

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from wf.baselines import evaluate
from wf.candidate import parameters, run
from wf.candidate_input import network_info, worst_zones
from wf.evaluation_budget import BudgetExhausted, record_candidate_check
from wf.networks import network_names
from wf.sim import HydraulicError


def main() -> int:
    """Validate, simulate, and print the accepted score and worst zones."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--network", default="Net1", choices=network_names())
    parser.add_argument("--params")
    args = parser.parse_args()
    try:
        bounds = parameters(args.candidate)
        params = (
            json.loads(args.params)
            if args.params
            else {name: (low + high) / 2 for name, (low, high) in bounds.items()}
        )
        if not isinstance(params, dict):
            raise TypeError("Parameters must be a JSON object")
        net = network_info(args.network)
        candidate = run(args.candidate, net, params)
        evaluation = evaluate(args.network, candidate)
    except (BudgetExhausted, HydraulicError, OSError, TypeError, ValueError) as error:
        record_candidate_check(args.candidate, False)
        print(str(error))
        return 2
    record_candidate_check(args.candidate, not evaluation.rejected)
    print(
        json.dumps(
            {
                "network": args.network,
                "schedule": candidate,
                "score": asdict(evaluation.score) if evaluation.score else None,
                "rejected": evaluation.rejected,
                "worst_zones": worst_zones(args.network, evaluation.result),
            },
            indent=2,
        )
    )
    return int(bool(evaluation.rejected))


if __name__ == "__main__":
    raise SystemExit(main())
