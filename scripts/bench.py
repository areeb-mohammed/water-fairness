"""Run all three baseline methods on Net1."""

import optuna

from wf.baselines import all_open, evaluate, rotation
from wf.optimise import optimise_evaluation


def main() -> int:
    """Print the Net1 comparison and fail if the optimiser loses to rotation."""
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    network = "Net1"
    fixed = {fn.__name__: evaluate(network, fn(network)) for fn in (all_open, rotation)}
    candidate, trace = optimise_evaluation(network, 50, 1)
    print(
        f"{'Method':<12} {'Equity':>8} {'Worst 10%':>10} {'Supply (m³)':>12} {'Evaluations':>12}"
    )
    for name, result in [*fixed.items(), ("bayes_opt", candidate)]:
        if result is None or result.score is None:
            print(f"{name:<12} Rejected")
            return 1
        count = len(trace) if name == "bayes_opt" else 1
        print(
            f"{name:<12} {result.score.equity:>8.3f} {result.score.worst_decile:>10.3f}"
            f" {result.result.total_supplied_m3:>12.1f} {count:>12}"
        )
    reference = fixed["rotation"].score
    return int(
        candidate is None
        or candidate.score is None
        or reference is None
        or candidate.score.equity <= reference.equity
    )


if __name__ == "__main__":
    raise SystemExit(main())
