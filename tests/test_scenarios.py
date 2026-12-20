from scripts.robustness import interval
from wf.scenarios import scenarios


def test_scenarios_repeat_for_the_same_seed_and_node_set() -> None:
    first = scenarios(["b", "a"], 5, 1, 0.2)
    assert first == scenarios(["a", "b"], 5, 1, 0.2)
    assert first != scenarios(["a", "b"], 5, 2, 0.2)


def test_interval_uses_empirical_percentiles() -> None:
    assert interval([float(n) for n in range(101)]) == (2.5, 50, 97.5)
