"""Verify the README result and reference summary against recorded data."""

import csv
import json

from scripts.results import REFERENCE, SUMMARY, headline_matches


def check_ltown() -> bool:
    """Check the L-Town comparison if the live evidence is present."""
    path = SUMMARY / "ltown-reference/archive.json"
    if not path.exists():
        return True
    archive = json.loads(path.read_text(encoding="utf-8"))
    data = archive["best"]["evaluation"]
    with (SUMMARY / "baselines.csv").open(newline="", encoding="utf-8") as source:
        rows = [row for row in csv.DictReader(source) if row["network"] == "L-Town"]
    table = (SUMMARY / "d3-05.md").read_text(encoding="utf-8")
    bayesian = max(
        (row for row in rows if row["method"] == "bayes_opt" and row["equity"]),
        key=lambda row: (float(row["equity"]), float(row["worst_decile"])),
    )
    labels = {"all_open": "All open", "rotation": "Rotation"}
    expected = [
        (
            labels[row["method"]],
            float(row["equity"]),
            float(row["worst_decile"]),
            float(row["volume_used"]),
        )
        for row in rows
        if row["method"] in labels
    ]
    expected.extend(
        [
            (
                "Bayesian timing, best seed",
                float(bayesian["equity"]),
                float(bayesian["worst_decile"]),
                float(bayesian["volume_used"]),
            ),
            (
                "Codex discovery",
                data["score"]["equity"],
                data["score"]["worst_decile"],
                data["result"]["total_supplied_m3"],
            ),
        ]
    )
    usage = archive["usage"]
    return all(
        f"| {label} | {100 * equity:.1f} | {100 * worst:.1f} | {volume:,.1f} |" in table
        for label, equity, worst, volume in expected
    ) and all(
        item in table
        for item in (
            f"{archive['evaluations']} of its allowed {archive['budget']}",
            f"{usage['input_tokens']:,} input tokens",
            f"{usage['cached_tokens']:,} cached input tokens",
            f"{usage['output_tokens']:,} output tokens",
            f"${usage['cost_usd']:.3f}",
        )
    )


if __name__ == "__main__":
    recorded = json.loads((REFERENCE / "archive.json").read_text(encoding="utf-8"))
    reported = json.loads((SUMMARY / "reference.json").read_text(encoding="utf-8"))
    correct = (
        headline_matches()
        and reported["score"] == recorded["best"]["evaluation"]["score"]
        and reported["evaluations"] == recorded["evaluations"]
        and reported["usage"] == recorded["usage"]
        and check_ltown()
    )
    print(
        "Recorded result figures match."
        if correct
        else "Published figures differ from the recorded result."
    )
    raise SystemExit(not correct)
