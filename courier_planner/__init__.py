"""
Intelligent Courier Planning System.

Integrates Merge Sort (prioritization), 0/1 Knapsack Dynamic Programming
(box filling), Dijkstra's Shortest-Path Algorithm (graph processing), and
Nearest-Neighbor TSP approximation (route ordering).
"""

from .datasets import create_sample_dataset, generate_synthetic_dataset
from .graph import DeliveryGraph
from .knapsack import format_dp_table, solve_knapsack_dp
from .models import (
    BenchmarkRecord,
    DeliveryPoint,
    PackingPlan,
    Parcel,
    PipelineResult,
    RouteLeg,
    RoutePlan,
)
from .planner import CourierPlanningSystem, format_pipeline_report
from .routing import nearest_neighbor_tsp
from .sorting import merge_sort_parcels, quick_sort_parcels

__all__ = [
    "BenchmarkRecord",
    "CourierPlanningSystem",
    "DeliveryGraph",
    "DeliveryPoint",
    "PackingPlan",
    "Parcel",
    "PipelineResult",
    "RouteLeg",
    "RoutePlan",
    "create_sample_dataset",
    "format_dp_table",
    "format_pipeline_report",
    "generate_synthetic_dataset",
    "merge_sort_parcels",
    "nearest_neighbor_tsp",
    "quick_sort_parcels",
    "solve_knapsack_dp",
]
