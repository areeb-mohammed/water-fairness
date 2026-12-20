from wf.types import NetworkInfo, Schedule

PARAMS = {"storage_minutes": (270, 330)}


def schedule(net: NetworkInfo, params: dict[str, float]) -> Schedule:
    """Open together from empty storage and use stored water after closing."""
    start, end = net.supply_window
    reserve = 5 * round(params["storage_minutes"] / 5)
    closing = max(start + 1, end - reserve)
    return [(zone.id, start, closing) for zone in net.zones]
