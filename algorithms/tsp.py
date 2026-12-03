"""Phase 3C: Nearest Neighbor TSP Approximation Algorithm."""
from __future__ import annotations

import time
from typing import Dict, List

from algorithms.dijkstra import dijkstra_shortest_paths
from modules.models import RouteSegment, TSPResult


def nearest_neighbor_tsp(
    graph: Dict[str, Dict[str, float]],
    depot: str,
    destinations: List[str],
    return_to_depot: bool = True,
) -> TSPResult:
    """
    Generate an approximate Travelling Salesperson tour using the Nearest Neighbor
    greedy heuristic over shortest-path distances computed by Dijkstra.

    Note: Nearest Neighbor is a heuristic approximation (O(V^2) after distance
    computation) and does NOT guarantee the globally optimal minimum-distance tour.

    Args:
        graph: Weighted adjacency dictionary of delivery locations.
        depot: Starting and ending depot vertex name.
        destinations: Unique delivery destinations required by selected parcels.
        return_to_depot: Whether the vehicle returns to `depot` after the last stop.

    Returns:
        TSPResult containing ordered visit sequence, detailed segments, and total distance.
    """
    if depot not in graph:
        raise ValueError(f"Depot '{depot}' is not present in the delivery graph.")

    t_start = time.perf_counter()

    # Deduplicate destinations while validating existence in graph
    unvisited: set[str] = set()
    for dest in destinations:
        if dest not in graph:
            raise ValueError(f"Destination '{dest}' is missing from delivery locations.")
        if dest != depot:
            unvisited.add(dest)

    visit_order: List[str] = [depot]
    segments: List[RouteSegment] = []
    total_distance = 0.0
    current = depot
    step_num = 0

    while unvisited:
        dijkstra_res = dijkstra_shortest_paths(graph, current, record_steps=False)
        reachable = [node for node in unvisited if dijkstra_res.distances[node] < float("inf")]
        if not reachable:
            unreachable = ", ".join(sorted(unvisited))
            raise ValueError(
                f"Cannot reach destination(s) [{unreachable}] from '{current}'. "
                "Check that the graph is connected."
            )

        # Pick nearest unvisited location (tie-break alphabetically for determinism)
        next_stop = min(reachable, key=lambda node: (dijkstra_res.distances[node], node))
        leg_dist = dijkstra_res.distances[next_stop]
        via_path = dijkstra_res.paths[next_stop]

        step_num += 1
        total_distance += leg_dist
        segments.append(
            RouteSegment(
                step=step_num,
                from_node=current,
                to_node=next_stop,
                distance=round(leg_dist, 4),
                cumulative_distance=round(total_distance, 4),
                via_path=via_path,
            )
        )
        visit_order.append(next_stop)
        unvisited.remove(next_stop)
        current = next_stop

    returned = False
    if return_to_depot and current != depot:
        dijkstra_res = dijkstra_shortest_paths(graph, current, record_steps=False)
        back_dist = dijkstra_res.distances[depot]
        if back_dist == float("inf"):
            raise ValueError(f"No return path exists from '{current}' back to depot '{depot}'.")
        step_num += 1
        total_distance += back_dist
        segments.append(
            RouteSegment(
                step=step_num,
                from_node=current,
                to_node=depot,
                distance=round(back_dist, 4),
                cumulative_distance=round(total_distance, 4),
                via_path=dijkstra_res.paths[depot],
            )
        )
        visit_order.append(depot)
        returned = True

    elapsed_ms = (time.perf_counter() - t_start) * 1000.0

    return TSPResult(
        depot=depot,
        visit_order=visit_order,
        segments=segments,
        total_distance=round(total_distance, 4),
        returned_to_depot=returned,
        execution_time_ms=elapsed_ms,
    )
