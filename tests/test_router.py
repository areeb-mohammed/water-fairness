import json
import sys

from wf.codex_call import call, parse_usage
from wf.router import Usage, route, within_budget

EVENT = {
    "type": "turn.completed",
    "usage": {"input_tokens": 1000, "cached_input_tokens": 500, "output_tokens": 100},
}


def test_escalation_and_budget() -> None:
    before = route("mutate", 1)
    after = route("mutate", 2)
    assert before.effort == "low"
    assert after.effort == "medium"
    assert within_budget(before.model, Usage())
    assert not within_budget(before.model, Usage(input_tokens=180000))
    assert not within_budget(before.model, Usage(cost_usd=4))


def test_recorded_codex_usage(tmp_path) -> None:
    fake = tmp_path / "codex.py"
    fake.write_text(
        "import pathlib, sys\n"
        "pathlib.Path(sys.argv[sys.argv.index('-o') + 1]).write_text('done')\n"
        f"print({json.dumps(EVENT)!r})\n",
        encoding="utf-8",
    )
    selected = route("mutate")
    evaluation = call(
        selected,
        "Test",
        tmp_path / "message.txt",
        executable=(sys.executable, str(fake)),
    )
    assert evaluation.message == "done"
    assert evaluation.usage == parse_usage(json.dumps(EVENT), selected.model)
    assert evaluation.usage == Usage(1000, 500, 100, 0.001025)
