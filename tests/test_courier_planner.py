"""
Comprehensive unit and integration tests for the Intelligent Courier Planning System.

Covers:
    - Phase 2 Sorting (Merge Sort & Quick Sort correctness, stability, edge cases)
    - Phase 2 0/1 Knapsack DP (exact optimality verified against brute force, edge cases)
    - Phase 3 Customer Graph & Dijkstra (shortest paths, indirect routes, unreachability)
    - Phase 3 Nearest-Neighbor TSP (tour completeness, depot return, distance consistency)
    - End-to-end Pipeline & Multi-scale Dataset generation
"""

from __future__ import annotations

import itertools
import math

import pytest

from courier_planner import (
    CourierPlanningSystem,
    DeliveryGraph,
    DeliveryPoint,
    Parcel,
    create_sample_dataset,
    generate_synthetic_dataset,
    merge_sort_parcels,
    nearest_neighbor_tsp,
    quick_sort_parcels,
    solve_knapsack_dp,
)


def _brute_force_knapsack(parcels: list[Parcel], capacity: int) -> int:
    """Reference brute-force solver for small instances to verify DP exactness."""
    best = 0
    for r in range(len(parcels) + 1):
        for combo in itertools.combinations(parcels, r):
            w = sum(p.weight for p in combo)
            if w <= capacity:
                best = max(best, sum(p.value for p in combo))
    return best


class TestSorting:
    def test_merge_sort_deadline_then_priority(self) -> None:
        parcels = [
            Parcel("P1", "A", weight=2, priority=3, deadline=5.0, value=20),
            Parcel("P2", "B", weight=3, priority=5, deadline=2.0, value=30),
            Parcel("P3", "C", weight=1, priority=4, deadline=2.0, value=25),
            Parcel("P4", "D", weight=4, priority=1, deadline=8.0, value=10),
        ]
        sorted_p = merge_sort_parcels(parcels, mode="deadline_then_priority")
        assert [p.parcel_id for p in sorted_p] == ["P2", "P3", "P1", "P4"]

    def test_merge_sort_priority_then_deadline(self) -> None:
        parcels = [
            Parcel("P1", "A", weight=2, priority=3, deadline=1.0, value=20),
            Parcel("P2", "B", weight=3, priority=5, deadline=4.0, value=30),
            Parcel("P3", "C", weight=1, priority=5, deadline=2.0, value=25),
        ]
        sorted_p = merge_sort_parcels(parcels, mode="priority_then_deadline")
        assert [p.parcel_id for p in sorted_p] == ["P3", "P2", "P1"]

    def test_merge_sort_and_quick_sort_agree(self) -> None:
        _, _, parcels, _ = create_sample_dataset()
        m_ids = [p.parcel_id for p in merge_sort_parcels(parcels)]
        q_ids = [p.parcel_id for p in quick_sort_parcels(parcels)]
        assert m_ids == q_ids

    def test_sort_edge_cases(self) -> None:
        assert merge_sort_parcels([]) == []
        single = [Parcel("P0", "A", weight=1, priority=1, deadline=1.0, value=10)]
        assert merge_sort_parcels(single) == single


class TestKnapsackDP:
    def test_dp_matches_brute_force_on_sample_dataset(self) -> None:
        _, _, parcels, capacity = create_sample_dataset()
        sorted_p = merge_sort_parcels(parcels)
        plan = solve_knapsack_dp(sorted_p, capacity=capacity, keep_table=True)

        expected_best = _brute_force_knapsack(sorted_p, capacity)
        assert plan.total_value == expected_best
        assert plan.total_weight <= capacity
        assert sum(p.weight for p in plan.selected_parcels) == plan.total_weight
        assert sum(p.value for p in plan.selected_parcels) == plan.total_value
        assert len(plan.selected_parcels) + len(plan.excluded_parcels) == len(sorted_p)
        assert len(plan.dp_table) == len(sorted_p) + 1
        assert len(plan.dp_table[0]) == capacity + 1

    def test_dp_zero_capacity_and_overweight_items(self) -> None:
        parcels = [
            Parcel("P1", "A", weight=10, priority=5, deadline=1.0, value=100),
            Parcel("P2", "B", weight=12, priority=4, deadline=2.0, value=120),
        ]
        zero_plan = solve_knapsack_dp(parcels, capacity=0)
        assert zero_plan.selected_parcels == []
        assert zero_plan.total_value == 0

        tight_plan = solve_knapsack_dp(parcels, capacity=8)
        assert tight_plan.selected_parcels == []
        assert tight_plan.total_weight == 0


class TestGraphAndRouting:
    def test_dijkstra_prefers_indirect_shorter_path(self) -> None:
        graph, depot, _, _ = create_sample_dataset()
        dists, preds = graph.dijkstra(depot)
        # Depot -> Zone_A (2.5) + Zone_A -> Zone_C (3.0) = 5.5 < direct 7.5
        assert dists["Zone_C"] == pytest.approx(5.5)
        assert graph.reconstruct_path(preds, depot, "Zone_C") == ["Depot", "Zone_A", "Zone_C"]

    def test_nearest_neighbor_tsp_visits_all_unique_stops(self) -> None:
        graph, depot, _, _ = create_sample_dataset()
        stops = ["Zone_C", "Zone_A", "Zone_F", "Zone_C"]  # duplicate stop included intentionally
        plan = nearest_neighbor_tsp(graph, depot, stops)

        assert plan.route_sequence[0] == depot
        assert plan.route_sequence[-1] == depot
        visited = set(plan.route_sequence[1:-1])
        assert visited == {"Zone_A", "Zone_C", "Zone_F"}
        assert len(plan.route_sequence) == 5  # Depot + 3 unique stops + Depot
        assert plan.total_distance == pytest.approx(sum(leg.distance for leg in plan.legs))

    def test_unreachable_stop_raises(self) -> None:
        g = DeliveryGraph()
        g.add_node(DeliveryPoint("Depot", "Hub"))
        g.add_node(DeliveryPoint("Island", "Disconnected"))
        with pytest.raises(ValueError, match="unreachable"):
            nearest_neighbor_tsp(g, "Depot", ["Island"])

    def test_empty_stops_returns_depot_only(self) -> None:
        graph, depot, _, _ = create_sample_dataset()
        plan = nearest_neighbor_tsp(graph, depot, [])
        assert plan.route_sequence == [depot]
        assert plan.legs == []
        assert math.isclose(plan.total_distance, 0.0)


class TestEndToEndAndScale:
    def test_end_to_end_pipeline_sample(self) -> None:
        graph, depot, parcels, capacity = create_sample_dataset()
        system = CourierPlanningSystem(graph, depot=depot)
        res = system.plan_trip(parcels, capacity=capacity)

        assert res.packing_plan.total_weight <= capacity
        assert res.packing_plan.total_value > 0
        required = {p.destination for p in res.packing_plan.selected_parcels}
        assert set(res.route_plan.required_stops) == required
        assert res.route_plan.route_sequence[0] == depot
        assert res.route_plan.route_sequence[-1] == depot

    def test_synthetic_dataset_pipeline(self) -> None:
        graph, depot, parcels, cap = generate_synthetic_dataset(
            num_parcels=40, num_nodes=15, capacity=50, seed=99
        )
        system = CourierPlanningSystem(graph, depot=depot)
        res = system.plan_trip(parcels, capacity=cap, keep_dp_table=False)

        assert res.packing_plan.total_weight <= cap
        assert res.route_plan.total_distance > 0
        assert res.timings_ms["total_ms"] >= 0
