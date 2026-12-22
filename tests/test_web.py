import importlib
import json

from fastapi.testclient import TestClient

from wf.web import data
from wf.web.report import unsupported_numbers

web = importlib.import_module("wf.web.app")
RUN = "/runs/net1-bayes-opt-1"


def test_bundled_comparison_and_scenario_export(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(data, "RUNS", tmp_path)
    client = TestClient(web.app)
    home = client.get("/")
    assert "4,336.6 m³" in home.text
    assert "6,695.6 m³" in home.text
    assert "65.6%" in home.text
    assert "200/200" in home.text
    download = client.get("/evidence/scenarios.csv")
    assert download.content == (data.SUMMARY / "robustness.csv").read_bytes()


def test_pages_render_benchmark_evidence() -> None:
    client = TestClient(web.app)
    for route, expected in [
        ("/", "Est. cost (USD)"),
        (RUN, "Methods on Net1"),
        (RUN + "/compare", "Today (rotation)"),
        (RUN + "/schedule", "Duration (min)"),
        (RUN + "/report", "Gini"),
    ]:
        page = client.get(route)
        assert page.status_code == 200
        assert expected in page.text
    assert "Not approved, simulation only" in client.get(RUN + "/schedule").text


def test_stylesheet_uses_browser_origin_and_keeps_mount_prefix() -> None:
    client = TestClient(web.app, base_url="http://backend", root_path="/water-fairness")
    page = client.get("/water-fairness/")
    assert 'href="/water-fairness/static/site.css"' in page.text
    stylesheet = client.get("/water-fairness/static/site.css")
    assert stylesheet.headers["content-type"].startswith("text/css")
    assert (
        client.get("/water-fairness/static/fonts/plex-sans.woff2").content[:4]
        == b"wOF2"
    )


def test_run_filters_preserve_rejected_outcome() -> None:
    client = TestClient(web.app)
    page = client.get(
        "/", params={"network": "Ky1", "method": "all_open", "status": "rejected"}
    )
    assert page.status_code == 200
    assert "1 of " in page.text
    assert 'href="/runs/ky1-all-open"' in page.text
    assert 'href="/runs/net1-all-open"' not in page.text
    no_matches = client.get("/", params={"network": "Ky1", "status": "accepted"})
    assert "No runs match these filters." in no_matches.text


def test_review_navigation_marks_current_page_and_exposes_node_data() -> None:
    client = TestClient(web.app)
    overview = client.get(RUN)
    assert 'aria-current="page">Overview' in overview.text
    assert "Inspect demand nodes" in overview.text
    assert "Scoring and limits" in overview.text
    compare = client.get(RUN + "/compare")
    assert 'aria-current="page">Compare' in compare.text
    assert "Equity change" in compare.text
    assert compare.text.count("data-node-picker") == 2
    rejected = client.get("/runs/ky1-all-open")
    assert "Rejection reasons" in rejected.text
    assert "Served-node pressure below minimum or unavailable" in rejected.text


def test_read_only_schedule_explains_unavailable_review(monkeypatch) -> None:
    monkeypatch.setenv("WF_READ_ONLY", "1")
    client = TestClient(web.app)
    page = client.get(RUN + "/schedule")
    assert "Schedule review is disabled on this server." in page.text
    assert "Save review" not in page.text


def test_schedule_approval_records_human_form(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(data, "RUNS", tmp_path)
    client = TestClient(web.app)
    response = client.post(
        RUN + "/schedule",
        data={
            "name": "Test Reviewer",
            "decision": "approved",
            "reason": "Reviewed the simulation.",
        },
    )
    assert response.status_code == 200
    approval = json.loads((tmp_path / "net1-bayes-opt-1/approval.json").read_text())
    assert approval["name"] == "Test Reviewer"
    assert approval["decision"] == "approved"
    assert "Simulation reviewed by Test Reviewer" in response.text


def test_made_up_report_value_is_rejected() -> None:
    assert (
        unsupported_numbers("Equity is 87.5%. Supply is 6,845 m³.", (0.875, 6844.6))
        == []
    )
    assert unsupported_numbers(
        "Equity is 87.5%. Supply is 9,999 m³.", (0.875, 6844.6)
    ) == ["9,999"]
