import csv
from pathlib import Path

import pytest

from scripts.experiments import matrix, recorded_baselines
from scripts.transfer import training_trials, transfer

SUMMARY = Path("runs/summary")


def test_recorded_fit_matches_all_six_seeded_traces() -> None:
    recorded = recorded_baselines(50)
    expected = {
        (n, seed) for n, method, seed, _ in matrix("fit") if method == "bayes_opt"
    }
    assert expected <= recorded.keys()
    assert len(expected) == 6
    for key in expected:
        assert recorded[key]["runtime_s"] > 0
        assert recorded[key]["acceptance"] == 1


def test_partial_and_duplicate_inputs_cannot_become_full_transfer() -> None:
    directory = SUMMARY / "ltown-reference"
    with pytest.raises(ValueError, match="nine"):
        transfer([directory])
    with pytest.raises(ValueError, match="repeated"):
        training_trials([directory, directory])


def test_rejected_ky8_scenarios_keep_empty_equity() -> None:
    with (SUMMARY / "ky8-ltown-sensitivity.csv").open(encoding="utf-8") as source:
        nominal, *cases = csv.DictReader(source)
    assert nominal["node"] == "J-242"
    assert len(cases) == 200
    assert sum("solver" in row["rejections"] for row in cases) == 78
    assert all(
        row["equity"] == "" and float(row["minimum_pressure_m"]) < 5 for row in cases
    )
