from importlib import import_module


def test_wf_can_be_imported() -> None:
    assert import_module("wf").__name__ == "wf"
