"""
Phase 3 (Part A): Customer Graph Representation and Dijkstra's Shortest-Path Algorithm.

Models the delivery network as a weighted adjacency-list graph and computes
exact single-source and multi-stop shortest paths using a min-heap priority queue.
"""

from __future__ import annotations

import heapq
import math
from typing import Dict, Iterable, List, Optional, Tuple

from .models import DeliveryPoint


class DeliveryGraph:
    """
    Weighted graph representing delivery points (nodes) and road connections (edges).

    Internally stored as an adjacency list:
        adj[u] -> List[(v, weight)]
    """

    def __init__(self) -> None:
        self.nodes: Dict[str, DeliveryPoint] = {}
        self.adj: Dict[str, List[Tuple[str, float]]] = {}
        self._edge_count: int = 0

    def add_node(self, point: DeliveryPoint) -> None:
        """Register a delivery point (Depot or Customer) in the graph."""
        self.nodes[point.node_id] = point
        self.adj.setdefault(point.node_id, [])

    def add_edge(
        self,
        u: str,
        v: str,
        weight: float,
        bidirectional: bool = True,
    ) -> None:
        """
        Add a weighted edge between nodes `u` and `v`.

        Args:
            u: Source node ID.
            v: Destination node ID.
            weight: Non-negative travel cost (distance in km or travel time).
            bidirectional: If True, adds both (u -> v) and (v -> u).
        """
        if weight < 0:
            raise ValueError(f"Dijkstra requires non-negative edge weights, got {weight}")
        if u not in self.nodes or v not in self.nodes:
            raise KeyError(f"Both nodes {u!r} and {v!r} must be added before adding an edge")

        self.adj[u].append((v, float(weight)))
        self._edge_count += 1
        if bidirectional:
            self.adj[v].append((u, float(weight)))

    @property
    def num_nodes(self) -> int:
        return len(self.nodes)

    @property
    def num_edges(self) -> int:
        """Number of logical edges added to the graph."""
        return self._edge_count

    def dijkstra(self, source: str) -> Tuple[Dict[str, float], Dict[str, Optional[str]]]:
        """
        Compute shortest paths from `source` to all reachable nodes via Dijkstra's Algorithm.

        Uses a binary min-heap (`heapq`) priority queue for O((V + E) log V) time
        complexity and O(V) auxiliary space for distance & predecessor maps.

        Returns:
            distances: Mapping node_id -> minimum distance from `source` (math.inf if unreachable).
            predecessors: Mapping node_id -> previous node on shortest path (None for source/unreachable).
        """
        if source not in self.nodes:
            raise KeyError(f"Source node {source!r} is not in the graph")

        distances: Dict[str, float] = {node_id: math.inf for node_id in self.nodes}
        predecessors: Dict[str, Optional[str]] = {node_id: None for node_id in self.nodes}
        distances[source] = 0.0

        # Heap entries: (current_distance, node_id)
        min_heap: List[Tuple[float, str]] = [(0.0, source)]
        visited = set()

        while min_heap:
            curr_dist, u = heapq.heappop(min_heap)
            if u in visited:
                continue
            visited.add(u)

            # Skip stale priority queue entries.
            if curr_dist > distances[u]:
                continue

            for neighbor, edge_weight in self.adj[u]:
                if neighbor in visited:
                    continue
                candidate_dist = curr_dist + edge_weight
                if candidate_dist < distances[neighbor]:
                    distances[neighbor] = candidate_dist
                    predecessors[neighbor] = u
                    heapq.heappush(min_heap, (candidate_dist, neighbor))

        return distances, predecessors

    @staticmethod
    def reconstruct_path(
        predecessors: Dict[str, Optional[str]],
        source: str,
        target: str,
    ) -> List[str]:
        """
        Reconstruct the shortest node sequence from `source` to `target`.

        Returns an empty list if `target` is unreachable from `source`.
        """
        if source == target:
            return [source]
        if predecessors.get(target) is None:
            return []

        path: List[str] = []
        curr: Optional[str] = target
        while curr is not None:
            path.append(curr)
            if curr == source:
                break
            curr = predecessors[curr]

        if not path or path[-1] != source:
            return []

        path.reverse()
        return path

    def all_pairs_shortest_paths(
        self,
        stops: Iterable[str],
    ) -> Tuple[Dict[str, Dict[str, float]], Dict[str, Dict[str, List[str]]]]:
        """
        Run Dijkstra from each node in `stops` to build shortest-path distance
        and path matrices across all active stops (Depot + selected destinations).
        """
        stop_list = list(dict.fromkeys(stops))
        distance_matrix: Dict[str, Dict[str, float]] = {}
        path_matrix: Dict[str, Dict[str, List[str]]] = {}

        for src in stop_list:
            dists, preds = self.dijkstra(src)
            distance_matrix[src] = {}
            path_matrix[src] = {}
            for dst in stop_list:
                distance_matrix[src][dst] = dists[dst]
                path_matrix[src][dst] = self.reconstruct_path(preds, src, dst)

        return distance_matrix, path_matrix

    def format_adjacency_list(self) -> str:
        """Return a readable string representation of the weighted adjacency list."""
        lines = []
        for node_id in self.nodes:
            neighbors = ", ".join(f"{nbr} ({w:.1f} km)" for nbr, w in self.adj[node_id])
            lines.append(f"  {node_id:<10} -> {neighbors}")
        return "\n".join(lines)
