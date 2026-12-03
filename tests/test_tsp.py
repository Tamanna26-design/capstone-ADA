"""Unit tests for Phase 3C Nearest Neighbor TSP Approximation."""
import pytest

from algorithms.graph import build_graph
from algorithms.tsp import nearest_neighbor_tsp
from modules.models import DeliveryLocation


def test_tsp_visits_every_selected_destination_once_and_returns():
    locs = [
        DeliveryLocation("L0", "Depot", 0.0, 0.0, True),
        DeliveryLocation("L1", "StopA", 3.0, 0.0),
        DeliveryLocation("L2", "StopB", 8.0, 0.0),
        DeliveryLocation("L3", "StopC", 0.0, 12.0),
        DeliveryLocation("L4", "Unused", 50.0, 50.0),
    ]
    graph, _ = build_graph(locs, mode="complete")
    res = nearest_neighbor_tsp(graph, depot="Depot", destinations=["StopA", "StopB", "StopC"], return_to_depot=True)

    assert res.visit_order[0] == "Depot"
    assert res.visit_order[-1] == "Depot"
    assert res.returned_to_depot is True
    # Nearest neighbor order from (0,0): StopA (d=3) -> StopB (d=5) -> StopC (d=sqrt(64+144)=14.4222) -> Depot (d=12)
    assert res.visit_order == ["Depot", "StopA", "StopB", "StopC", "Depot"]
    # Every selected destination appears exactly once in interior stops
    interior = res.visit_order[1:-1]
    assert sorted(interior) == ["StopA", "StopB", "StopC"]
    assert "Unused" not in res.visit_order
    assert res.total_distance == pytest.approx(3.0 + 5.0 + (8.0**2 + 12.0**2) ** 0.5 + 12.0, rel=1e-4)


def test_tsp_empty_destinations_and_open_tour():
    locs = [
        DeliveryLocation("L0", "Depot", 0.0, 0.0, True),
        DeliveryLocation("L1", "StopA", 3.0, 4.0),
    ]
    graph, _ = build_graph(locs, mode="complete")

    empty_res = nearest_neighbor_tsp(graph, depot="Depot", destinations=[], return_to_depot=True)
    assert empty_res.visit_order == ["Depot"]
    assert empty_res.total_distance == 0.0

    open_res = nearest_neighbor_tsp(graph, depot="Depot", destinations=["StopA"], return_to_depot=False)
    assert open_res.visit_order == ["Depot", "StopA"]
    assert open_res.total_distance == pytest.approx(5.0, rel=1e-4)
    assert open_res.returned_to_depot is False
