"""Export checked node values for the read-only site without a remote solver."""

import csv
import json
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import product
from math import isclose
from pathlib import Path

from matplotlib import colormaps
from matplotlib.colors import to_hex

from wf.baselines import evaluate
from wf.frozen import demand_samples, frozen_schedule
from wf.networks import network_names
from wf.preview import CLOSINGS, preview
from wf.score import supply_ratios

SUMMARY = Path("runs/summary")
CACHE = Path(".venv/netlify-maps")
SCALE = colormaps["cividis"]
COLORS = [to_hex(SCALE(i)) for i in range(256)]
samples = lru_cache(maxsize=1)(demand_samples)
schedule = lru_cache(maxsize=1)(frozen_schedule)


def batch(job: tuple[str, str, int]) -> None:
    """Save a group of previews or draws after checking the recorded outcomes."""
    name, kind, start = job
    filename, column, count = (
        ("single-draws.csv", "scenario", 200)
        if kind == "draw"
        else ("schedule-preview.csv", "closing", 48)
    )
    with (SUMMARY / filename).open(encoding="utf-8") as source:
        expected = {
            int(r[column]): r for r in csv.DictReader(source) if r["network"] == name
        }
    output = CACHE / f"{name}-{kind}-{start}.json"
    if output.exists():
        return
    records = []
    for i in range(start, min(start + 10, count)):
        if kind == "draw":
            key = i + 1
            result = evaluate(name, schedule(name), samples(name, 200)[i])
        else:
            key = CLOSINGS[i]
            result = preview(name, key)
        row = expected[key]
        if (
            bool(row["equity"]) != bool(result.score)
            or (result.score and not isclose(float(row["equity"]), result.score.equity))
            or "; ".join(result.rejected) != row.get("rejections", row.get("rejected"))
        ):
            raise ValueError(f"Evidence mismatch for {name} {kind} {key}")
        data = result.result
        ratios = supply_ratios(data)
        ordered = sorted(ratios, key=lambda n: (ratios[n], n))
        worst = set(ordered[: (len(ordered) + 9) // 10])
        records.append(
            {
                "first": ordered[0],
                "equity": f"{result.score.equity:.1%}" if result.score else "—",
                "decile": f"{result.score.worst_decile:.1%}" if result.score else "—",
                "volume": f"{data.total_supplied_m3:.1f}",
                "rejected": "; ".join(result.rejected),
                "nodes": {
                    n: [
                        round(data.demand_m3[n], 2),
                        round(data.delivered_m3[n], 2),
                        round(100 * r, 1),
                        round(p, 1)
                        if (p := data.minimum_pressure_m.get(n)) is not None
                        else None,
                        COLORS[min(255, int(256 * r))],
                        int(n in worst),
                    ]
                    for n, r in ratios.items()
                },
            }
        )
    output.write_text(
        json.dumps(records, separators=(",", ":"), allow_nan=False), encoding="utf-8"
    )
    print(output.name, flush=True)


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    jobs = [
        *product(network_names(), ["slider"], range(0, 48, 10)),
        *product(network_names(), ["draw"], range(0, 200, 10)),
    ]
    with ProcessPoolExecutor(max_workers=7) as pool:
        list(pool.map(batch, jobs))
