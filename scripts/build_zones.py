"""Generate connected demand groups from the benchmark topologies."""

import json
from dataclasses import asdict

import networkx as nx

from wf.networks import DATA_DIR, Zone, load_network, network_names

ZONE_COUNTS = {"Net1": 4, "Net3": 4, "L-Town": 6, "Ky1": 4, "Ky6": 4, "Ky8": 6}


def build_zones(name: str) -> tuple[Zone, ...]:
    """Partition demand nodes around well-separated source-relative seeds."""
    model = load_network(name)
    try:
        node_ids = model.getNodeNameID()
        base = model.getNodeBaseDemands()
        demands = {
            node_ids[i - 1]
            for i in model.getNodeJunctionIndex()
            if any(values[i - 1] > 0 for values in base.values())
        }
        sources = [node_ids[i - 1] for i in model.getNodeReservoirIndex()]
        links = [
            (node_ids[a - 1], node_ids[b - 1], str(link), kind)
            for (a, b), link, kind in zip(
                model.getNodesConnectingLinksIndex(),
                model.getLinkNameID(),
                model.getLinkType(),
                strict=True,
            )
        ]
    finally:
        model.unload()
    graph = nx.Graph()
    graph.add_edges_from((a, b) for a, b, _, _ in links)
    source_distance = nx.multi_source_dijkstra_path_length(graph, sources)
    if not demands <= source_distance.keys():
        raise ValueError(f"{name} has a demand node disconnected from every reservoir")
    seeds = [min(demands, key=lambda node: (source_distance[node], node))]
    while len(seeds) < ZONE_COUNTS[name]:
        distance = nx.multi_source_dijkstra_path_length(graph, seeds)
        seeds.append(
            max(
                sorted(demands),
                key=lambda node: (distance[node], source_distance[node]),
            )
        )
    cells = nx.voronoi_cells(graph, seeds)
    zones = []
    for i, seed in enumerate(seeds, 1):
        cell = cells[seed]
        boundaries = [
            (
                kind not in {"PIPE", "CVPIPE"},
                min(source_distance.get(a, 10**9), source_distance.get(b, 10**9)),
                link,
            )
            for a, b, link, kind in links
            if (a in cell) != (b in cell)
        ]
        if not boundaries:
            raise ValueError(f"{name} zone {i} has no boundary link")
        _, _, reference = min(boundaries)
        zones.append(
            Zone(
                str(i), reference, tuple(sorted(cell & demands)), source_distance[seed]
            )
        )
    return tuple(zones)


if __name__ == "__main__":
    directory = DATA_DIR / "zones"
    directory.mkdir(parents=True, exist_ok=True)
    for network in network_names():
        zones = build_zones(network)
        (directory / f"{network}.json").write_text(
            json.dumps([asdict(zone) for zone in zones], indent=2) + "\n",
            encoding="utf-8",
        )
