"""Phase 2A: Parcel Prioritization using Merge Sort (implemented from scratch)."""
from __future__ import annotations

import time
from typing import List, Tuple

from modules.models import Parcel, SortingResult


def parcel_sort_key(parcel: Parcel) -> Tuple[int, int, float, str]:
    """
    Comparison key for parcel prioritization:
      1. Earliest delivery deadline first (ascending)
      2. Higher priority level as tie-breaker (descending -> negated)
      3. Lighter weight as secondary tie-breaker (ascending)
      4. Parcel ID for deterministic ordering (ascending)
    """
    return (parcel.deadline, -parcel.priority, parcel.weight, parcel.parcel_id)


def _merge(
    left: List[Parcel],
    right: List[Parcel],
    comparisons: List[int],
) -> List[Parcel]:
    """Merge two sorted parcel lists while counting key comparisons."""
    merged: List[Parcel] = []
    i = 0
    j = 0
    len_left = len(left)
    len_right = len(right)

    while i < len_left and j < len_right:
        comparisons[0] += 1
        if parcel_sort_key(left[i]) <= parcel_sort_key(right[j]):
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1

    if i < len_left:
        merged.extend(left[i:])
    if j < len_right:
        merged.extend(right[j:])
    return merged


def _merge_sort_recursive(items: List[Parcel], comparisons: List[int]) -> List[Parcel]:
    """Recursive divide-and-conquer Merge Sort."""
    if len(items) <= 1:
        return list(items)

    mid = len(items) // 2
    left_sorted = _merge_sort_recursive(items[:mid], comparisons)
    right_sorted = _merge_sort_recursive(items[mid:], comparisons)
    return _merge(left_sorted, right_sorted, comparisons)


def merge_sort_parcels(parcels: List[Parcel]) -> SortingResult:
    """
    Sort parcels using Merge Sort (O(n log n) worst-case time, stable).

    Args:
        parcels: Input list of Parcel objects.

    Returns:
        SortingResult containing original list, sorted list, comparison count,
        complexity metadata, and elapsed execution time in milliseconds.
    """
    original = list(parcels)
    comparisons = [0]

    start = time.perf_counter()
    sorted_list = _merge_sort_recursive(original, comparisons)
    elapsed_ms = (time.perf_counter() - start) * 1000.0

    return SortingResult(
        algorithm_name="Merge Sort (Divide & Conquer)",
        original_parcels=original,
        sorted_parcels=sorted_list,
        execution_time_ms=elapsed_ms,
        comparisons=comparisons[0],
        time_complexity="O(n log n) Best / Average / Worst",
        space_complexity="O(n) Auxiliary",
    )
