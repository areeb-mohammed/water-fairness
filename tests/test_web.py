import importlib
import json

from fastapi.testclient import TestClient

from wf.web import data
from wf.web.report import unsupported_numbers

web = importlib.import_module("wf.web.app")
RUN = "/runs/net1-bayes-opt-1"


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
    assert client.get("/water-fairness/static/fonts/plex-sans.woff2").content[:4] == b"wOF2"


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
