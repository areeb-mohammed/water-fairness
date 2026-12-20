from wf.limits import Limits, violations
from wf.types import SupplyResult


def test_replayed_operation_count_must_match_schedule() -> None:
    result = SupplyResult({"a": 4}, {"a": 4}, {"a": 15}, 4, 2)
    assert "reported valve operations disagree with schedule" in violations(
        result, [], Limits(10, 5, (0, 1440))
    )
