from dataclasses import replace

import pytest
from hypothesis import given
from hypothesis import strategies as st

from wf.limits import Limits, violations
from wf.score import Score, score
from wf.types import SupplyResult


def sample(demand: dict[str, float], delivered: dict[str, float]) -> SupplyResult:
    return SupplyResult(
        demand, delivered, dict.fromkeys(demand, 15), sum(delivered.values()), 2
    )


@given(st.integers(min_value=1, max_value=500), st.integers(min_value=0, max_value=100))
def test_equal_supply_has_zero_inequality(volume: int, percent: int) -> None:
    ratio = percent / 100
    result = score(
        sample({"a": volume, "b": volume}, {"a": volume * ratio, "b": volume * ratio})
    )
    assert result.equity == pytest.approx(ratio)
    assert result.worst_decile == pytest.approx(ratio)
    assert result.gini == 0


@given(st.integers(min_value=1, max_value=1000))
def test_scaling_volumes_keeps_score(scale: int) -> None:
    result = score(
        sample({"a": 2 * scale, "b": 8 * scale}, {"a": scale, "b": 6 * scale})
    )
    assert result == score(sample({"a": 2, "b": 8}, {"a": 1, "b": 6}))


@given(st.integers(min_value=0, max_value=1000))
def test_extra_delivery_has_no_value(extra: int) -> None:
    assert score(sample({"a": 1}, {"a": 1 + extra})) == Score(1, 1, 0)


def test_limits_give_rejection_reasons() -> None:
    result = sample({"a": 10}, {"a": 8})
    limits = Limits(10, 5, (60, 120))
    schedule = [("1", 60, 120)]
    assert violations(result, schedule, limits) == []
    assert violations(replace(result, total_supplied_m3=11), schedule, limits) == [
        "daily volume exceeds budget or is invalid"
    ]
    assert violations(
        replace(result, minimum_pressure_m={"a": 4}), schedule, limits
    ) == ["served-node pressure below minimum or unavailable"]
    assert violations(result, [("1", 60, 90), ("1", 90, 120)], limits) == [
        "more than two valve operations in a zone"
    ]
    assert violations(result, [("1", 59, 120)], limits) == [
        "supply outside daily window"
    ]
    assert violations(
        replace(result, hydraulic_warnings=("imbalance",)), schedule, limits
    ) == ["hydraulic solver reported instability or imbalance"]
