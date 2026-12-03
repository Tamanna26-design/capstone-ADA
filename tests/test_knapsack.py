"""Unit tests for Phase 2B 0/1 Knapsack Dynamic Programming optimization."""
import pytest

from algorithms.knapsack import solve_knapsack_dp
from modules.models import Parcel


def _make_parcel(pid: str, weight: float, priority: int, value: float = 100.0) -> Parcel:
    return Parcel(
        parcel_id=pid,
        parcel_name=f"Parcel {pid}",
        destination="Zone A",
        weight=weight,
        deadline=1,
        priority=priority,
        value=value,
    )


def test_knapsack_beats_greedy_and_never_exceeds_capacity():
    # Classic 0/1 knapsack trap:
    # Greedy by priority/kg picks P1 (w=6, p=6, ratio=1.0) leaving 4kg unused -> total 6.
    # Optimal 0/1 DP picks P2 + P3 (w=5+5=10, p=5+5=10).
    parcels = [
        _make_parcel("P1", weight=6.0, priority=6, value=600),
        _make_parcel("P2", weight=5.0, priority=5, value=500),
        _make_parcel("P3", weight=5.0, priority=5, value=500),
    ]
    res = solve_knapsack_dp(parcels, capacity=10.0)
    selected_ids = {p.parcel_id for p in res.selected_parcels}
    assert selected_ids == {"P2", "P3"}
    assert res.total_weight <= 10.0
    assert res.total_priority == 10
    assert [p.parcel_id for p in res.rejected_parcels] == ["P1"]


def test_knapsack_fractional_weights_strict_capacity_guard():
    # Ensure ceil weight rounding prevents floating-point sum from exceeding capacity
    parcels = [
        _make_parcel("A", weight=3.34, priority=5, value=500),
        _make_parcel("B", weight=3.34, priority=5, value=500),
        _make_parcel("C", weight=3.34, priority=5, value=500),
    ]
    res = solve_knapsack_dp(parcels, capacity=10.0, scale=10)
    assert res.total_weight <= 10.0
    assert len(res.selected_parcels) == 2


def test_knapsack_zero_capacity_and_invalid_inputs():
    parcels = [_make_parcel("A", weight=2.0, priority=4)]
    zero_res = solve_knapsack_dp(parcels, capacity=0.0)
    assert zero_res.selected_parcels == []
    assert len(zero_res.rejected_parcels) == 1

    with pytest.raises(ValueError):
        solve_knapsack_dp(parcels, capacity=-5.0)
    with pytest.raises(ValueError):
        solve_knapsack_dp([_make_parcel("BAD", weight=-1.0, priority=2)], capacity=10.0)
