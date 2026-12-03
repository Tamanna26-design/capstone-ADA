"""Phase 3A: Weighted Graph Construction from 2D Delivery Coordinates."""
from __future__ import annotations

import math
import time
from typing import Dict, List, Tuple

from modules.models import DeliveryLocation


def euclidean_distance(loc_a: DeliveryLocation, loc_b: DeliveryLocation) -> float:
    """Compute Euclidean distance between two 2D coordinate points."""
    return math.hypot(loc_a.x - loc_b.x, loc_a.y - loc_b.y)


def _ensure_connected_components(
    graph: Dict[str, Dict[str, float]],
    loc_map: Dict[str, DeliveryLocation],
) -> None:
    """
    If a sparse graph has multiple connected components, add minimum-weight
    Euclidean bridge edges until the entire graph forms one connected component.
    """
    nodes = list(graph.keys())
    if len(nodes) <= 1:
        return

    def get_components() -> List[set[str]]:
        visited: set[str] = set()
        comps: List[set[str]] = []
        for start in nodes:
            if start in visited:
                continue
            comp: set[str] = set()
            stack = [start]
            visited.add(start)
            while stack:
                curr = stack.pop()
                comp.add(curr)
                for nbr in graph[curr]:
                    if nbr not in visited:
                        visited.add(nbr)
                        stack.append(nbr)
            comps.append(comp)
        return comps

    while True:
        components = get_components()
        if len(components) <= 1:
            break

        best_pair: Tuple[float, str, str] | None = None
        comp0 = components[0]
        others = [node for comp in components[1:] for node in comp]

        for u in comp0:
            for v in others:
                dist = euclidean_distance(loc_map[u], loc_map[v])
                if best_pair is None or dist < best_pair[0]:
                    best_pair = (dist, u, v)

        if best_pair is not None:
            dist, u, v = best_pair
            graph[u][v] = dist
            graph[v][u] = dist


def build_graph(
    locations: List[DeliveryLocation],
    mode: str = "knn",
    k: int = 4,
) -> Tuple[Dict[str, Dict[str, float]], float]:
    """
    Construct an undirected weighted adjacency dictionary from delivery coordinates.

    Args:
        locations: List of DeliveryLocation objects.
        mode: 'complete' for all-pairs graph, or 'knn' for k-nearest neighbor
              connected graph (ensures multi-hop shortest paths exist for Dijkstra).
        k: Number of nearest neighbors per vertex when mode == 'knn'.

    Returns:
        Tuple of (adjacency_dict, execution_time_ms).
    """
    if mode not in ("complete", "knn"):
        raise ValueError(f"Unsupported graph mode: {mode}. Expected 'complete' or 'knn'.")
    if k < 1:
        raise ValueError("k must be at least 1.")

    start = time.perf_counter()

    loc_map = {loc.location_name: loc for loc in locations}
    graph: Dict[str, Dict[str, float]] = {loc.location_name: {} for loc in locations}

    n = len(locations)
    if mode == "complete" or n <= k + 1:
        for i in range(n):
            loc_a = locations[i]
            for j in range(i + 1, n):
                loc_b = locations[j]
                dist = euclidean_distance(loc_a, loc_b)
                graph[loc_a.location_name][loc_b.location_name] = dist
                graph[loc_b.location_name][loc_a.location_name] = dist
    else:
        for i, loc_a in enumerate(locations):
            neighbors: List[Tuple[float, str]] = []
            for j, loc_b in enumerate(locations):
                if i == j:
                    continue
                neighbors.append((euclidean_distance(loc_a, loc_b), loc_b.location_name))
            neighbors.sort(key=lambda item: (item[0], item[1]))
            for dist, nbr_name in neighbors[:k]:
                graph[loc_a.location_name][nbr_name] = dist
                graph[nbr_name][loc_a.location_name] = dist

        _ensure_connected_components(graph, loc_map)

    elapsed_ms = (time.perf_counter() - start) * 1000.0
    return graph, elapsed_ms


def graph_statistics(graph: Dict[str, Dict[str, float]]) -> Dict[str, float | int]:
    """Compute structural metrics (V, E, avg degree, density) for a graph."""
    v = len(graph)
    directed_edges = sum(len(adj) for adj in graph.values())
    e = directed_edges // 2
    avg_degree = (directed_edges / v) if v > 0 else 0.0
    max_edges = (v * (v - 1)) // 2
    density = (e / max_edges) if max_edges > 0 else 0.0
    return {
        "vertices": v,
        "edges": e,
        "avg_degree": round(avg_degree, 2),
        "density": round(density, 4),
    }
