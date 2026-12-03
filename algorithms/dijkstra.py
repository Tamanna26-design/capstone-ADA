"""Phase 3B: Dijkstra's Single-Source Shortest-Path Algorithm (from scratch)."""
from __future__ import annotations

import heapq
import time
from typing import Any, Dict, List, Optional, Tuple

from modules.models import DijkstraResult


def dijkstra_shortest_paths(
    graph: Dict[str, Dict[str, float]],
    start_node: str,
    record_steps: bool = True,
) -> DijkstraResult:
    """
    Compute shortest paths from `start_node` to all reachable vertices using
    Dijkstra's Algorithm backed by a binary min-heap (heapq).

    Time Complexity: O((V + E) log V)
    Space Complexity: O(V)

    Args:
        graph: Weighted adjacency dict {u: {v: weight}}. Non-negative weights required.
        start_node: Starting depot vertex name.
        record_steps: Whether to log vertex settlement steps for UI explanation.

    Returns:
        DijkstraResult with distances, reconstructed paths, predecessors, steps, and runtime.
    """
    if start_node not in graph:
        raise ValueError(f"Starting depot '{start_node}' does not exist in the delivery graph.")

    t_start = time.perf_counter()

    distances: Dict[str, float] = {node: float("inf") for node in graph}
    previous: Dict[str, Optional[str]] = {node: None for node in graph}
    visited: set[str] = set()
    steps: List[Dict[str, Any]] = []

    distances[start_node] = 0.0
    heap: List[Tuple[float, str]] = [(0.0, start_node)]
    step_counter = 0

    while heap:
        curr_dist, current = heapq.heappop(heap)
        if current in visited:
            continue
        visited.add(current)

        relaxed: List[str] = []
        for neighbor, weight in graph[current].items():
            if weight < 0:
                raise ValueError(
                    f"Negative edge weight ({weight}) detected between '{current}' and '{neighbor}'. "
                    "Dijkstra requires non-negative weights."
                )
            if neighbor in visited:
                continue

            candidate_dist = curr_dist + weight
            if candidate_dist < distances[neighbor]:
                distances[neighbor] = candidate_dist
                previous[neighbor] = current
                heapq.heappush(heap, (candidate_dist, neighbor))
                relaxed.append(f"{neighbor} ({candidate_dist:.2f})")

        if record_steps:
            step_counter += 1
            steps.append(
                {
                    "step": step_counter,
                    "settled_vertex": current,
                    "distance_from_depot": round(curr_dist, 4),
                    "relaxed_neighbors": ", ".join(relaxed) if relaxed else "None",
                }
            )

    # Reconstruct shortest paths from predecessor links
    paths: Dict[str, List[str]] = {}
    for target in graph:
        if distances[target] == float("inf"):
            paths[target] = []
            continue
        path: List[str] = []
        cursor: Optional[str] = target
        while cursor is not None:
            path.append(cursor)
            cursor = previous[cursor]
        path.reverse()
        paths[target] = path

    elapsed_ms = (time.perf_counter() - t_start) * 1000.0

    return DijkstraResult(
        start_node=start_node,
        distances=distances,
        paths=paths,
        previous=previous,
        steps=steps,
        execution_time_ms=elapsed_ms,
    )


def compute_distance_matrix(
    graph: Dict[str, Dict[str, float]],
    nodes: List[str],
) -> Tuple[Dict[str, Dict[str, float]], Dict[str, Dict[str, List[str]]]]:
    """
    Run Dijkstra from each node in `nodes` to obtain shortest-path distances
    and actual multi-hop paths between every pair in `nodes`.
    """
    dist_matrix: Dict[str, Dict[str, float]] = {}
    path_matrix: Dict[str, Dict[str, List[str]]] = {}

    for node in nodes:
        res = dijkstra_shortest_paths(graph, node, record_steps=False)
        dist_matrix[node] = res.distances
        path_matrix[node] = res.paths

    return dist_matrix, path_matrix
