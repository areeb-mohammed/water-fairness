"""Validate and run local schedule programs in a bounded subprocess."""

import ast
import json
import subprocess
import sys
from dataclasses import asdict
from math import isfinite
from pathlib import Path

from wf.optimise import ParameterBounds
from wf.sim import schedule_windows
from wf.types import NetworkInfo, Schedule

ALLOWED_IMPORTS = frozenset({"math", "itertools", "dataclasses", "wf.types"})
EXPORTED_NAMES = {
    "math": frozenset(
        {"ceil", "floor", "sqrt", "log", "exp", "isfinite", "fsum", "pi"}
    ),
    "itertools": frozenset(
        {"accumulate", "chain", "combinations", "islice", "pairwise", "product"}
    ),
    "dataclasses": frozenset({"replace"}),
    "wf.types": frozenset({"NetworkInfo", "ZoneInfo", "Schedule"}),
}
ALLOWED_ATTRIBUTES = frozenset().union(
    *EXPORTED_NAMES.values(),
    {
        "types",
        "id",
        "demand_m3",
        "elevation_m",
        "distance_links",
        "name",
        "zones",
        "supply_window",
        "budget_m3",
        "append",
        "extend",
        "get",
        "items",
        "keys",
        "values",
    },
)
DENIED_NAMES = frozenset(
    {
        "open",
        "eval",
        "exec",
        "compile",
        "input",
        "getattr",
        "setattr",
        "delattr",
        "globals",
        "locals",
        "vars",
        "dir",
        "breakpoint",
        "help",
        "type",
        "super",
        "exit",
        "quit",
        "print",
    }
)


def validate(path: Path) -> list[str]:
    """Return reasons that a file fails the candidate rules."""
    return _validate(path.read_text(encoding="utf-8"), str(path))


def _validate(source: str, filename: str) -> list[str]:
    if len(source) > 40_000 or len(source.splitlines()) > 300:
        return ["Candidate exceeds the source size limit"]
    try:
        tree = ast.parse(source, filename=filename)
    except SyntaxError as error:
        return [f"Line {error.lineno}: {error.msg}"]
    issues = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            if any(alias.name not in ALLOWED_IMPORTS for alias in node.names):
                issues.append(f"Line {node.lineno}: import is outside the allowlist")
        elif isinstance(node, ast.ImportFrom):
            if (
                node.level
                or node.module not in ALLOWED_IMPORTS
                or any(
                    alias.name not in EXPORTED_NAMES.get(node.module or "", ())
                    for alias in node.names
                )
            ):
                issues.append(f"Line {node.lineno}: import is outside the allowlist")
        elif isinstance(node, ast.Attribute) and node.attr not in ALLOWED_ATTRIBUTES:
            issues.append(f"Line {node.lineno}: attribute outside the allowlist")
        elif isinstance(node, ast.Name) and (
            node.id.startswith("__") or node.id in DENIED_NAMES
        ):
            issues.append(f"Line {node.lineno}: forbidden name {node.id}")
        elif isinstance(
            node, (ast.ClassDef, ast.AsyncFunctionDef, ast.AsyncFor, ast.AsyncWith)
        ):
            issues.append(f"Line {node.lineno}: unsupported candidate syntax")
    if not any(
        isinstance(node, ast.FunctionDef) and node.name == "schedule"
        for node in tree.body
    ):
        issues.append("Define schedule(net, params)")
    return issues


def _request(path: Path, payload: dict[str, object], timeout_s: float) -> object:
    source = path.read_text(encoding="utf-8")
    issues = _validate(source, str(path))
    if issues:
        raise ValueError("; ".join(issues))
    request = {"source": source, **payload}
    try:
        completed = subprocess.run(
            [
                sys.executable,
                "-I",
                str(Path(__file__).with_name("_candidate_worker.py")),
            ],
            input=json.dumps(request, allow_nan=False),
            capture_output=True,
            encoding="utf-8",
            timeout=timeout_s,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise ValueError(f"Candidate exceeded {timeout_s:g} s") from error
    if completed.returncode != 0:
        raise ValueError(f"Candidate process failed: {completed.stderr[-600:].strip()}")
    response = json.loads(completed.stdout)
    if "error" in response:
        raise ValueError(str(response["error"]))
    return response["result"]


def parameters(path: Path, timeout_s: float = 10) -> ParameterBounds:
    """Read finite parameter bounds without running a hydraulic evaluation."""
    raw = _request(path, {}, timeout_s)
    if not isinstance(raw, dict) or len(raw) > 12:
        raise ValueError("PARAMS must be a dictionary of up to 12 bounds")
    bounds = {}
    for name, bound in raw.items():
        if (
            not isinstance(name, str)
            or not name.isidentifier()
            or not isinstance(bound, list)
            or len(bound) != 2
        ):
            raise ValueError("Each PARAMS key must have a two-number bound")
        low, high = bound
        if (
            any(
                type(value) not in {int, float} or not isfinite(value)
                for value in bound
            )
            or low > high
        ):
            raise ValueError(f"Invalid parameter bounds for {name}")
        bounds[name] = (float(low), float(high))
    return bounds


def run(
    path: Path, net: NetworkInfo, params: dict[str, float], timeout_s: float = 10
) -> Schedule:
    """Run the schedule function and validate its returned entries."""
    raw = _request(path, {"network": asdict(net), "params": params}, timeout_s)
    if not isinstance(raw, list) or len(raw) > 2 * len(net.zones):
        raise ValueError("Schedule must be a list with at most two entries per zone")
    schedule = []
    for entry in raw:
        if (
            not isinstance(entry, list)
            or len(entry) != 3
            or not isinstance(entry[0], str)
        ):
            raise ValueError("Each schedule entry needs a zone ID, opening and closing")
        schedule.append((entry[0], entry[1], entry[2]))
    schedule_windows(schedule, {zone.id for zone in net.zones})
    return schedule
