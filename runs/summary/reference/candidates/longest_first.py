from wf.types import NetworkInfo, Schedule

PARAMS = {"share": (0.35, 0.8)}


def schedule(net: NetworkInfo, params: dict[str, float]) -> Schedule:
    start, end = net.supply_window
    zones = sorted(net.zones, key=lambda zone: -zone.demand_m3)
    duration = round((end - start) * params["share"])
    travel = end - start - duration
    return [
        (
            zone.id,
            start + round(i * travel / len(zones)),
            start + round(i * travel / len(zones)) + duration,
        )
        for i, zone in enumerate(zones)
    ]
