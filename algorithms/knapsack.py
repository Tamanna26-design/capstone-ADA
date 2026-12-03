"""Phase 2B: Vehicle Loading Optimization using 0/1 Knapsack Dynamic Programming."""
from __future__ import annotations

import math
import time
from typing import Any, Dict, List

from modules.models import KnapsackResult, Parcel

OBJECTIVE_LABELS = {
    "priority_then_value": "Maximize Priority (Value tie-breaker)",
    "value_then_priority": "Maximize Declared Value (Priority tie-breaker)",
    "weighted_score": "Combined Score (Priority x 1000 + Value)",
}


def _parcel_objective_tuple(parcel: Parcel, objective: str) -> tuple[float, float]:
    """Return primary and secondary maximization scores for a parcel."""
    if objective == "value_then_priority":
        return (float(parcel.value), float(parcel.priority))
    if objective == "weighted_score":
        score = parcel.priority * 1000.0 + parcel.value
        return (score, float(parcel.priority))
    # Default: priority_then_value
    return (float(parcel.priority), float(parcel.value))


def solve_knapsack_dp(
    parcels: List[Parcel],
    capacity: float,
    scale: int = 10,
    objective: str = "priority_then_value",
    build_full_table: bool = True,
) -> KnapsackResult:
    """
    Solve the 0/1 Knapsack problem using bottom-up Dynamic Programming.

    Weights are discretized to integer units using `scale` (default 10 = 0.1 kg).
    To guarantee that floating-point parcel weights NEVER exceed `capacity`,
    item weights are rounded up (`ceil`) and capacity is rounded down (`floor`).

    Args:
        parcels: Candidate parcels (typically already prioritized).
        capacity: Maximum vehicle weight capacity in kg.
        scale: Discretization factor (10 = 0.1 kg units).
        objective: 'priority_then_value', 'value_then_priority', or 'weighted_score'.
        build_full_table: Retain the full 2D DP table for visualization/backtracking.

    Returns:
        KnapsackResult with selected/rejected parcels, totals, DP table,
        backtracking steps, and execution time in ms.
    """
    if capacity < 0:
        raise ValueError("Vehicle capacity cannot be negative.")
    if scale <= 0:
        raise ValueError("Weight discretization scale must be positive.")
    if objective not in OBJECTIVE_LABELS:
        raise ValueError(f"Unsupported knapsack objective: {objective}")

    start = time.perf_counter()

    n = len(parcels)
    cap_units = int(math.floor(capacity * scale + 1e-9))

    if n == 0 or cap_units == 0:
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return KnapsackResult(
            selected_parcels=[],
            rejected_parcels=list(parcels),
            total_weight=0.0,
            total_priority=0,
            total_value=0.0,
            capacity=capacity,
            scale=scale,
            objective=objective,
            dp_table=[[0.0] * (cap_units + 1)],
            backtrack_steps=[],
            execution_time_ms=elapsed_ms,
        )

    weights: List[int] = []
    primary_vals: List[float] = []
    secondary_vals: List[float] = []

    for parcel in parcels:
        if parcel.weight < 0:
            raise ValueError(f"Parcel {parcel.parcel_id} has negative weight: {parcel.weight}")
        if parcel.priority < 0 or parcel.value < 0:
            raise ValueError(f"Parcel {parcel.parcel_id} cannot have negative priority or value.")
        w_unit = int(math.ceil(parcel.weight * scale - 1e-9))
        weights.append(w_unit)
        p_score, s_score = _parcel_objective_tuple(parcel, objective)
        primary_vals.append(p_score)
        secondary_vals.append(s_score)

    # 2D DP tables storing primary and secondary scores separately for O(n * W) memory
    # without copying index tuples inside the inner loop.
    dp_primary: List[List[float]] = [[0.0] * (cap_units + 1) for _ in range(n + 1)]
    dp_secondary: List[List[float]] = [[0.0] * (cap_units + 1) for _ in range(n + 1)]
    keep: List[bytearray] = [bytearray(cap_units + 1) for _ in range(n + 1)]

    for i in range(1, n + 1):
        w_i = weights[i - 1]
        p_i = primary_vals[i - 1]
        s_i = secondary_vals[i - 1]
        prev_p = dp_primary[i - 1]
        prev_s = dp_secondary[i - 1]
        curr_p = dp_primary[i]
        curr_s = dp_secondary[i]
        keep_row = keep[i]

        # Copy states where item i cannot fit
        limit = min(w_i, cap_units + 1)
        if limit > 0:
            curr_p[:limit] = prev_p[:limit]
            curr_s[:limit] = prev_s[:limit]

        for c in range(w_i, cap_units + 1):
            cand_p = prev_p[c - w_i] + p_i
            cand_s = prev_s[c - w_i] + s_i
            best_p = prev_p[c]
            best_s = prev_s[c]

            if cand_p > best_p or (cand_p == best_p and cand_s > best_s):
                curr_p[c] = cand_p
                curr_s[c] = cand_s
                keep_row[c] = 1
            else:
                curr_p[c] = best_p
                curr_s[c] = best_s

    # Backtrack from dp[n][cap_units] to identify selected items and trace decisions
    selected_indices: set[int] = set()
    backtrack_steps: List[Dict[str, Any]] = []
    c = cap_units

    for i in range(n, 0, -1):
        parcel = parcels[i - 1]
        w_i = weights[i - 1]
        taken = bool(keep[i][c])
        decision = "Selected" if taken else "Rejected"
        backtrack_steps.append(
            {
                "step": n - i + 1,
                "row_index": i,
                "parcel_id": parcel.parcel_id,
                "parcel_name": parcel.parcel_name,
                "weight_kg": parcel.weight,
                "weight_units": w_i,
                "priority": parcel.priority,
                "value": parcel.value,
                "capacity_before_kg": round(c / scale, 2),
                "dp_with_item": dp_primary[i][c],
                "dp_without_item": dp_primary[i - 1][c],
                "decision": decision,
                "capacity_after_kg": round((c - w_i) / scale, 2) if taken else round(c / scale, 2),
            }
        )
        if taken:
            selected_indices.add(i - 1)
            c -= w_i

    backtrack_steps.reverse()

    selected = [p for idx, p in enumerate(parcels) if idx in selected_indices]
    rejected = [p for idx, p in enumerate(parcels) if idx not in selected_indices]

    total_weight = round(sum(p.weight for p in selected), 4)
    total_priority = sum(p.priority for p in selected)
    total_value = round(sum(p.value for p in selected), 2)

    elapsed_ms = (time.perf_counter() - start) * 1000.0

    return KnapsackResult(
        selected_parcels=selected,
        rejected_parcels=rejected,
        total_weight=total_weight,
        total_priority=total_priority,
        total_value=total_value,
        capacity=capacity,
        scale=scale,
        objective=objective,
        dp_table=dp_primary if build_full_table else [],
        backtrack_steps=backtrack_steps,
        execution_time_ms=elapsed_ms,
    )
