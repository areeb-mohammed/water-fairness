from wf.types import NetworkInfo, Schedule

PARAMS = {"open_hours": (17.0, 21.0)}


def schedule(net: NetworkInfo, params: dict[str, float]) -> Schedule:
    """Open all zones together and use household storage after a common cutoff."""
    start, end = net.supply_window
    cutoff = min(end, start + 15 * round(4 * params["open_hours"]))
    return [(zone.id, start, cutoff) for zone in net.zones]
