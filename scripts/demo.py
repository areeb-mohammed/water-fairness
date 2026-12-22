"""Verify the bundled evidence and start the local Water Fairness app."""

import argparse
import os

import uvicorn

from wf.baselines import all_open, evaluate, rotation
from wf.frozen import nominal
from wf.networks import network_names, network_path


def main() -> int:
    """Run the offline replay and start the interface."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for network in network_names():
        print(f"Checking {network} input...", flush=True)
        network_path(network)
    for baseline in (all_open, rotation):
        evaluation = evaluate("L-Town", baseline("L-Town"))
        if evaluation.score is None:
            raise ValueError(f"L-Town {baseline.__name__} baseline was rejected")
        print(
            f"L-Town {baseline.__name__} equity {evaluation.score.equity:.1%}",
            flush=True,
        )
    result = nominal("L-Town")
    if not result.score or result.score.equity != 1.0:
        raise ValueError("L-Town fixed replay changed")
    print(f"Fixed L-Town replay {result.score}", flush=True)
    if not args.check:
        port = int(os.environ.get("PORT", "8000"))
        host = os.environ.get("WF_HOST", "127.0.0.1")
        print(f"Water Fairness at http://{host}:{port}", flush=True)
        uvicorn.run("wf.web.app:app", host=host, port=port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
