import pytest

from wf.candidate import parameters, run, validate
from wf.types import NetworkInfo, ZoneInfo

NET = NetworkInfo("Net1", (ZoneInfo("1", 10, 0, 1),), (0, 1440), 100)


@pytest.mark.parametrize("line", ["import os", "open('secrets')", "eval('1')"])
def test_candidate_rejects_forbidden_operations(tmp_path, line: str) -> None:
    source = tmp_path / "candidate.py"
    source.write_text(
        f"{line}\nPARAMS = {{}}\ndef schedule(net, params):\n    return []\n"
    )
    assert validate(source)


def test_candidate_timeout(tmp_path) -> None:
    source = tmp_path / "candidate.py"
    source.write_text(
        "PARAMS = {}\ndef schedule(net, params):\n    while True:\n        pass\n"
    )
    assert parameters(source) == {}
    with pytest.raises(ValueError, match="exceeded"):
        run(source, NET, {}, timeout_s=0.25)
