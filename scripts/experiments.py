"""Run the fit or model-effort study on authorised Codex benchmarks."""

import argparse
import csv
import json
from itertools import product
from pathlib import Path
from statistics import median
from time import perf_counter

import matplotlib

from wf.discover import discover
from wf.optimise import default_budget, optimise_evaluation
from wf.router import Usage, route, within_budget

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


def recorded_baselines(budget: int) -> dict[tuple[str, int], dict]:
    """Pair each optimiser trace with the runtime saved in the same output order."""
    root = Path("runs/summary")
    traces = json.loads((root / "optimiser.json").read_text(encoding="utf-8"))
    with (root / "baselines.csv").open(encoding="utf-8") as source:
        results = [
            row for row in csv.DictReader(source) if row["method"] == "bayes_opt"
        ]
    records = {}
    for trace, row in zip(traces, results, strict=True):
        if trace["network"] != row["network"]:
            raise ValueError("Baseline and trace networks differ")
        if trace["evaluations"] != budget or not trace["best"]:
            continue
        key = trace["network"], trace["seed"]
        scores = trace["best"]["score"]
        if any(float(row[k]) != scores[k] for k in ("equity", "worst_decile")):
            raise ValueError(f"Baseline and trace scores differ for {key}")
        records[key] = {
            **scores,
            "runtime_s": float(row["runtime_s"]),
            "acceptance": sum(t["score"] is not None for t in trace["trace"]) / budget,
        }
    return records


def run_study(
    study: str, root: Path, budget: int, cost_cap: float, *, offline: bool = False
) -> float:
    """Write observed scores, measured time and model usage for an experiment."""
    saved = recorded_baselines(budget) if study == "fit" else {}
    rows = []
    spent = 0.0
    for network, method, seed, effort in matrix(study):
        start = perf_counter()
        runtime = None
        status = "observed"
        if method == "bayes_opt" and (network, seed) in saved:
            measurements = saved[network, seed]
            acceptance = measurements["acceptance"]
            runtime = measurements["runtime_s"]
            evaluations = budget
            usage = {"input_tokens": 0, "output_tokens": 0, "cost_usd": 0}
        elif method == "bayes_opt":
            if offline:
                continue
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
            if (
                study == "fit"
                and network == "L-Town"
                and seed == 1
                and method == "codex_loop"
                and budget == 50
            ):
                archive = Path("runs/summary/ltown-reference/archive.json")
                status = "historical token overrun"
            if not archive.exists():
                if offline or not within_budget(
                    route("new_family").model, Usage(), cost_cap - spent
                ):
                    continue
                archive = discover(
                    network,
                    budget,
                    seed,
                    directory,
                    method=method,
                    effort=effort,
                    cost_cap=max(0.0, cost_cap - spent),
                )
                (directory / "runtime.txt").write_text(str(perf_counter() - start))
            runtime_file = archive.with_name("runtime.txt")
            if runtime_file.exists():
                runtime = float(runtime_file.read_text())
            record = json.loads(archive.read_text(encoding="utf-8"))
            measurements = (
                record["best"]["evaluation"]["score"] if record["best"] else {}
            )
            usage, evaluations = record["usage"], record["evaluations"]
            if (record["network"], record["seed"], record["budget"]) != (
                network,
                seed,
                budget,
            ):
                raise ValueError(f"Inconsistent archived run {archive}")
            if status == "observed":
                spent += float(usage["cost_usd"])
            if not usage["input_tokens"]:
                raise ValueError(
                    f"No measured model usage for {archive}. Check the run log."
                )
            checks = record.get("initial_acceptance", [])
            acceptance = sum(checks) / len(checks) if checks else None
        rows.append(
            {
                "network": network,
                "method": method,
                "seed": seed,
                "effort": effort or ("routed" if method != "bayes_opt" else ""),
                "status": status,
                "equity": measurements.get("equity"),
                "worst_decile": measurements.get("worst_decile"),
                "evaluations": evaluations,
                "input_tokens": usage["input_tokens"],
                "output_tokens": usage["output_tokens"],
                "estimated_cost_usd": usage["cost_usd"],
                "first_pass_share": acceptance,
                "runtime_s": runtime
                if method != "bayes_opt" or runtime is not None
                else perf_counter() - start,
            }
        )
    if not rows:
        return spent
    complete = len(rows) == len(matrix(study))
    output = Path("runs/summary") / (
        f"{study}.csv" if complete else f"{study}-partial.csv"
    )
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=tuple(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    if study == "effort" and complete:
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
            if accepted:
                axis.scatter(
                    median(r["estimated_cost_usd"] for r in accepted),
                    100 * median(r["equity"] for r in accepted),
                    marker="D",
                    edgecolors="black",
                    facecolors="none",
                    s=100,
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
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--run", action="store_true")
    mode.add_argument("--offline", action="store_true")
    parser.add_argument("--budget-evals", type=int, default=default_budget())
    parser.add_argument("--cost-cap", type=float)
    args = parser.parse_args()
    if args.offline:
        for study in ("fit", "effort") if args.study == "both" else (args.study,):
            run_study(study, Path("runs") / study, args.budget_evals, 0, offline=True)
    elif args.run:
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
