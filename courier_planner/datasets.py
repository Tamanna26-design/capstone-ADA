"""
Sample and synthetic datasets for the Intelligent Courier Planning System.

Provides:
    - create_sample_dataset(): A curated 7-node, 10-parcel case study suitable for
      inspecting DP tables, Dijkstra shortest paths, and route sequences.
    - generate_synthetic_dataset(): Deterministic multi-scale generator for Phase 4
      performance testing across small, medium, and large inputs.
"""

from __future__ import annotations

import math
import random
from typing import List, Tuple

from .graph import DeliveryGraph
from .models import DeliveryPoint, Parcel


def create_sample_dataset() -> Tuple[DeliveryGraph, str, List[Parcel], int]:
    """
    Create the canonical demonstration dataset (7 delivery nodes, 10 parcels, 20 kg capacity).

    The graph deliberately includes indirect shorter paths (e.g., Depot -> Zone_A -> Zone_C
    at 2.5 + 3.0 = 5.5 km vs direct Depot -> Zone_C at 7.5 km) to showcase Dijkstra's algorithm.
    """
    graph = DeliveryGraph()
    points = [
        DeliveryPoint("Depot", "Central Hub", 0.0, 0.0),
        DeliveryPoint("Zone_A", "North Market", 2.0, 3.0),
        DeliveryPoint("Zone_B", "East Tech Park", 5.0, 1.5),
        DeliveryPoint("Zone_C", "Civic Center", 4.5, 5.5),
        DeliveryPoint("Zone_D", "West Suburb", -3.0, 2.5),
        DeliveryPoint("Zone_E", "South Harbor", 1.5, -4.0),
        DeliveryPoint("Zone_F", "Airport Logistics", 7.0, -2.0),
    ]
    for pt in points:
        graph.add_node(pt)

    edges = [
        ("Depot", "Zone_A", 2.5),
        ("Depot", "Zone_B", 4.5),
        ("Depot", "Zone_C", 7.5),
        ("Depot", "Zone_D", 3.5),
        ("Depot", "Zone_E", 4.0),
        ("Zone_A", "Zone_C", 3.0),
        ("Zone_A", "Zone_D", 4.2),
        ("Zone_B", "Zone_C", 3.2),
        ("Zone_B", "Zone_F", 3.8),
        ("Zone_E", "Zone_B", 5.5),
        ("Zone_E", "Zone_F", 5.0),
        ("Zone_D", "Zone_E", 6.5),
    ]
    for u, v, w in edges:
        graph.add_edge(u, v, w, bidirectional=True)

    parcels = [
        Parcel("P01", "Zone_A", weight=4, priority=5, deadline=2.0, value=45, description="Medical Kit"),
        Parcel("P02", "Zone_C", weight=6, priority=4, deadline=3.0, value=58, description="Server Parts"),
        Parcel("P03", "Zone_B", weight=5, priority=5, deadline=1.5, value=52, description="Legal Docs"),
        Parcel("P04", "Zone_D", weight=7, priority=3, deadline=5.0, value=48, description="Retail Box"),
        Parcel("P05", "Zone_E", weight=3, priority=4, deadline=2.5, value=34, description="Lab Samples"),
        Parcel("P06", "Zone_F", weight=8, priority=2, deadline=6.5, value=55, description="Machinery"),
        Parcel("P07", "Zone_C", weight=2, priority=5, deadline=2.0, value=30, description="Express Mail"),
        Parcel("P08", "Zone_A", weight=5, priority=2, deadline=7.0, value=25, description="Office Supply"),
        Parcel("P09", "Zone_F", weight=4, priority=4, deadline=4.0, value=44, description="Avionics"),
        Parcel("P10", "Zone_D", weight=3, priority=3, deadline=4.5, value=28, description="Home Goods"),
    ]

    vehicle_capacity = 20
    return graph, "Depot", parcels, vehicle_capacity


def generate_synthetic_dataset(
    num_parcels: int,
    num_nodes: int,
    capacity: int,
    seed: int = 42,
) -> Tuple[DeliveryGraph, str, List[Parcel], int]:
    """
    Generate a deterministic connected customer graph and parcel list for scalability tests.

    Guarantees connectivity by first constructing a spanning tree over all nodes,
    then adding random cross-edges weighted by rounded Euclidean distance.
    """
    if num_nodes < 2:
        raise ValueError("num_nodes must be at least 2 (Depot + 1 delivery point)")
    if num_parcels < 1:
        raise ValueError("num_parcels must be at least 1")

    rng = random.Random(seed)
    graph = DeliveryGraph()

    coords = {"Depot": (0.0, 0.0)}
    graph.add_node(DeliveryPoint("Depot", "Central Hub", 0.0, 0.0))

    node_ids = ["Depot"]
    for idx in range(1, num_nodes):
        nid = f"N{idx:03d}"
        x = round(rng.uniform(-25.0, 25.0), 2)
        y = round(rng.uniform(-25.0, 25.0), 2)
        coords[nid] = (x, y)
        graph.add_node(DeliveryPoint(nid, f"Customer {idx}", x, y))
        node_ids.append(nid)

    def euclid(a: str, b: str) -> float:
        ax, ay = coords[a]
        bx, by = coords[b]
        # Perturb slightly (>1.0) to simulate road detour factors.
        detour = rng.uniform(1.05, 1.35)
        return round(max(0.5, math.hypot(ax - bx, ay - by) * detour), 2)

    existing_edges = set()
    # 1. Spanning tree backbone ensures every node is reachable from Depot.
    for i in range(1, num_nodes):
        parent = node_ids[rng.randrange(0, i)]
        child = node_ids[i]
        pair = tuple(sorted((parent, child)))
        existing_edges.add(pair)
        graph.add_edge(parent, child, euclid(parent, child), bidirectional=True)

    # 2. Add extra cross-edges (~2x nodes) so Dijkstra finds meaningful shortcuts.
    extra_edges = min(num_nodes * 2, (num_nodes * (num_nodes - 1)) // 2 - len(existing_edges))
    attempts = 0
    added = 0
    while added < extra_edges and attempts < extra_edges * 10:
        attempts += 1
        u, v = rng.sample(node_ids, 2)
        pair = tuple(sorted((u, v)))
        if pair not in existing_edges:
            existing_edges.add(pair)
            graph.add_edge(u, v, euclid(u, v), bidirectional=True)
            added += 1

    customer_nodes = node_ids[1:]
    parcels: List[Parcel] = []
    for i in range(1, num_parcels + 1):
        weight = rng.randint(1, max(2, min(15, capacity // 3)))
        priority = rng.randint(1, 5)
        deadline = round(rng.uniform(1.0, 12.0), 1)
        # Value correlates loosely with priority and urgency plus noise.
        value = priority * 10 + rng.randint(5, 30)
        dest = rng.choice(customer_nodes)
        parcels.append(
            Parcel(
                parcel_id=f"P{i:04d}",
                destination=dest,
                weight=weight,
                priority=priority,
                deadline=deadline,
                value=value,
                description=f"Order-{i:04d}",
            )
        )

    return graph, "Depot", parcels, capacity
