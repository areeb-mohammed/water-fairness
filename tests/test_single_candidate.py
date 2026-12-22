"""Check the single-program study, local replay, and model-call guard."""

import csv
from statistics import median

import pytest
from fastapi.testclient import TestClient

from wf.codex_call import call
from wf.frozen import nominal
from wf.networks import network_names
from wf.router import route
from wf.web.app import app
from wf.web.data import SUMMARY


def test_default_model_access_stops_before_launch(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("WF_ALLOW_MODEL_CALLS", raising=False)
    with pytest.raises(RuntimeError, match="disabled"):
        call(route("report"), "unused", tmp_path / "disabled.txt")


def test_fixed_program_results_cover_all_draws() -> None:
    with (SUMMARY / "single-draws.csv").open(encoding="utf-8") as source:
        draws = list(csv.DictReader(source))
    with (SUMMARY / "single-candidate.csv").open(encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    assert len(draws) == 1200
    assert [r["network"] for r in rows] == list(network_names())
    for row in rows:
        trials = [r for r in draws if r["network"] == row["network"]]
        assert [int(t["scenario"]) for t in trials] == list(range(1, 201))
        assert all(bool(t["equity"]) != bool(t["rejections"]) for t in trials)
        scores = [float(t["equity"]) for t in trials if t["equity"]]
        assert len(scores) == int(row["accepted"])
        if scores:
            assert median(scores) == pytest.approx(float(row["median"]))
        else:
            assert not any(row[field] for field in ("median", "lower", "upper"))


def test_fixed_candidate_replay_and_report_are_local(monkeypatch) -> None:
    monkeypatch.setenv("WF_ENABLE_REPORT_MODEL", "1")
    client = TestClient(app)
    home = client.get("/").text
    for name in network_names():
        assert f'href="/runs/{name.lower()}-codex-fixed/compare"' in home
    run = "/runs/net1-codex-fixed"
    assert all((a, b) == (0, 1140) for _, a, b in nominal("Net1").schedule)
    assert "Generated locally" in client.get(run + "/report").text
    for draw in (1, 200):
        page = client.get(run + f"/scenarios?draw={draw}")
        assert page.status_code == 200
        assert f"Scenario {draw}" in page.text
        assert "Save review" not in page.text
    for invalid in (0, 201):
        assert client.get(run + f"/scenarios?draw={invalid}").status_code == 404
    for url, path in [("fixed", "single-candidate"), ("draws", "single-draws")]:
        assert (
            client.get(f"/evidence/{url}.csv").content
            == (SUMMARY / f"{path}.csv").read_bytes()
        )


def test_rejected_fixed_cutoff_cannot_be_approved() -> None:
    client = TestClient(app)
    run = "/runs/ky8-codex-fixed"
    assert "Approval is disabled" in client.get(run + "/schedule").text
    assert client.post(run + "/schedule").status_code == 409
    assert "pressure below minimum" in client.get(run + "/report").text
