"""Domain data models and structured algorithm outputs for CourierIQ."""
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class Parcel:
    """Represents a courier parcel to be prioritized, packed, and delivered."""

    parcel_id: str
    parcel_name: str
    destination: str
    weight: float
    deadline: int
    priority: int
    value: float
    status: str = "Pending"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class DeliveryLocation:
    """Represents a delivery location or depot vertex in the 2D coordinate space."""

    location_id: str
    location_name: str
    x: float
    y: float
    is_depot: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Vehicle:
    """Represents the delivery vehicle used for parcel loading and routing."""

    vehicle_id: str
    max_capacity: float
    current_load: float = 0.0
    starting_depot: str = "Central Depot"

    @property
    def remaining_capacity(self) -> float:
        return max(0.0, round(self.max_capacity - self.current_load, 2))

    @property
    def utilization_pct(self) -> float:
        if self.max_capacity <= 0:
            return 0.0
        return round((self.current_load / self.max_capacity) * 100.0, 2)


@dataclass
class SortingResult:
    """Result returned by the parcel sorting algorithm."""

    algorithm_name: str
    original_parcels: List[Parcel]
    sorted_parcels: List[Parcel]
    execution_time_ms: float
    comparisons: int
    time_complexity: str
    space_complexity: str


@dataclass
class KnapsackResult:
    """Result returned by the 0/1 Knapsack Dynamic Programming solver."""

    selected_parcels: List[Parcel]
    rejected_parcels: List[Parcel]
    total_weight: float
    total_priority: int
    total_value: float
    capacity: float
    scale: int
    objective: str
    dp_table: List[List[float]]
    backtrack_steps: List[Dict[str, Any]]
    execution_time_ms: float


@dataclass
class DijkstraResult:
    """Single-source shortest-path result from the depot."""

    start_node: str
    distances: Dict[str, float]
    paths: Dict[str, List[str]]
    previous: Dict[str, Optional[str]]
    steps: List[Dict[str, Any]]
    execution_time_ms: float


@dataclass
class RouteSegment:
    """One leg in the ordered TSP delivery sequence."""

    step: int
    from_node: str
    to_node: str
    distance: float
    cumulative_distance: float
    via_path: List[str]


@dataclass
class TSPResult:
    """Result returned by the Nearest Neighbor TSP approximation algorithm."""

    depot: str
    visit_order: List[str]
    segments: List[RouteSegment]
    total_distance: float
    returned_to_depot: bool
    execution_time_ms: float


@dataclass
class DeliveryPlan:
    """Complete end-to-end execution result across all CourierIQ phases."""

    vehicle: Vehicle
    sorting: SortingResult
    knapsack: KnapsackResult
    graph: Dict[str, Dict[str, float]]
    graph_mode: str
    graph_time_ms: float
    dijkstra: DijkstraResult
    tsp: TSPResult
    total_execution_time_ms: float
    target_destinations: List[str] = field(default_factory=list)
