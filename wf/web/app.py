"""Run tables, network comparisons, and operator review."""

import json
import logging
import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any
from urllib.parse import parse_qs

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from wf.codex_call import call
from wf.limits import load_limits
from wf.networks import load_zones
from wf.router import route
from wf.web import data
from wf.web.data import METHODS, Run, fixed_evaluation, network_map
from wf.web.report import unsupported_numbers

ROOT = Path(__file__).resolve().parent
app = FastAPI(title="Water Fairness")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
templates = Jinja2Templates(directory=ROOT / "templates")
log = logging.getLogger(__name__)


def _run(run_id: str) -> Run:
    if item := data.runs().get(run_id):
        return item
    raise HTTPException(404, "Run not found")


def _evaluation(run: Run) -> dict[str, Any] | None:
    if "evaluation" in run.data:
        value: dict[str, Any] | None = run.data["evaluation"]
        return value
    return fixed_evaluation(run.network, run.method)


def _metric(run: Run, name: str) -> str:
    value = (run.data.get("evaluation") or {}).get("score") or run.data.get("row", {})
    metric = value.get(name)
    return f"{float(metric):.1%}" if metric not in (None, "") else "—"


def _approval_path(run_id: str) -> Path:
    return data.RUNS / run_id / "approval.json"


def _render(request: Request, template: str, **context: object) -> HTMLResponse:
    return templates.TemplateResponse(
        request, template, {"methods": METHODS, "metric": _metric, **context}
    )


def _outcome(run: Run) -> str:
    if _metric(run, "equity") != "—":
        return "accepted"
    return "rejected" if run.data.get("rejected") else "unavailable"


def _run_context(run_id: str) -> dict[str, Any]:
    run = _run(run_id)
    path = _approval_path(run_id)
    return {
        "run": run,
        "outcome": _outcome(run),
        "approval": json.loads(path.read_text(encoding="utf-8"))
        if path.exists()
        else None,
    }


@app.get("/", response_class=HTMLResponse)
def index(
    request: Request, network: str = "", method: str = "", status: str = ""
) -> HTMLResponse:
    """List recorded runs filtered by network, method, and outcome."""
    records = list(data.runs().values())
    filtered = [
        run
        for run in records
        if (not network or run.network == network)
        and (not method or run.method == method)
        and (not status or _outcome(run) == status)
    ]
    return _render(
        request,
        "index.html",
        benchmarks={} if network or method or status else data.showcase(records),
        scenarios=data.scenario_results(),
        runs=filtered,
        networks=sorted({run.network for run in records}),
        filters={"network": network, "method": method, "status": status},
        classify=_outcome,
        total=len(records),
    )


@app.get("/evidence/scenarios.csv")
def download_scenarios() -> FileResponse:
    """Download recorded demand scenario summaries."""
    return FileResponse(
        data.SUMMARY / "robustness.csv",
        media_type="text/csv",
        filename="water-fairness-scenarios.csv",
    )


@app.get("/runs/{run_id}", response_class=HTMLResponse)
def detail(request: Request, run_id: str) -> HTMLResponse:
    """Show a run map and related benchmark results."""
    context = _run_context(run_id)
    run = context["run"]
    network_runs = [
        entry for entry in data.runs().values() if entry.network == run.network
    ]
    evaluation = _evaluation(run)
    return _render(
        request,
        "detail.html",
        map=network_map(run.network, evaluation),
        network_runs=network_runs,
        evaluation=evaluation,
        limits=load_limits(run.network),
        **context,
    )


@app.get("/runs/{run_id}/compare", response_class=HTMLResponse)
def compare(request: Request, run_id: str) -> HTMLResponse:
    """Compare rotation and the selected schedule at one map scale."""
    context = _run_context(run_id)
    run = context["run"]
    today, proposal = fixed_evaluation(run.network, "rotation"), _evaluation(run)
    return _render(
        request,
        "compare.html",
        today=today,
        proposal=proposal,
        maps=[network_map(run.network, today), network_map(run.network, proposal)],
        **context,
    )


@app.get("/runs/{run_id}/schedule", response_class=HTMLResponse)
def schedule(request: Request, run_id: str) -> HTMLResponse:
    """Show the reviewable and printable operator schedule."""
    context = _run_context(run_id)
    run = context["run"]
    return _render(
        request,
        "schedule.html",
        evaluation=_evaluation(run),
        zones={zone.id: zone for zone in load_zones(run.network)},
        read_only=os.environ.get("WF_READ_ONLY") == "1",
        **context,
    )


@app.post("/runs/{run_id}/schedule")
async def approve(request: Request, run_id: str) -> RedirectResponse:
    """Record a named simulation-review decision."""
    if os.environ.get("WF_READ_ONLY") == "1":
        raise HTTPException(403, "Schedule review is disabled on this server")
    run = _run(run_id)
    evaluation = _evaluation(run)
    if evaluation is None or evaluation["score"] is None:
        raise HTTPException(409, "A rejected simulation cannot be approved")
    if request.headers.get("origin") not in (None, str(request.base_url).rstrip("/")):
        raise HTTPException(403, "Submit the review from this site")
    if not request.headers.get("content-type", "").startswith(
        "application/x-www-form-urlencoded"
    ):
        raise HTTPException(415, "Use the schedule review form")
    raw = bytearray()
    async for chunk in request.stream():
        raw.extend(chunk)
        if len(raw) > 4096:
            raise HTTPException(413, "Review is too long")
    fields = {
        key: values[0].strip() for key, values in parse_qs(raw.decode("utf-8")).items()
    }
    name, decision, reason = (
        fields.get(key, "") for key in ("name", "decision", "reason")
    )
    if (
        not name
        or len(name) > 120
        or decision not in {"approved", "rejected"}
        or not reason
    ):
        raise HTTPException(422, "Enter a name, decision and reason")
    destination = _approval_path(run_id)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        dir=destination.parent, delete=False, mode="w", encoding="utf-8"
    ) as output:
        json.dump(
            {
                "name": name,
                "decision": decision,
                "reason": reason,
                "time": datetime.now(UTC).isoformat(),
            },
            output,
            indent=2,
        )
    temporary = Path(output.name)
    try:
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    return RedirectResponse(
        request.url_for("schedule", run_id=run_id).path, status_code=303
    )


@app.get("/runs/{run_id}/report", response_class=HTMLResponse)
def report(request: Request, run_id: str) -> HTMLResponse:
    """Show verified figures and optionally a numerical-checked model report."""
    context = _run_context(run_id)
    run = context["run"]
    evaluation = _evaluation(run)
    numbers = {}
    if evaluation and evaluation["score"]:
        numbers = {
            **evaluation["score"],
            "supply_m3": evaluation["result"]["total_supplied_m3"],
            "operations": evaluation["result"]["valve_operations"],
            "cost_usd": run.cost,
        }
    message = ""
    if numbers and os.environ.get("WF_ENABLE_REPORT_MODEL") == "1":
        prompt = (data.RUNS.parent / "prompts/report.md").read_text(encoding="utf-8")
        for attempt in range(2):
            try:
                reply = call(
                    route("report"),
                    prompt
                    + "\n"
                    + json.dumps(numbers)
                    + "\nThe result is from a virtual-shutoff benchmark simulation.",
                    data.RUNS / run_id / f"report-{attempt}.txt",
                    read_only=True,
                )
            except (OSError, subprocess.TimeoutExpired, ValueError) as error:
                log.warning("Report generation failed for %s: %s", run_id, error)
                break
            invalid = unsupported_numbers(reply.message, tuple(numbers.values()))
            if reply.returncode == 0 and not invalid:
                message = reply.message
                break
            log.warning("Report figures failed validation for %s: %s", run_id, invalid)
    return _render(request, "report.html", numbers=numbers, message=message, **context)
