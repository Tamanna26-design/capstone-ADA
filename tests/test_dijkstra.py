"""Unit tests for Phase 3A & 3B Graph Construction and Dijkstra's Shortest-Path Algorithm."""
import pytest

from algorithms.dijkstra import dijkstra_shortest_paths
from algorithms.graph import build_graph, graph_statistics
from modules.models import DeliveryLocation


def test_dijkstra_known_multihop_shortest_path():
    # Classic weighted graph where direct path Depot -> D (10) is longer than Depot -> A -> B -> D (2+3+1=6)
    graph = {
        "Depot": {"A": 2.0, "D": 10.0},
        "A": {"Depot": 2.0, "B": 3.0, "C": 8.0},
        "B": {"A": 3.0, "D": 1.0},
        "C": {"A": 8.0, "D": 2.0},
        "D": {"Depot": 10.0, "B": 1.0, "C": 2.0},
    }
    res = dijkstra_shortest_paths(graph, "Depot")
    assert res.distances["Depot"] == 0.0
    assert res.distances["A"] == 2.0
    assert res.distances["B"] == 5.0
    assert res.distances["D"] == 6.0
    assert res.distances["C"] == 8.0  # Depot->A->B->D->C = 2+3+1+2 = 8 < Depot->A->C (10)
    assert res.paths["D"] == ["Depot", "A", "B", "D"]
    assert res.paths["C"] == ["Depot", "A", "B", "D", "C"]


def test_dijkstra_unreachable_and_invalid_inputs():
    graph = {
        "Depot": {"A": 4.0},
        "A": {"Depot": 4.0},
        "Isolated": {},
    }
    res = dijkstra_shortest_paths(graph, "Depot")
    assert res.distances["Isolated"] == float("inf")
    assert res.paths["Isolated"] == []

    with pytest.raises(ValueError):
        dijkstra_shortest_paths(graph, "Unknown")

    neg_graph = {"Depot": {"A": -2.0}, "A": {"Depot": -2.0}}
    with pytest.raises(ValueError):
        dijkstra_shortest_paths(neg_graph, "Depot")


def test_knn_graph_ensures_connectivity():
    # Two separated clusters that must be bridged automatically
    locs = [
        DeliveryLocation("L0", "Depot", 0.0, 0.0, True),
        DeliveryLocation("L1", "West1", 1.0, 0.0),
        DeliveryLocation("L2", "West2", 0.0, 1.0),
        DeliveryLocation("L3", "East1", 100.0, 0.0),
        DeliveryLocation("L4", "East2", 101.0, 0.0),
        DeliveryLocation("L5", "East3", 100.0, 1.0),
    ]
    graph, _ = build_graph(locs, mode="knn", k=2)
    res = dijkstra_shortest_paths(graph, "Depot")
    for loc in locs:
        assert res.distances[loc.location_name] < float("inf")
    stats = graph_statistics(graph)
    assert stats["vertices"] == 6
    assert stats["edges"] >= 5
