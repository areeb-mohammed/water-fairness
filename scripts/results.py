"""Rebuild public result tables from the committed evidence."""

import csv
import json
from pathlib import Path

from scripts.robustness import draw
from wf.discover import replay

SUMMARY = Path("runs/summary")
REFERENCE = SUMMARY / "reference"
README = Path("README.md")
START = "<!-- results:start -->"
END = "<!-- results:end -->"


def headline() -> str:
    """Render the headline from the replay and baseline records."""
    reference = json.loads((REFERENCE / "archive.json").read_text(encoding="utf-8"))
    with (SUMMARY / "baselines.csv").open(newline="", encoding="utf-8") as source:
        baselines = [
            row
            for row in csv.DictReader(source)
            if row["network"] == reference["network"]
        ]
    best = reference["best"]["evaluation"]["score"]["equity"]
    discovery_volume = reference["best"]["evaluation"]["result"]["total_supplied_m3"]
    fixed = {
        method: float(
            next(row["equity"] for row in baselines if row["method"] == method)
        )
        for method in ("rotation", "all_open")
    }
    bayes = max(
        float(row["equity"])
        for row in baselines
        if row["method"] == "bayes_opt" and row["equity"]
    )
    all_open_volume = float(next(row["volume_used"] for row in baselines if row["method"] == "all_open"))
    return (
        f"On {reference['network']}, discovery reached {best:.1%} equity in "
        f"{reference['evaluations']} hydraulic evaluations. Rotation reached {fixed['rotation']:.1%}, "
        f"the best Bayesian run reached {bayes:.1%}, and all-open reached {fixed['all_open']:.1%}. "
        f"Household withdrawals were {discovery_volume:,.1f} m³ for discovery and "
        f"{all_open_volume:,.1f} m³ for all-open."
    )


def headline_matches() -> bool:
    """Check the generated block in the README against its source rows."""
    text = README.read_text(encoding="utf-8")
    _, marker, remainder = text.partition(START)
    current, closing, _ = remainder.partition(END)
    return bool(marker and closing and current.strip() == headline())


def regenerate() -> None:
    """Replay the reference, write its summary, and redraw stored intervals."""
    evidence = replay(REFERENCE)
    (SUMMARY / "reference.json").write_text(
        json.dumps(evidence, indent=2) + "\n", encoding="utf-8"
    )
    previous, _, remainder = README.read_text(encoding="utf-8").partition(START)
    _, _, after = remainder.partition(END)
    README.write_text(
        f"{previous}{START}\n{headline()}\n{END}{after}", encoding="utf-8"
    )
    preprint = Path("docs/preprint/headline.tex")
    if preprint.parent.exists():
        tex = headline().replace("%", r"\%").replace("m³", r"m\textsuperscript{3}")
        preprint.write_text(
            "% Sources: runs/summary/reference/archive.json and runs/summary/baselines.csv\n"
            + tex + "\n", encoding="utf-8"
        )
    path = SUMMARY / "robustness.csv"
    if path.exists():
        with path.open(newline="", encoding="utf-8") as source:
            rows = [
                {**row, "median": float(row["median"]) if row["median"] else ""}
                for row in csv.DictReader(source)
            ]
        draw(rows, Path("figures/robustness.png"))


if __name__ == "__main__":
    regenerate()
