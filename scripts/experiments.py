"""Run the fit or model-effort study on authorised Codex benchmarks."""

import argparse
import csv
import json
from itertools import product
from pathlib import Path
from time import perf_counter

import matplotlib

from wf.discover import discover
from wf.optimise import default_budget, optimise_evaluation

matplotlib.use("Agg")
from matplotlib import pyplot as plt


def matrix(study: str) -> list[tuple[str, str, int, str | None]]:
    """Return comparable networks, methods, seeds and role overrides."""
    if study == "fit":
        return [
            (network, method, seed, None)
            for network, method, seed in product(
                ("L-Town", "Ky6"), ("bayes_opt", "single_call", "codex_loop"), (1, 2, 3)
            )
        ]
    if study == "effort":
        return [
            ("L-Town", "codex_loop", seed, effort)
            for effort, seed in product(("low", "medium", "high", "max"), (1, 2, 3))
        ]
    raise ValueError("Unknown experiment")


def run_study(study: str, root: Path, budget: int, cost_cap: float) -> float:
    """Write observed scores, measured time and model usage for an experiment."""
    rows = []
    spent = 0.0
    for network, method, seed, effort in matrix(study):
        start = perf_counter()
        if method == "bayes_opt":
            best, trace = optimise_evaluation(network, budget, seed)
            evidence = best.score if best else None
            measurements = (
                {"equity": evidence.equity, "worst_decile": evidence.worst_decile}
                if evidence
                else {}
            )
            usage = {"input_tokens": 0, "output_tokens": 0, "cost_usd": 0}
            evaluations = len(trace)
            acceptance = sum(item.score is not None for item in trace) / len(trace)
        else:
            directory = root / f"{network}-{method}-{effort or 'routed'}-{seed}"
            archive = directory / "archive.json"
            if not archive.exists():
                archive = discover(
                    network,
                    budget,
                    seed,
                    directory,
                    method=method,
                    effort=effort,
                    cost_cap=max(0.0, cost_cap - spent),
                )
            record = json.loads(archive.read_text(encoding="utf-8"))
            measurements = (
                record["best"]["evaluation"]["score"] if record["best"] else {}
            )
            usage, evaluations = record["usage"], record["evaluations"]
            spent += float(usage["cost_usd"])
            checks = record.get("initial_acceptance", [])
            acceptance = sum(checks) / len(checks) if checks else None
        rows.append(
            {
                "network": network,
                "method": method,
                "seed": seed,
                "effort": effort or "routed",
                "equity": measurements.get("equity"),
                "worst_decile": measurements.get("worst_decile"),
                "evaluations": evaluations,
                "input_tokens": usage["input_tokens"],
                "output_tokens": usage["output_tokens"],
                "estimated_cost_usd": usage["cost_usd"],
                "first_pass_share": acceptance,
                "runtime_s": perf_counter() - start,
            }
        )
    output = Path("runs/summary") / f"{study}.csv"
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=tuple(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    if study == "effort":
        fig, axis = plt.subplots(figsize=(6.4, 4.4))
        for effort in ("low", "medium", "high", "max"):
            accepted = [
                row
                for row in rows
                if row["effort"] == effort and row["equity"] is not None
            ]
            axis.scatter(
                [row["estimated_cost_usd"] for row in accepted],
                [row["equity"] * 100 for row in accepted],
                label=effort,
            )
        axis.set_xlabel("Estimated model cost (USD)")
        axis.set_ylabel("Equity (% of demand at worst-served node)")
        axis.grid(color="#d9d6cf", linewidth=0.5)
        axis.legend()
        fig.tight_layout()
        Path("figures").mkdir(exist_ok=True)
        fig.savefig("figures/effort.png", dpi=160)
        plt.close(fig)
    return spent


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", choices=("fit", "effort", "both"))
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--budget-evals", type=int, default=default_budget())
    parser.add_argument("--cost-cap", type=float)
    args = parser.parse_args()
    if args.run:
        if args.cost_cap is None or args.cost_cap <= 0:
            parser.error("Provide the authorised aggregate estimated cost cap")
        cap = args.cost_cap
        for study in ("fit", "effort") if args.study == "both" else (args.study,):
            cap -= run_study(
                study, Path("runs") / study, args.budget_evals, max(cap, 0.0)
            )
    else:
        plan = (
            {study: matrix(study) for study in ("fit", "effort")}
            if args.study == "both"
            else matrix(args.study)
        )
        print(json.dumps(plan, indent=2))
