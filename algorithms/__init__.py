"""Core DAA algorithms implemented from scratch for CourierIQ."""
from .sorting import merge_sort_parcels
from .knapsack import solve_knapsack_dp
from .graph import euclidean_distance, build_graph, graph_statistics
from .dijkstra import dijkstra_shortest_paths, compute_distance_matrix
from .tsp import nearest_neighbor_tsp

__all__ = [
    "merge_sort_parcels",
    "solve_knapsack_dp",
    "euclidean_distance",
    "build_graph",
    "graph_statistics",
    "dijkstra_shortest_paths",
    "compute_distance_matrix",
    "nearest_neighbor_tsp",
]
