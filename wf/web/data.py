"""Load benchmark evidence and draw maps from the source coordinates."""

import csv
import json
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from matplotlib import colormaps
from matplotlib.colors import to_hex

from wf.baselines import all_open, evaluate, rotation
from wf.networks import load_zones, open_network
from wf.score import supply_ratios
from wf.types import SupplyResult

RUNS = Path(__file__).resolve().parents[2] / "runs"
SUMMARY = RUNS / "summary"
METHODS = {
    "all_open": "All open",
    "rotation": "Rotation",
    "bayes_opt": "Bayesian timing",
    "codex": "Prior discovery",
    "frozen": "Fixed cutoff",
}
REFERENCE_DATE = "2026-12-20"


@dataclass(frozen=True)
class Run:
    id: str
    network: str
    method: str
    date: str
    evaluations: int
    cost: float
    data: dict[str, Any]


@dataclass(frozen=True)
class MapNode:
    name: str
    point: tuple[float, float]
    ratio: float
    demand: float
    delivered: float
    pressure: float | None
    colour: str
    worst: bool


@lru_cache(maxsize=1)
def preview_rows() -> dict[str, dict[str, dict[str, str]]]:
    """Index local hydraulic previews by town and closing minute."""
    result: dict[str, dict[str, dict[str, str]]] = {}
    with (SUMMARY / "schedule-preview.csv").open(encoding="utf-8") as source:
        for row in csv.DictReader(source):
            result.setdefault(row.pop("network"), {})[row.pop("closing")] = row
    return result


def runs() -> dict[str, Run]:
    """Return fixed, Bayesian, and archived discovery alternatives."""
    records: dict[str, Run] = {}
    with (SUMMARY / "single-candidate.csv").open(encoding="utf-8") as source:
        for row in csv.DictReader(source):
            network = row["network"]
            run_id = f"{network.lower()}-codex-fixed"
            records[run_id] = Run(
                run_id,
                network,
                "frozen",
                "2026-12-22",
                1,
                0,
                {
                    "row": row,
                    "budget": 1,
                    "rejected": row["rejections"].split("; ")
                    if row["rejections"]
                    else [],
                    "idea": "Open all virtual zones at 00:00 and close at 19:00. Household storage covers later demand where available.",
                },
            )
    seen_archives: set[tuple[str, str]] = set()
    for path in sorted(
        {
            *SUMMARY.glob("*/archive.json"),
            *RUNS.glob("*/archive.json"),
            *RUNS.glob("*/*/archive.json"),
        }
    ):
        archive = json.loads(path.read_text(encoding="utf-8"))
        if archive.get("historical"):
            continue
        if best := archive.get("best"):
            identity = archive["network"], archive["created_at"]
            if identity in seen_archives:
                continue
            seen_archives.add(identity)
            arrival = archive["created_at"]
            run_id = f"{archive['network'].lower()}-codex-{archive['seed']}-{arrival[11:19].replace(':', '')}"
            records[run_id] = Run(
                run_id,
                archive["network"],
                "codex",
                archive["created_at"][:10],
                archive["evaluations"],
                archive["usage"]["cost_usd"],
                {
                    "evaluation": best["evaluation"],
                    "idea": best["idea"],
                    "budget": archive["budget"],
                },
            )
    if (path := SUMMARY / "optimiser.json").exists():
        for item in json.loads(path.read_text(encoding="utf-8")):
            run_id = f"{item['network'].lower()}-bayes-opt-{item['seed']}"
            records[run_id] = Run(
                run_id,
                item["network"],
                "bayes_opt",
                REFERENCE_DATE,
                item["evaluations"],
                0,
                {
                    "evaluation": item["best"],
                    "budget": item["evaluations"],
                    "rejected": [
                        reason
                        for reason, _ in Counter(
                            reason
                            for trial in item["trace"]
                            for reason in trial["rejected"]
                        ).most_common(3)
                    ]
                    if item["best"] is None
                    else [],
                    "idea": "Bayesian timing chooses one opening and closing interval for each virtual supply zone.",
                },
            )
    if (path := SUMMARY / "baselines.csv").exists():
        reasons_file = SUMMARY / "baselines-rejected.json"
        rejections = (
            json.loads(reasons_file.read_text(encoding="utf-8"))
            if reasons_file.exists()
            else {}
        )
        with path.open(newline="", encoding="utf-8") as source:
            for item in csv.DictReader(source):
                if item["method"] == "bayes_opt":
                    continue
                run_id = f"{item['network'].lower()}-{item['method'].replace('_', '-')}"
                records[run_id] = Run(
                    run_id,
                    item["network"],
                    item["method"],
                    REFERENCE_DATE,
                    1,
                    0,
                    {
                        "row": item,
                        "budget": 1,
                        "rejected": rejections.get(
                            f"{item['network']}/{item['method']}", []
                        ),
                    },
                )
    return records


def showcase(records: list[Run]) -> dict[str, list[Run]]:
    """Compare one fixed schedule with the best available baseline per method."""
    groups: dict[str, list[Run]] = {}
    order = ("frozen", "all_open", "bayes_opt", "rotation")
    for run in records:
        if run.method != "frozen":
            continue
        entries = []
        for method in order:
            choices = [
                r for r in records if r.network == run.network and r.method == method
            ]
            if choices:
                entries.append(max(choices, key=_rank))
        if len(entries) == len(order):
            groups[run.network] = entries
    return groups


def _rank(run: Run) -> tuple[float, float]:
    values = (run.data.get("evaluation") or {}).get("score") or run.data.get("row", {})
    if values.get("equity") in (None, ""):
        return -1.0, -1.0
    return float(values["equity"]), float(values["worst_decile"])


@lru_cache(maxsize=12)
def fixed_evaluation(network: str, method: str) -> dict[str, Any]:
    """Load node-level outcomes for a fixed reference schedule."""
    from dataclasses import asdict

    schedule = rotation(network) if method == "rotation" else all_open(network)
    return asdict(evaluate(network, schedule))


@lru_cache(maxsize=6)
def geometry(
    network: str,
) -> tuple[dict[str, tuple[float, float]], list[tuple[str, str, bool]]]:
    """Scale all displays of one network to the same coordinates."""
    with open_network(network) as model:
        coordinates = model.getNodeCoordinates()
        names = model.getNodeNameID()
        if not coordinates["x"]:
            return {}, []
        x_values = [
            float(coordinates["x"][index]) for index in range(1, len(names) + 1)
        ]
        y_values = [
            float(coordinates["y"][index]) for index in range(1, len(names) + 1)
        ]
        span_x, span_y = max(x_values) - min(x_values), max(y_values) - min(y_values)
        scale = min(560 / max(span_x, 1), 376 / max(span_y, 1))
        left, top = (600 - span_x * scale) / 2, (416 - span_y * scale) / 2
        points = {
            name: (
                left + (x - min(x_values)) * scale,
                top + (max(y_values) - y) * scale,
            )
            for name, x, y in zip(names, x_values, y_values, strict=True)
        }
        references = {zone.inlet_reference for zone in load_zones(network)}
        links = [
            (names[a - 1], names[b - 1], str(link) in references)
            for (a, b), link in zip(
                model.getNodesConnectingLinksIndex(), model.getLinkNameID(), strict=True
            )
        ]
    return points, links


def network_map(network: str, evaluation: dict[str, Any] | None) -> dict[str, Any]:
    """Return SVG coordinates, supply colours and accessible labels."""
    if evaluation is None:
        return {"lines": [], "nodes": [], "legend": []}
    result = SupplyResult(**evaluation["result"])
    ratios = supply_ratios(result)
    worst = set(
        sorted(ratios, key=lambda node: (ratios[node], node))[: (len(ratios) + 9) // 10]
    )
    points, links = geometry(network)
    scale = colormaps["cividis"]
    return {
        "lines": [(points[a], points[b], boundary) for a, b, boundary in links],
        "nodes": [
            MapNode(
                node,
                point,
                ratios[node],
                result.demand_m3[node],
                result.delivered_m3[node],
                result.minimum_pressure_m.get(node),
                to_hex(scale(ratios[node])),
                node in worst,
            )
            for node, point in points.items()
            if node in ratios
        ],
        "initial_node": min(
            (node for node in points if node in ratios),
            key=lambda node: (ratios[node], node),
            default=None,
        ),
        "legend": [to_hex(scale(value / 4)) for value in range(5)],
    }
