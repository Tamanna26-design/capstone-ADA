"""
Core data models for the Intelligent Courier Planning System.

Defines structured representations for parcels, delivery network nodes/edges,
packing plans (Phase 2), delivery routes (Phase 3), and benchmark metrics (Phase 4).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class Parcel:
    """
    Represents a single courier parcel awaiting dispatch.

    Attributes:
        parcel_id: Unique identifier for the parcel (e.g., "P01").
        destination: Node ID of the delivery point in the customer graph.
        weight: Integer weight in kilograms (used as capacity constraint in 0/1 Knapsack).
        priority: Priority tier (higher integer = more urgent, e.g., 1=Low .. 5=Critical).
        deadline: Delivery deadline in hours from dispatch (lower = earlier/more urgent).
        value: Business/delivery value score maximized by the Knapsack DP solver.
        description: Optional human-readable label for reporting.
    """

    parcel_id: str
    destination: str
    weight: int
    priority: int
    deadline: float
    value: int
    description: str = ""

    def __post_init__(self) -> None:
        if self.weight <= 0:
            raise ValueError(f"Parcel {self.parcel_id} weight must be positive, got {self.weight}")
        if self.priority < 1:
            raise ValueError(f"Parcel {self.parcel_id} priority must be >= 1, got {self.priority}")
        if self.deadline <= 0:
            raise ValueError(f"Parcel {self.parcel_id} deadline must be positive, got {self.deadline}")
        if self.value < 0:
            raise ValueError(f"Parcel {self.parcel_id} value must be non-negative, got {self.value}")


@dataclass(frozen=True)
class DeliveryPoint:
    """
    Represents a location (Depot or Customer node) in the delivery network.

    Attributes:
        node_id: Unique node identifier (e.g., "Depot", "Zone_A").
        label: Descriptive name for display and plotting.
        x: 2D x-coordinate (km) for visualization.
        y: 2D y-coordinate (km) for visualization.
    """

    node_id: str
    label: str
    x: float = 0.0
    y: float = 0.0


@dataclass
class PackingPlan:
    """
    Output of Phase 2 (Package Prioritization and Box Filling).

    Contains the prioritized parcel list, selected optimal subset for one vehicle
    trip, excluded parcels, capacity metrics, and the DP table for verification.
    """

    capacity: int
    sorted_parcels: List[Parcel]
    selected_parcels: List[Parcel]
    excluded_parcels: List[Parcel]
    total_weight: int
    total_value: int
    dp_table: List[List[int]] = field(default_factory=list)

    @property
    def utilization_percent(self) -> float:
        """Percentage of courier vehicle weight capacity utilized."""
        if self.capacity <= 0:
            return 0.0
        return (self.total_weight / self.capacity) * 100.0


@dataclass
class RouteLeg:
    """
    Represents one segment between consecutive stops in the final delivery route.
    """

    from_stop: str
    to_stop: str
    distance: float
    shortest_path_nodes: List[str]


@dataclass
class RoutePlan:
    """
    Output of Phase 3 (Route Maker and Graph Processing).

    Captures the depot, target delivery stops, all-pairs Dijkstra distance matrix,
    the nearest-neighbor TSP stop sequence, detailed road-level legs, and total distance.
    """

    depot: str
    required_stops: List[str]
    route_sequence: List[str]
    legs: List[RouteLeg]
    total_distance: float
    distance_matrix: Dict[str, Dict[str, float]]
    path_matrix: Dict[str, Dict[str, List[str]]]


@dataclass
class PipelineResult:
    """
    Combined end-to-end output from Phases 1-3 for a single planning run.
    """

    packing_plan: PackingPlan
    route_plan: RoutePlan
    timings_ms: Dict[str, float]


@dataclass
class BenchmarkRecord:
    """
    Runtime measurements for one dataset scale in Phase 4 benchmarking.
    """

    dataset_name: str
    num_parcels: int
    num_nodes: int
    num_edges: int
    capacity: int
    selected_count: int
    active_stops: int
    sort_ms: float
    knapsack_ms: float
    dijkstra_ms: float
    tsp_ms: float
    total_ms: float
    total_route_distance: float
