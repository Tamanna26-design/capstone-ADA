"""
End-to-End Courier Planning Pipeline & Formatted Output Trace Generator.

Integrates:
    - Phase 2: Merge Sort prioritization + 0/1 Knapsack DP packing plan
    - Phase 3: Dijkstra shortest paths + Nearest-Neighbor TSP route sequence
"""

from __future__ import annotations

import time
from typing import Sequence

from .graph import DeliveryGraph
from .knapsack import format_dp_table, solve_knapsack_dp
from .models import Parcel, PipelineResult
from .routing import nearest_neighbor_tsp
from .sorting import merge_sort_parcels


class CourierPlanningSystem:
    """
    Coordinates parcel prioritization, vehicle packing, graph shortest-path
    computation, and approximate TSP delivery route generation.
    """

    def __init__(self, graph: DeliveryGraph, depot: str = "Depot") -> None:
        if depot not in graph.nodes:
            raise KeyError(f"Depot {depot!r} is not registered in the DeliveryGraph")
        self.graph = graph
        self.depot = depot

    def plan_trip(
        self,
        parcels: Sequence[Parcel],
        capacity: int,
        sort_mode: str = "deadline_then_priority",
        keep_dp_table: bool = True,
    ) -> PipelineResult:
        """
        Execute the full courier planning pipeline for one vehicle trip.

        Steps:
            1. Sort parcels via Merge Sort.
            2. Select optimal parcel subset within `capacity` via 0/1 Knapsack DP.
            3. Extract unique delivery destinations for packed parcels.
            4. Run Dijkstra + Nearest-Neighbor TSP to order the delivery route.
        """
        t_start = time.perf_counter()

        # Phase 2A: Sorting
        t0 = time.perf_counter()
        sorted_parcels = merge_sort_parcels(parcels, mode=sort_mode)
        t_sort = (time.perf_counter() - t0) * 1000.0

        # Phase 2B: 0/1 Knapsack Dynamic Programming
        t0 = time.perf_counter()
        packing_plan = solve_knapsack_dp(
            sorted_parcels=sorted_parcels,
            capacity=capacity,
            keep_table=keep_dp_table,
        )
        t_knapsack = (time.perf_counter() - t0) * 1000.0

        # Phase 3: Graph Shortest Paths (Dijkstra) + Nearest-Neighbor TSP
        target_stops = [p.destination for p in packing_plan.selected_parcels]
        t0 = time.perf_counter()
        route_plan = nearest_neighbor_tsp(
            graph=self.graph,
            depot=self.depot,
            target_stops=target_stops,
        )
        t_routing = (time.perf_counter() - t0) * 1000.0

        t_total = (time.perf_counter() - t_start) * 1000.0

        return PipelineResult(
            packing_plan=packing_plan,
            route_plan=route_plan,
            timings_ms={
                "sort_ms": t_sort,
                "knapsack_ms": t_knapsack,
                "routing_ms": t_routing,
                "total_ms": t_total,
            },
        )


def format_pipeline_report(
    graph: DeliveryGraph,
    result: PipelineResult,
    include_dp_table: bool = True,
) -> str:
    """
    Build a detailed, human-readable trace of Phases 1, 2, and 3 for console output
    and submission evidence.
    """
    pack = result.packing_plan
    route = result.route_plan
    timings = result.timings_ms

    sections = []

    # Header
    sections.append("=" * 78)
    sections.append("INTELLIGENT COURIER PLANNING SYSTEM - EXECUTION TRACE")
    sections.append("=" * 78)

    # Phase 1 & Graph summary
    sections.append(
        f"\n[PHASE 1 & 3A] Network Summary: {graph.num_nodes} Nodes, "
        f"{graph.num_edges} Edges | Depot: {route.depot} | Vehicle Capacity: {pack.capacity} kg"
    )
    sections.append("Weighted Adjacency List:")
    sections.append(graph.format_adjacency_list())

    # Phase 2A: Sorted parcels
    sections.append("\n" + "-" * 78)
    sections.append("[PHASE 2A] Prioritized Parcels (Merge Sort: Earliest Deadline, Highest Priority)")
    sections.append("-" * 78)
    sections.append(
        f"{'ID':<6} {'Dest':<8} {'Weight':>6} {'Priority':>8} {'Deadline':>9} {'Value':>6}  {'Description'}"
    )
    for p in pack.sorted_parcels:
        sections.append(
            f"{p.parcel_id:<6} {p.destination:<8} {p.weight:>4}kg {p.priority:>8} "
            f"{p.deadline:>7.1f}h {p.value:>6}  {p.description}"
        )

    # Phase 2B: DP Table & Packing Plan
    sections.append("\n" + "-" * 78)
    sections.append("[PHASE 2B] Optimal Packing Plan (0/1 Knapsack Dynamic Programming)")
    sections.append("-" * 78)
    if include_dp_table and pack.dp_table:
        sections.append("DP Table dp[item][capacity] (sampled/full):")
        sections.append(format_dp_table(pack))
        sections.append("")

    sections.append(
        f"Selected Parcels ({len(pack.selected_parcels)}/{len(pack.sorted_parcels)}): "
        + ", ".join(f"{p.parcel_id}->{p.destination}" for p in pack.selected_parcels)
    )
    sections.append(
        f"Total Weight Packed: {pack.total_weight} / {pack.capacity} kg "
        f"({pack.utilization_percent:.1f}% capacity used)"
    )
    sections.append(f"Total Delivery Value Achieved: {pack.total_value}")
    if pack.excluded_parcels:
        sections.append(
            "Deferred to Next Trip: "
            + ", ".join(f"{p.parcel_id} ({p.weight}kg, val={p.value})" for p in pack.excluded_parcels)
        )

    # Phase 3: Shortest-path matrix & TSP Route
    sections.append("\n" + "-" * 78)
    sections.append("[PHASE 3] Shortest Paths (Dijkstra) & Delivery Route (Nearest-Neighbor TSP)")
    sections.append("-" * 78)
    active_stops = [route.depot] + route.required_stops
    sections.append("Dijkstra All-Pairs Shortest-Path Distance Matrix (km):")
    header = f"{'From \\ To':<10} " + " ".join(f"{s:>8}" for s in active_stops)
    sections.append(header)
    for src in active_stops:
        row_vals = " ".join(f"{route.distance_matrix[src][dst]:>8.2f}" for dst in active_stops)
        sections.append(f"{src:<10} {row_vals}")

    sections.append("\nOrdered Delivery Route Sequence:")
    sections.append("  " + " -> ".join(route.route_sequence))
    sections.append("\nLeg-by-Leg Shortest Road Paths:")
    for idx, leg in enumerate(route.legs, start=1):
        hop_str = " -> ".join(leg.shortest_path_nodes)
        sections.append(
            f"  Leg {idx}: {leg.from_stop} to {leg.to_stop} | "
            f"Distance = {leg.distance:.2f} km | Path: {hop_str}"
        )
    sections.append(f"\nTotal Tour Distance: {route.total_distance:.2f} km")

    # Timings
    sections.append("\n" + "-" * 78)
    sections.append("[TIMINGS] Single-Run Execution Breakdown")
    sections.append("-" * 78)
    sections.append(
        f"Merge Sort: {timings['sort_ms']:.4f} ms | "
        f"0/1 Knapsack DP: {timings['knapsack_ms']:.4f} ms | "
        f"Dijkstra + TSP: {timings['routing_ms']:.4f} ms | "
        f"Total: {timings['total_ms']:.4f} ms"
    )
    sections.append("=" * 78)

    return "\n".join(sections)
