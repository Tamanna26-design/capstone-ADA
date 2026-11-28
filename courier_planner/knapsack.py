"""
Phase 2 (Part B): Optimal Box Filling via 0/1 Knapsack Dynamic Programming.

Given a prioritized list of parcels (each with integer weight and value) and a
single-trip vehicle capacity W, determines the subset of parcels that maximizes
total delivery value without exceeding W.
"""

from __future__ import annotations

from typing import List, Sequence

from .models import PackingPlan, Parcel


def solve_knapsack_dp(
    sorted_parcels: Sequence[Parcel],
    capacity: int,
    keep_table: bool = True,
) -> PackingPlan:
    """
    Solve the 0/1 Knapsack problem using bottom-up Dynamic Programming.

    State Definition:
        dp[i][w] = maximum total value achievable using a subset of the first `i`
                   parcels with total weight <= `w`.

    Recurrence:
        - If parcel[i-1].weight > w:
              dp[i][w] = dp[i - 1][w]
        - Else:
              dp[i][w] = max(dp[i - 1][w],
                             dp[i - 1][w - weight_i] + value_i)

    Time Complexity:  O(n * W) where n = len(sorted_parcels), W = capacity.
    Space Complexity: O(n * W) when retaining the full DP table for backtracking
                      and Phase 2 evidence output.
    """
    if capacity < 0:
        raise ValueError(f"Vehicle capacity must be non-negative, got {capacity}")

    parcels = list(sorted_parcels)
    n = len(parcels)

    # Build (n + 1) x (capacity + 1) DP table initialized to 0.
    dp: List[List[int]] = [[0] * (capacity + 1) for _ in range(n + 1)]

    for i in range(1, n + 1):
        parcel = parcels[i - 1]
        w_i = parcel.weight
        v_i = parcel.value
        prev_row = dp[i - 1]
        curr_row = dp[i]

        for w in range(capacity + 1):
            if w_i > w:
                curr_row[w] = prev_row[w]
            else:
                include_val = prev_row[w - w_i] + v_i
                exclude_val = prev_row[w]
                curr_row[w] = include_val if include_val > exclude_val else exclude_val

    # Backtrack from dp[n][capacity] to identify the exact selected parcels.
    selected_indices = set()
    w = capacity
    for i in range(n, 0, -1):
        if dp[i][w] != dp[i - 1][w]:
            selected_indices.add(i - 1)
            w -= parcels[i - 1].weight

    # Preserve sorted priority order in both selected and excluded lists.
    selected: List[Parcel] = []
    excluded: List[Parcel] = []
    for idx, parcel in enumerate(parcels):
        if idx in selected_indices:
            selected.append(parcel)
        else:
            excluded.append(parcel)

    total_weight = sum(p.weight for p in selected)
    total_value = dp[n][capacity]

    return PackingPlan(
        capacity=capacity,
        sorted_parcels=parcels,
        selected_parcels=selected,
        excluded_parcels=excluded,
        total_weight=total_weight,
        total_value=total_value,
        dp_table=dp if keep_table else [],
    )


def format_dp_table(
    plan: PackingPlan,
    max_cols: int = 21,
) -> str:
    """
    Render the 0/1 Knapsack DP table as an aligned text grid for Phase 2 evidence.

    If `capacity + 1` exceeds `max_cols`, samples evenly spaced capacity columns
    including 0 and `capacity` so the table remains readable in terminal/reports.
    """
    dp = plan.dp_table
    if not dp:
        return "(DP table not retained)"

    num_cols = plan.capacity + 1
    if num_cols <= max_cols:
        cols = list(range(num_cols))
    else:
        step = max(1, plan.capacity // (max_cols - 1))
        cols = list(range(0, plan.capacity, step))
        if cols[-1] != plan.capacity:
            cols.append(plan.capacity)

    header_cells = ["Item \\ Cap"] + [f"w={c}" for c in cols]
    col_width = max(5, max(len(h) for h in header_cells))
    row_label_width = 16

    lines = []
    header = f"{header_cells[0]:<{row_label_width}} | " + " ".join(
        f"{h:>{col_width}}" for h in header_cells[1:]
    )
    lines.append(header)
    lines.append("-" * len(header))

    for i, row in enumerate(dp):
        if i == 0:
            label = "0 (none)"
        else:
            p = plan.sorted_parcels[i - 1]
            label = f"{p.parcel_id} (w={p.weight},v={p.value})"
        vals = " ".join(f"{row[c]:>{col_width}}" for c in cols)
        lines.append(f"{label:<{row_label_width}} | {vals}")

    return "\n".join(lines)
