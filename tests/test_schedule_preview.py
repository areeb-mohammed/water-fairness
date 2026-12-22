import csv

import pytest
from fastapi.testclient import TestClient

from wf.preview import CLOSINGS
from wf.web.app import app
from wf.web.data import SUMMARY, preview_rows


def test_all_closings_preserve_the_recorded_1900_results() -> None:
    rows = preview_rows()
    with (SUMMARY / "single-candidate.csv").open(encoding="utf-8") as file:
        reference = list(csv.DictReader(file))
    assert len(rows) == len(reference) == 6
    for town in reference:
        times = rows[town["network"]]
        assert set(map(int, times)) == set(CLOSINGS)
        assert times["1140"]["equity"] == town["equity"]
        assert float(times["1140"]["volume"]) == pytest.approx(
            float(town["volume_used"])
        )
        assert times["1140"]["rejected"] == town["rejections"]
        for row in times.values():
            assert bool(row["rejected"]) != bool(row["equity"])


def test_schedule_preview_map_is_read_only_and_validates_time() -> None:
    client = TestClient(app)
    assert 'id="cutoff"' in client.get("/").text
    noon = client.get("/preview/Net1/720")
    assert noon.status_code == 200
    assert "Net1 · 00:00–12:00" in noon.text
    assert "90.0%" in noon.text
    assert "Save review" not in noon.text
    for invalid in ("Net1/0", "Net1/17", "Net1/1470", "Unknown/720"):
        assert client.get("/preview/" + invalid).status_code == 404
    assert client.post("/preview/Net1/720").status_code == 405
