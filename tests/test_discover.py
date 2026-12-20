import json
import sys

import pytest

from wf.discover import discover, replay
from wf.evaluation_budget import (
    LEDGER_ENV,
    BudgetExhausted,
    count_evaluation,
    start_budget,
)


def test_fake_codex_run_records_candidate_and_honours_budget(tmp_path) -> None:
    fake = tmp_path / "codex.py"
    fake.write_text(
        "import json, pathlib, re, sys\n"
        "prompt = sys.stdin.read()\n"
        "path = pathlib.Path(re.search(r'Candidate path (.*?)\\. Python interpreter', prompt)[1])\n"
        "path.write_text('PARAMS = {}\\ndef schedule(net, params):\\n    return [(z.id, 0, 1100) for z in net.zones]\\n')\n"
        "pathlib.Path(sys.argv[sys.argv.index('-o') + 1]).write_text('Extend simultaneous supply.')\n"
        "print(json.dumps({'type': 'turn.completed', 'usage': {'input_tokens': 100, 'output_tokens': 20}}))\n",
        encoding="utf-8",
    )
    output = tmp_path / "run"
    archive = discover(
        "Net1", 4, 1, output, executable=(sys.executable, str(fake)), max_calls=2
    )
    record = json.loads(archive.read_text())
    assert record["evaluations"] == 4
    assert record["best"]["path"] == "candidate_001.py"
    assert record["usage"]["output_tokens"] == 20
    assert (output / "log.md").exists()
    assert "wf" not in (tmp_path / "usage.csv").read_text().splitlines()[0]
    assert replay(output)["score"] == record["best"]["evaluation"]["score"]


def test_budget_reservation_stops_before_an_extra_simulation(
    tmp_path, monkeypatch
) -> None:
    path = tmp_path / "ledger.db"
    start_budget(path, 1)
    monkeypatch.setenv(LEDGER_ENV, str(path))
    count_evaluation()
    with pytest.raises(BudgetExhausted):
        count_evaluation()
