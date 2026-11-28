"""
Phase 4: Performance Testing, Runtime Benchmarking, and Visualization.

Evaluates algorithm scaling across Small, Medium, Large, and Extra-Large datasets,
records per-step execution times (Merge Sort, Quick Sort, 0/1 Knapsack DP,
Dijkstra Shortest Paths, Nearest-Neighbor TSP), exports CSV results, and generates
charts (`runtime_chart.png` and `route_map.png`).
"""

from __future__ import annotations

import csv
import time
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .datasets import generate_synthetic_dataset
from .graph import DeliveryGraph
from .knapsack import solve_knapsack_dp
from .models import BenchmarkRecord, RoutePlan
from .routing import nearest_neighbor_tsp
from .sorting import merge_sort_parcels, quick_sort_parcels


DEFAULT_BENCHMARK_SCALES: List[Tuple[str, int, int, int]] = [
    # (label, num_parcels, num_nodes, knapsack_capacity)
    ("Small", 15, 8, 25),
    ("Medium", 60, 20, 60),
    ("Large", 150, 45, 120),
    ("X-Large", 300, 80, 200),
]


def run_scalability_benchmarks(
    scales: Sequence[Tuple[str, int, int, int]] = DEFAULT_BENCHMARK_SCALES,
    repeats: int = 3,
    seed: int = 42,
) -> Tuple[List[BenchmarkRecord], Dict[str, Dict[str, float]]]:
    """
    Benchmark all major algorithmic steps across multiple input sizes.

    Uses the median-like minimum/average across `repeats` runs to reduce OS
    scheduling jitter while measuring each phase cleanly in isolation.
    Returns (records, sort_comparison_ms).
    """
    records: List[BenchmarkRecord] = []
    sort_comparison: Dict[str, Dict[str, float]] = {}

    for idx, (label, num_parcels, num_nodes, capacity) in enumerate(scales):
        graph, depot, parcels, cap = generate_synthetic_dataset(
            num_parcels=num_parcels,
            num_nodes=num_nodes,
            capacity=capacity,
            seed=seed + idx,
        )

        # Measure Merge Sort vs Quick Sort
        merge_times: List[float] = []
        quick_times: List[float] = []
        sorted_parcels = []
        for _ in range(repeats):
            t0 = time.perf_counter()
            sorted_parcels = merge_sort_parcels(parcels)
            merge_times.append((time.perf_counter() - t0) * 1000.0)

            t0 = time.perf_counter()
            _ = quick_sort_parcels(parcels)
            quick_times.append((time.perf_counter() - t0) * 1000.0)

        # Measure 0/1 Knapsack DP
        knapsack_times: List[float] = []
        packing = None
        for _ in range(repeats):
            t0 = time.perf_counter()
            packing = solve_knapsack_dp(sorted_parcels, capacity=cap, keep_table=False)
            knapsack_times.append((time.perf_counter() - t0) * 1000.0)

        assert packing is not None
        target_stops = [p.destination for p in packing.selected_parcels]
        unique_stops = list(dict.fromkeys(target_stops))

        # Measure Dijkstra all-pairs separately from greedy NN-TSP selection
        dijkstra_times: List[float] = []
        tsp_times: List[float] = []
        route_plan: RoutePlan | None = None
        active_nodes = [depot] + [s for s in unique_stops if s != depot]

        for _ in range(repeats):
            t0 = time.perf_counter()
            dist_matrix, _ = graph.all_pairs_shortest_paths(active_nodes)
            dijkstra_times.append((time.perf_counter() - t0) * 1000.0)

            # Measure pure NN-TSP greedy tour construction given distance matrix
            t0 = time.perf_counter()
            unvisited = set(active_nodes[1:])
            curr = depot
            while unvisited:
                nxt = min(unvisited, key=lambda c: (dist_matrix[curr][c], c))
                unvisited.remove(nxt)
                curr = nxt
            tsp_times.append((time.perf_counter() - t0) * 1000.0)

        route_plan = nearest_neighbor_tsp(graph, depot, unique_stops)

        sort_avg = sum(merge_times) / repeats
        quick_avg = sum(quick_times) / repeats
        knapsack_avg = sum(knapsack_times) / repeats
        dijkstra_avg = sum(dijkstra_times) / repeats
        tsp_avg = sum(tsp_times) / repeats
        total_avg = sort_avg + knapsack_avg + dijkstra_avg + tsp_avg

        sort_comparison[label] = {
            "merge_sort_ms": sort_avg,
            "quick_sort_ms": quick_avg,
        }

        records.append(
            BenchmarkRecord(
                dataset_name=label,
                num_parcels=num_parcels,
                num_nodes=graph.num_nodes,
                num_edges=graph.num_edges,
                capacity=cap,
                selected_count=len(packing.selected_parcels),
                active_stops=len(unique_stops),
                sort_ms=sort_avg,
                knapsack_ms=knapsack_avg,
                dijkstra_ms=dijkstra_avg,
                tsp_ms=tsp_avg,
                total_ms=total_avg,
                total_route_distance=route_plan.total_distance,
            )
        )

    return records, sort_comparison


def save_benchmark_csv(records: Sequence[BenchmarkRecord], output_path: Path) -> None:
    """Export Phase 4 benchmark metrics to CSV."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "dataset_name",
        "num_parcels",
        "num_nodes",
        "num_edges",
        "capacity",
        "selected_count",
        "active_stops",
        "sort_ms",
        "knapsack_ms",
        "dijkstra_ms",
        "tsp_ms",
        "total_ms",
        "total_route_distance",
    ]
    with output_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for rec in records:
            writer.writerow(
                {
                    "dataset_name": rec.dataset_name,
                    "num_parcels": rec.num_parcels,
                    "num_nodes": rec.num_nodes,
                    "num_edges": rec.num_edges,
                    "capacity": rec.capacity,
                    "selected_count": rec.selected_count,
                    "active_stops": rec.active_stops,
                    "sort_ms": f"{rec.sort_ms:.4f}",
                    "knapsack_ms": f"{rec.knapsack_ms:.4f}",
                    "dijkstra_ms": f"{rec.dijkstra_ms:.4f}",
                    "tsp_ms": f"{rec.tsp_ms:.4f}",
                    "total_ms": f"{rec.total_ms:.4f}",
                    "total_route_distance": f"{rec.total_route_distance:.2f}",
                }
            )


def generate_runtime_chart(
    records: Sequence[BenchmarkRecord],
    sort_comparison: Dict[str, Dict[str, float]],
    output_path: Path,
) -> None:
    """
    Create a two-panel Phase 4 runtime comparison chart:
        - Left panel: Major step runtime scaling across input sizes (log y-axis).
        - Right panel: Merge Sort vs Quick Sort comparison across input sizes.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    labels = [f"{r.dataset_name}\n(N={r.num_parcels}, V={r.num_nodes})" for r in records]
    x = list(range(len(records)))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2), dpi=150)

    # Panel 1: Step-by-step scaling
    ax1.plot(x, [max(r.sort_ms, 1e-4) for r in records], marker="o", linewidth=2, label="Merge Sort O(N log N)")
    ax1.plot(x, [max(r.knapsack_ms, 1e-4) for r in records], marker="s", linewidth=2, label="0/1 Knapsack DP O(N*W)")
    ax1.plot(x, [max(r.dijkstra_ms, 1e-4) for r in records], marker="^", linewidth=2, label="Dijkstra All-Stops O(k(V+E)log V)")
    ax1.plot(x, [max(r.tsp_ms, 1e-4) for r in records], marker="D", linewidth=2, label="Nearest-Neighbor TSP O(k^2)")
    ax1.plot(x, [max(r.total_ms, 1e-4) for r in records], marker="*", linestyle="--", color="black", linewidth=2, label="Total Pipeline")

    ax1.set_yscale("log")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=9)
    ax1.set_ylabel("Runtime (ms, log scale)")
    ax1.set_title("Phase 4: Major Algorithm Step Runtime Scaling")
    ax1.grid(True, which="both", linestyle=":", alpha=0.5)
    ax1.legend(fontsize=8, loc="upper left")

    # Panel 2: Merge Sort vs Quick Sort
    width = 0.35
    merge_vals = [sort_comparison[r.dataset_name]["merge_sort_ms"] for r in records]
    quick_vals = [sort_comparison[r.dataset_name]["quick_sort_ms"] for r in records]

    ax2.bar([i - width / 2 for i in x], merge_vals, width=width, label="Merge Sort (Stable)", color="#2b6cb0")
    ax2.bar([i + width / 2 for i in x], quick_vals, width=width, label="Quick Sort (3-Way)", color="#dd6b20")
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=9)
    ax2.set_ylabel("Runtime (ms)")
    ax2.set_title("Sorting Algorithm Comparison (Merge vs Quick)")
    ax2.grid(True, axis="y", linestyle=":", alpha=0.5)
    ax2.legend(fontsize=8.5)

    fig.tight_layout()
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)


def generate_route_map(
    graph: DeliveryGraph,
    route_plan: RoutePlan,
    output_path: Path,
) -> None:
    """
    Visualize the customer network graph and highlight the final ordered TSP route.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8.5, 6.5), dpi=150)

    # 1. Draw all road edges in light gray with distance labels
    drawn = set()
    for u, neighbors in graph.adj.items():
        ux, uy = graph.nodes[u].x, graph.nodes[u].y
        for v, weight in neighbors:
            pair = tuple(sorted((u, v)))
            if pair in drawn:
                continue
            drawn.add(pair)
            vx, vy = graph.nodes[v].x, graph.nodes[v].y
            ax.plot([ux, vx], [uy, vy], color="#cbd5e0", linewidth=1.5, zorder=1)
            mx, my = (ux + vx) / 2.0, (uy + vy) / 2.0
            ax.text(mx, my, f"{weight:.1f}", fontsize=7.5, color="#4a5568", ha="center", va="center",
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.75))

    # 2. Highlight active TSP route legs along Dijkstra shortest-path edges
    cmap = plt.get_cmap("tab10")
    for leg_idx, leg in enumerate(route_plan.legs):
        color = cmap(leg_idx % 10)
        path = leg.shortest_path_nodes
        for a, b in zip(path, path[1:]):
            ax_x, ax_y = graph.nodes[a].x, graph.nodes[a].y
            bx_x, bx_y = graph.nodes[b].x, graph.nodes[b].y
            ax.annotate(
                "",
                xy=(bx_x, bx_y),
                xytext=(ax_x, ax_y),
                arrowprops=dict(arrowstyle="-|>", color=color, lw=2.3, shrinkA=10, shrinkB=10, alpha=0.88),
                zorder=3,
            )

    # 3. Draw nodes (Depot vs visited stops vs unvisited stops)
    visit_order = {}
    for idx, stop in enumerate(route_plan.route_sequence[:-1]):
        if stop != route_plan.depot and stop not in visit_order:
            visit_order[stop] = idx

    for nid, pt in graph.nodes.items():
        if nid == route_plan.depot:
            ax.scatter(pt.x, pt.y, s=260, c="#c53030", marker="s", edgecolors="black", zorder=5, label="Depot")
            ax.text(pt.x, pt.y + 0.42, f"{nid}\n({pt.label})", fontsize=8.5, fontweight="bold", ha="center", va="bottom", zorder=6)
        elif nid in visit_order:
            ax.scatter(pt.x, pt.y, s=190, c="#2b6cb0", marker="o", edgecolors="black", zorder=5)
            ax.text(pt.x, pt.y + 0.40, f"#{visit_order[nid]} {nid}\n({pt.label})", fontsize=8, fontweight="bold", ha="center", va="bottom", zorder=6)
        else:
            ax.scatter(pt.x, pt.y, s=140, c="#a0aec0", marker="o", edgecolors="#4a5568", zorder=4)
            ax.text(pt.x, pt.y + 0.35, f"{nid} (no packed parcel)", fontsize=7.5, color="#4a5568", ha="center", va="bottom", zorder=5)

    seq_str = " -> ".join(route_plan.route_sequence)
    ax.set_title(
        f"Phase 3 Delivery Route Map (Total Distance: {route_plan.total_distance:.2f} km)\n{seq_str}",
        fontsize=10,
        fontweight="bold",
    )
    ax.set_xlabel("X Coordinate (km)")
    ax.set_ylabel("Y Coordinate (km)")
    ax.grid(True, linestyle=":", alpha=0.45)
    ax.margins(0.16)

    fig.tight_layout()
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)


def format_benchmark_summary(
    records: Sequence[BenchmarkRecord],
    sort_comparison: Dict[str, Dict[str, float]],
) -> str:
    """Format Phase 4 benchmark metrics into a readable comparison table."""
    lines = [
        "=" * 96,
        "PHASE 4: PERFORMANCE TESTING & ALGORITHM SCALABILITY SUMMARY",
        "=" * 96,
        f"{'Dataset':<9} {'Parcels':>7} {'Nodes':>6} {'Edges':>6} {'Cap':>5} {'Packed':>6} "
        f"{'Sort(ms)':>9} {'DP(ms)':>9} {'Dijk(ms)':>9} {'TSP(ms)':>8} {'Total(ms)':>10}",
        "-" * 96,
    ]
    for r in records:
        lines.append(
            f"{r.dataset_name:<9} {r.num_parcels:>7} {r.num_nodes:>6} {r.num_edges:>6} "
            f"{r.capacity:>5} {r.selected_count:>6} {r.sort_ms:>9.4f} {r.knapsack_ms:>9.4f} "
            f"{r.dijkstra_ms:>9.4f} {r.tsp_ms:>8.4f} {r.total_ms:>10.4f}"
        )
    lines.append("-" * 96)
    lines.append("Sorting Comparison (Merge Sort vs Quick Sort):")
    for r in records:
        sc = sort_comparison[r.dataset_name]
        lines.append(
            f"  {r.dataset_name:<9} (N={r.num_parcels:>3}): "
            f"Merge Sort = {sc['merge_sort_ms']:.4f} ms | Quick Sort = {sc['quick_sort_ms']:.4f} ms"
        )
    lines.append("=" * 96)
    return "\n".join(lines)
