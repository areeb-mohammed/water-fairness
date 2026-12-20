"""Download and open verified EPANET models."""

import hashlib
import json
import tomllib
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
from zipfile import ZipFile

from epyt import epanet  # type: ignore[import-untyped]

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


@dataclass(frozen=True)
class NetworkSummary:
    nodes: int
    junctions: int
    pipes: int
    valves: int
    tanks: int


@dataclass(frozen=True)
class Zone:
    id: str
    inlet_reference: str
    demand_nodes: tuple[str, ...]
    distance_links: int


def load_zones(name: str) -> tuple[Zone, ...]:
    """Read the checked-in demand groups for a benchmark."""
    if name not in network_names():
        raise ValueError(f"Unknown network {name!r}")
    data = json.loads((DATA_DIR / "zones" / f"{name}.json").read_text())
    return tuple(
        Zone(
            row["id"],
            row["inlet_reference"],
            tuple(row["demand_nodes"]),
            row["distance_links"],
        )
        for row in data
    )


def network_names() -> tuple[str, ...]:
    """Return the network names in manifest order."""
    return tuple(tomllib.loads((DATA_DIR / "networks.toml").read_text()))


def network_path(name: str) -> Path:
    """Fetch the model if necessary and verify the input bytes."""
    sources = tomllib.loads((DATA_DIR / "networks.toml").read_text())
    if name not in sources:
        raise ValueError(f"Unknown network {name!r}. Choose from {', '.join(sources)}.")
    source = sources[name]
    path = DATA_DIR / "inp" / f"{name}.inp"
    if path.exists():
        data = path.read_bytes()
    else:
        with urlopen(source["url"], timeout=45) as response:
            data = response.read()
        if "member" in source:
            with ZipFile(BytesIO(data)) as archive:
                data = archive.read(source["member"])
    if hashlib.sha256(data).hexdigest() != source["sha256"]:
        raise ValueError(f"SHA-256 mismatch for {name} at {path}")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
            temporary.write(data)
        temporary_path = Path(temporary.name)
        try:
            temporary_path.replace(path)
        finally:
            temporary_path.unlink(missing_ok=True)
    return path


def load_network(name: str) -> epanet:
    """Open a checked network in EPyT. The caller owns the model."""
    return epanet(str(network_path(name)), display_msg=False)


def network_summary(name: str) -> NetworkSummary:
    """Count model elements using EPANET's classifications."""
    model = load_network(name)
    try:
        return NetworkSummary(
            model.getNodeCount(),
            model.getNodeJunctionCount(),
            model.getLinkPipeCount(),
            model.getLinkValveCount(),
            model.getNodeTankCount(),
        )
    finally:
        model.unload()
