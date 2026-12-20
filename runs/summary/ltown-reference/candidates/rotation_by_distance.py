from wf.types import NetworkInfo, Schedule

PARAMS = {"overlap": (0.0, 0.6)}


def schedule(net: NetworkInfo, params: dict[str, float]) -> Schedule:
    start, end = net.supply_window
    zones = sorted(net.zones, key=lambda zone: -zone.distance_links)
    span = (end - start) / len(zones)
    return [
        (
            zone.id,
            start + round(i * span),
            min(end, start + round((i + 1 + params["overlap"]) * span)),
        )
        for i, zone in enumerate(zones)
    ]
