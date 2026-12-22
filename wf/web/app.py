"""Run tables, network comparisons, and operator review."""

import json
import os
from dataclasses import asdict
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any
from urllib.parse import parse_qs

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from wf.baselines import evaluate
from wf.frozen import demand_samples, nominal
from wf.limits import load_limits
from wf.networks import load_zones
from wf.preview import CLOSINGS, preview
from wf.web import data
from wf.web.data import METHODS, Run, fixed_evaluation, network_map

ROOT = Path(__file__).resolve().parent
app = FastAPI(title="Water Fairness")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
templates = Jinja2Templates(directory=ROOT / "templates")


def _run(run_id: str) -> Run:
    if item := data.runs().get(run_id):
        return item
    raise HTTPException(404, "Run not found")


def _evaluation(run: Run) -> dict[str, Any] | None:
    if run.method == "frozen":
        return asdict(nominal(run.network))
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
        previews=data.preview_rows() if not (network or method or status) else {},
        runs=filtered,
        networks=sorted({run.network for run in records}),
        filters={"network": network, "method": method, "status": status},
        classify=_outcome,
        total=len(records),
    )


@lru_cache(maxsize=8)
def _preview_map(network: str, closing: int) -> dict[str, Any]:
    return network_map(network, asdict(preview(network, closing)))


@app.get("/preview/{network}/{closing}", response_class=HTMLResponse)
def preview_map(request: Request, network: str, closing: int) -> HTMLResponse:
    """Show a diagnostic supply map without saving or approving a schedule."""
    if closing not in CLOSINGS or network not in data.preview_rows():
        raise HTTPException(404, "Unknown schedule preview")
    return _render(
        request,
        "preview_map.html",
        map=_preview_map(network, closing),
        network=network,
        closing=f"{closing // 60:02}:{closing % 60:02}",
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
    """Render a local report from the verified figures."""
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
    return _render(request, "report.html", numbers=numbers, **context)


@app.get("/evidence/fixed.csv")
def fixed_summary() -> FileResponse:
    """Export the fixed candidate's six nominal results and intervals."""
    return FileResponse(
        data.SUMMARY / "single-candidate.csv",
        media_type="text/csv",
        filename="single-candidate.csv",
    )


@app.get("/evidence/draws.csv")
def fixed_draws() -> FileResponse:
    """Export the outcome of every demand draw."""
    return FileResponse(
        data.SUMMARY / "single-draws.csv",
        media_type="text/csv",
        filename="single-draws.csv",
    )


@lru_cache(maxsize=8)
def _scenario(network: str, draw: int) -> dict[str, Any]:
    sample = demand_samples(network, draw)[-1]
    return asdict(evaluate(network, nominal(network).schedule, sample))


@app.get("/runs/{run_id}/scenarios", response_class=HTMLResponse)
def scenario(request: Request, run_id: str, draw: int = 1) -> HTMLResponse:
    """Inspect one seeded scenario separately from the nominal review."""
    context = _run_context(run_id)
    run = context["run"]
    if run.method != "frozen" or not 1 <= draw <= int(run.data["row"]["scenarios"]):
        raise HTTPException(404, "Scenario not found")
    evaluation = _scenario(run.network, draw)
    return _render(
        request,
        "scenario.html",
        draw=draw,
        evaluation=evaluation,
        map=network_map(run.network, evaluation),
        **context,
    )
