from wf.limits import Limits, violations
from wf.types import SupplyResult


def test_replayed_operation_count_must_match_schedule() -> None:
    result = SupplyResult({"a": 4}, {"a": 4}, {"a": 15}, 4, 2)
    assert "reported valve operations disagree with schedule" in violations(
        result, [], Limits(10, 5, (0, 1440))
    )


def test_replayed_volumes_must_conserve_water() -> None:
    result = SupplyResult({"a": 100}, {"a": 100}, {"a": 15}, 0, 2)
    assert "delivered water exceeds supply or is invalid" in violations(
        result, [("1", 0, 1440)], Limits(10, 5, (0, 1440))
    )
