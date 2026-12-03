"""Unit tests for Phase 2A Merge Sort parcel prioritization."""
import pytest

from algorithms.sorting import merge_sort_parcels
from modules.models import Parcel


def _make_parcel(pid: str, deadline: int, priority: int, weight: float) -> Parcel:
    return Parcel(
        parcel_id=pid,
        parcel_name=f"Item {pid}",
        destination="Zone A",
        weight=weight,
        deadline=deadline,
        priority=priority,
        value=100.0,
    )


def test_sort_by_deadline_then_priority_then_weight():
    parcels = [
        _make_parcel("P4", deadline=2, priority=5, weight=2.0),
        _make_parcel("P2", deadline=1, priority=3, weight=1.0),
        _make_parcel("P3", deadline=1, priority=5, weight=4.0),
        _make_parcel("P1", deadline=1, priority=5, weight=1.5),
    ]
    res = merge_sort_parcels(parcels)
    ordered_ids = [p.parcel_id for p in res.sorted_parcels]
    assert ordered_ids == ["P1", "P3", "P2", "P4"]
    assert res.comparisons > 0
    assert res.execution_time_ms >= 0.0
    # Original order must remain untouched
    assert [p.parcel_id for p in res.original_parcels] == ["P4", "P2", "P3", "P1"]


def test_sort_empty_and_single():
    empty_res = merge_sort_parcels([])
    assert empty_res.sorted_parcels == []
    assert empty_res.comparisons == 0

    single = [_make_parcel("P1", 1, 5, 2.0)]
    single_res = merge_sort_parcels(single)
    assert [p.parcel_id for p in single_res.sorted_parcels] == ["P1"]


def test_sort_tie_break_by_parcel_id():
    parcels = [
        _make_parcel("PCL-02", deadline=1, priority=4, weight=2.0),
        _make_parcel("PCL-01", deadline=1, priority=4, weight=2.0),
    ]
    res = merge_sort_parcels(parcels)
    assert [p.parcel_id for p in res.sorted_parcels] == ["PCL-01", "PCL-02"]
