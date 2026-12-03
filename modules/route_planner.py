"""End-to-end 5-stage planning pipeline orchestrator for CourierIQ."""
from __future__ import annotations

from typing import List

from algorithms.dijkstra import dijkstra_shortest_paths
from algorithms.graph import build_graph
from algorithms.knapsack import solve_knapsack_dp
from algorithms.sorting import merge_sort_parcels
from algorithms.tsp import nearest_neighbor_tsp
from config import WEIGHT_SCALE
from modules.models import DeliveryLocation, DeliveryPlan, Parcel, Vehicle


def run_full_planning_pipeline(
    parcels: List[Parcel],
    locations: List[DeliveryLocation],
    vehicle_id: str,
    max_capacity: float,
    starting_depot: str,
    knapsack_objective: str = "priority_then_value",
    graph_mode: str = "knn",
    knn_k: int = 4,
    return_to_depot: bool = True,
    scale: int = WEIGHT_SCALE,
) -> DeliveryPlan:
    """
    Execute the complete CourierIQ 5-stage algorithmic workflow:
      1. Merge Sort prioritization
      2. 0/1 Knapsack Dynamic Programming selection
      3. Weighted Euclidean Graph construction
      4. Dijkstra single-source shortest paths from depot
      5. Nearest Neighbor TSP delivery tour approximation
    """
    if not parcels:
        raise ValueError("Cannot generate a plan with zero parcels. Add or import parcels first.")
    if len(locations) < 2:
        raise ValueError("At least 2 delivery locations (including the depot) are required.")
    if max_capacity <= 0:
        raise ValueError("Vehicle maximum weight capacity must be greater than 0 kg.")

    loc_names = {loc.location_name for loc in locations}
    if starting_depot not in loc_names:
        raise ValueError(
            f"Starting depot '{starting_depot}' is not in the delivery locations list."
        )

    missing_destinations = sorted({p.destination for p in parcels if p.destination not in loc_names})
    if missing_destinations:
        raise ValueError(
            "Some parcels target unknown locations: " + ", ".join(missing_destinations)
        )

    # Phase 2A: Sort parcels (Earliest Deadline -> Higher Priority -> Lighter Weight)
    sorting_res = merge_sort_parcels(parcels)

    # Phase 2B: Select optimal subset within vehicle capacity
    knapsack_res = solve_knapsack_dp(
        sorting_res.sorted_parcels,
        capacity=max_capacity,
        scale=scale,
        objective=knapsack_objective,
        build_full_table=True,
    )

    selected_ids = {p.parcel_id for p in knapsack_res.selected_parcels}
    for p in sorting_res.sorted_parcels:
        p.status = "Selected" if p.parcel_id in selected_ids else "Rejected"

    # Phase 3A: Construct weighted graph
    graph, graph_time_ms = build_graph(locations, mode=graph_mode, k=knn_k)

    # Phase 3B: Dijkstra shortest paths from depot
    dijkstra_res = dijkstra_shortest_paths(graph, starting_depot, record_steps=True)

    # Phase 3C: Nearest Neighbor TSP across unique destinations of selected parcels
    target_destinations = sorted(
        {p.destination for p in knapsack_res.selected_parcels if p.destination != starting_depot}
    )
    tsp_res = nearest_neighbor_tsp(
        graph,
        depot=starting_depot,
        destinations=target_destinations,
        return_to_depot=return_to_depot,
    )

    vehicle = Vehicle(
        vehicle_id=vehicle_id,
        max_capacity=round(max_capacity, 2),
        current_load=round(knapsack_res.total_weight, 2),
        starting_depot=starting_depot,
    )

    total_ms = (
        sorting_res.execution_time_ms
        + knapsack_res.execution_time_ms
        + graph_time_ms
        + dijkstra_res.execution_time_ms
        + tsp_res.execution_time_ms
    )

    return DeliveryPlan(
        vehicle=vehicle,
        sorting=sorting_res,
        knapsack=knapsack_res,
        graph=graph,
        graph_mode=graph_mode,
        graph_time_ms=graph_time_ms,
        dijkstra=dijkstra_res,
        tsp=tsp_res,
        total_execution_time_ms=total_ms,
        target_destinations=target_destinations,
    )
