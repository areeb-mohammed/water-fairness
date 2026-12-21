"""Check Ky1 timing and household withdrawal assumptions."""

import csv
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from epyt import epanet

from wf import sim
from wf.baselines import evaluate
from wf.networks import load_zones, open_network
from wf.types import Schedule

OUTPUT = Path("runs/summary/ky1-feasibility.csv")


@contextmanager
def _damped_network(name: str) -> Iterator[epanet]:
    with open_network(name) as model:
        model.setOptionsMaxTrials(500)
        model.setOptionsDampLimit(0.01)
        yield model


def _measure(
    mode: str, case: str, refill: float, schedule: Schedule
) -> dict[str, object]:
    outcome = evaluate("Ky1", schedule)
    result = outcome.result
    pressure, node = min(
        ((p, name) for name, p in result.minimum_pressure_m.items() if p is not None),
        default=(None, ""),
    )
    return {
        "mode": mode,
        "case": case,
        "refill_factor": refill,
        "schedule": ";".join(f"{zone}:{start}-{end}" for zone, start, end in schedule),
        "minimum_pressure_m": pressure,
        "minimum_pressure_node": node,
        "supplied_m3": result.total_supplied_m3,
        "nodes_with_delivery": sum(
            volume > 0 for volume in result.delivered_m3.values()
        ),
        "equity": outcome.score.equity if outcome.score else None,
        "warnings": "; ".join(result.hydraulic_warnings),
        "rejections": "; ".join(outcome.rejected),
    }


def main() -> None:
    """Write the nominal grid and separately labelled sensitivity runs."""
    zones = tuple(zone.id for zone in load_zones("Ky1"))
    groups = [("concurrent", zones), *((f"zone {zone}", (zone,)) for zone in zones)]
    rows = [
        _measure(
            "nominal",
            case,
            sim.REFILL_FACTOR,
            [(zone, start, start + 60) for zone in group],
        )
        for start in range(0, 1440, 120)
        for case, group in groups
    ]
    schedules = {
        "zone 1": [("1", 1320, 1380)],
        "concurrent": [(zone, 1320, 1380) for zone in zones],
        "staggered": [
            (zone, 1200 + 60 * i, 1260 + 60 * i) for i, zone in enumerate(zones)
        ],
    }
    with patch.object(sim, "open_network", _damped_network):
        for refill in (3.0, 2.0, 1.5, 1.0):
            with patch.object(sim, "REFILL_FACTOR", refill):
                rows.extend(
                    _measure("damped sensitivity", case, refill, schedule)
                    for case, schedule in schedules.items()
                )
        for refill in (1.05, 1.10, 1.15, 1.20, 1.25):
            with patch.object(sim, "REFILL_FACTOR", refill):
                rows.append(
                    _measure(
                        "damped sensitivity",
                        "staggered",
                        refill,
                        schedules["staggered"],
                    )
                )
    with OUTPUT.open("w", newline="", encoding="utf-8") as destination:
        writer = csv.DictWriter(destination, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
