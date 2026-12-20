import hashlib
import tomllib

import pytest

from wf.networks import DATA_DIR, NetworkSummary, network_path, network_summary


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        # BattLeDIM record 4017659, L-TOWN.inp.
        ("L-Town", NetworkSummary(785, 782, 905, 3, 1)),
        # University of Kentucky WDST archive, ky1.inp.
        ("Ky1", NetworkSummary(859, 856, 984, 0, 2)),
        # University of Kentucky WDST archive, ky6.inp.
        ("Ky6", NetworkSummary(548, 543, 644, 1, 3)),
        # University of Kentucky WDST archive, ky8.inp.
        ("Ky8", NetworkSummary(1332, 1325, 1614, 0, 5)),
        # OpenWaterAnalytics EPANET v2.2, Net1.inp and Net3.inp.
        ("Net1", NetworkSummary(11, 9, 12, 0, 1)),
        ("Net3", NetworkSummary(97, 92, 117, 0, 3)),
    ],
)
def test_network_matches_published_model(name: str, expected: NetworkSummary) -> None:
    manifest = tomllib.loads((DATA_DIR / "networks.toml").read_text())
    assert hashlib.sha256(network_path(name).read_bytes()).hexdigest() == manifest[name]["sha256"]
    assert network_summary(name) == expected


def test_network_rejects_mismatched_cache(tmp_path, monkeypatch) -> None:
    from wf import networks

    (tmp_path / "inp").mkdir()
    (tmp_path / "networks.toml").write_bytes((DATA_DIR / "networks.toml").read_bytes())
    (tmp_path / "inp/Net1.inp").write_bytes(b"invalid")
    monkeypatch.setattr(networks, "DATA_DIR", tmp_path)
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        network_path("Net1")
