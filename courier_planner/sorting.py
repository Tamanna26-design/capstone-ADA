"""
Phase 2 (Part A): Package Prioritization via Merge Sort (with Quick Sort for comparison).

Why Merge Sort?
- Guaranteed O(n log n) time complexity in best, average, and worst cases.
- Stable sorting algorithm: when two parcels share the same primary deadline or
  priority, their relative order from secondary criteria is preserved deterministically.
"""

from __future__ import annotations

from typing import Callable, List, Sequence, Tuple

from .models import Parcel


SortKeyFn = Callable[[Parcel], Tuple]


def get_sort_key(mode: str = "deadline_then_priority") -> SortKeyFn:
    """
    Return a deterministic comparison key function for parcels.

    Modes:
        - "deadline_then_priority": Earliest deadline first, then highest priority,
          then highest value, then parcel_id.
        - "priority_then_deadline": Highest priority first, then earliest deadline,
          then highest value, then parcel_id.
    """
    if mode == "deadline_then_priority":
        return lambda p: (p.deadline, -p.priority, -p.value, p.parcel_id)
    if mode == "priority_then_deadline":
        return lambda p: (-p.priority, p.deadline, -p.value, p.parcel_id)
    raise ValueError(f"Unsupported sort mode: {mode!r}")


def merge_sort_parcels(
    parcels: Sequence[Parcel],
    mode: str = "deadline_then_priority",
) -> List[Parcel]:
    """
    Sort parcels using top-down recursive Merge Sort.

    Time Complexity:  O(n log n) in all cases (best, average, worst).
    Space Complexity: O(n) auxiliary space for merging sublists.
    Stability:        Stable (left element wins on tie).
    """
    items = list(parcels)
    if len(items) <= 1:
        return items

    key_fn = get_sort_key(mode)
    return _merge_sort_recursive(items, key_fn)


def _merge_sort_recursive(items: List[Parcel], key_fn: SortKeyFn) -> List[Parcel]:
    if len(items) <= 1:
        return items

    mid = len(items) // 2
    left_sorted = _merge_sort_recursive(items[:mid], key_fn)
    right_sorted = _merge_sort_recursive(items[mid:], key_fn)
    return _merge(left_sorted, right_sorted, key_fn)


def _merge(
    left: List[Parcel],
    right: List[Parcel],
    key_fn: SortKeyFn,
) -> List[Parcel]:
    merged: List[Parcel] = []
    i = 0
    j = 0

    while i < len(left) and j < len(right):
        # Use <= so ties preserve left-before-right order (stability).
        if key_fn(left[i]) <= key_fn(right[j]):
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1

    if i < len(left):
        merged.extend(left[i:])
    if j < len(right):
        merged.extend(right[j:])

    return merged


def quick_sort_parcels(
    parcels: Sequence[Parcel],
    mode: str = "deadline_then_priority",
) -> List[Parcel]:
    """
    Sort parcels using 3-way Quick Sort (included for Phase 4 algorithm comparison).

    Time Complexity:  O(n log n) expected, O(n^2) worst case (mitigated by middle pivot).
    Space Complexity: O(n) in this functional variant.
    """
    items = list(parcels)
    if len(items) <= 1:
        return items

    key_fn = get_sort_key(mode)
    return _quick_sort_recursive(items, key_fn)


def _quick_sort_recursive(items: List[Parcel], key_fn: SortKeyFn) -> List[Parcel]:
    if len(items) <= 1:
        return items

    pivot_key = key_fn(items[len(items) // 2])
    less: List[Parcel] = []
    equal: List[Parcel] = []
    greater: List[Parcel] = []

    for parcel in items:
        k = key_fn(parcel)
        if k < pivot_key:
            less.append(parcel)
        elif k > pivot_key:
            greater.append(parcel)
        else:
            equal.append(parcel)

    return _quick_sort_recursive(less, key_fn) + equal + _quick_sort_recursive(greater, key_fn)
