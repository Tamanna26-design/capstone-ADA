"""
Phase 3 (Part B): Overall Delivery Route via Nearest-Neighbor TSP Approximation.

Given the Depot, a set of required delivery stops (from Phase 2 selected parcels),
and the Dijkstra shortest-path distance matrix, constructs an ordered tour that
starts at the Depot, visits every required stop once, and returns to the Depot.
"""

from __future__ import annotations

import math
from typing import Iterable, List, Set

from .graph import DeliveryGraph
from .models import RouteLeg, RoutePlan


def nearest_neighbor_tsp(
    graph: DeliveryGraph,
    depot: str,
    target_stops: Iterable[str],
) -> RoutePlan:
    """
    Approximate the Traveling Salesperson Problem (TSP) using Nearest-Neighbor heuristic.

    Algorithm:
        1. Compute Dijkstra shortest paths among {depot} U target_stops.
        2. Start at `current = depot`, mark `unvisited = target_stops - {depot}`.
        3. Repeatedly pick the closest `next_stop` in `unvisited` (tie-break by node_id
           for determinism), append a RouteLeg with the Dijkstra path, and advance.
        4. Return from the last visited stop back to `depot`.

    Time Complexity:
        - Dijkstra phase: O(k * (V + E) log V) where k = number of unique stops.
        - TSP greedy selection: O(k^2) over the k stops.
    """
    if depot not in graph.nodes:
        raise KeyError(f"Depot node {depot!r} not found in graph")

    # Preserve deterministic stop order while deduplicating and excluding depot.
    unique_stops: List[str] = []
    seen: Set[str] = {depot}
    for stop in target_stops:
        if stop not in graph.nodes:
            raise KeyError(f"Target stop {stop!r} not found in graph")
        if stop not in seen:
            seen.add(stop)
            unique_stops.append(stop)

    all_active = [depot] + unique_stops
    distance_matrix, path_matrix = graph.all_pairs_shortest_paths(all_active)

    route_sequence: List[str] = [depot]
    legs: List[RouteLeg] = []
    total_distance = 0.0

    unvisited = set(unique_stops)
    current = depot

    while unvisited:
        # Select the unvisited stop with minimum shortest-path distance from current.
        best_stop = min(
            unvisited,
            key=lambda candidate: (distance_matrix[current][candidate], candidate),
        )
        leg_dist = distance_matrix[current][best_stop]
        if math.isinf(leg_dist):
            raise ValueError(
                f"Stop {best_stop!r} is unreachable from {current!r} in the delivery graph"
            )

        legs.append(
            RouteLeg(
                from_stop=current,
                to_stop=best_stop,
                distance=leg_dist,
                shortest_path_nodes=path_matrix[current][best_stop],
            )
        )
        total_distance += leg_dist
        route_sequence.append(best_stop)
        unvisited.remove(best_stop)
        current = best_stop

    # Complete the tour by returning to the Depot (when at least one delivery stop exists).
    if unique_stops:
        return_dist = distance_matrix[current][depot]
        if math.isinf(return_dist):
            raise ValueError(
                f"Depot {depot!r} is unreachable from final stop {current!r}"
            )
        legs.append(
            RouteLeg(
                from_stop=current,
                to_stop=depot,
                distance=return_dist,
                shortest_path_nodes=path_matrix[current][depot],
            )
        )
        total_distance += return_dist
        route_sequence.append(depot)

    return RoutePlan(
        depot=depot,
        required_stops=unique_stops,
        route_sequence=route_sequence,
        legs=legs,
        total_distance=total_distance,
        distance_matrix=distance_matrix,
        path_matrix=path_matrix,
    )
