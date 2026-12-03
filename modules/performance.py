"""Phase 4: Empirical Performance Benchmarking, Scaling Analysis & Matplotlib Visuals."""
from __future__ import annotations

import random
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd

from algorithms.dijkstra import dijkstra_shortest_paths
from algorithms.graph import build_graph
from algorithms.knapsack import solve_knapsack_dp
from algorithms.sorting import merge_sort_parcels
from algorithms.tsp import nearest_neighbor_tsp
from config import (
    BENCHMARK_LOCATION_SIZES,
    BENCHMARK_PARCEL_SIZES,
    BENCHMARK_TRIALS,
    CHARTS_DIR,
    LOCATION_BENCHMARK_FILE,
    PERFORMANCE_RESULTS_FILE,
    WEIGHT_SCALE,
)
from modules.models import DeliveryLocation, DeliveryPlan, Parcel


def generate_synthetic_locations(count: int, seed: int = 42) -> List[DeliveryLocation]:
    """Generate `count` synthetic 2D delivery locations including 1 Central Depot."""
    rng = random.Random(seed)
    locations = [
        DeliveryLocation(
            location_id="LOC-00",
            location_name="Central Depot",
            x=50.0,
            y=50.0,
            is_depot=True,
        )
    ]
    for i in range(1, count):
        locations.append(
            DeliveryLocation(
                location_id=f"LOC-{i:03d}",
                location_name=f"Zone-{i:03d}",
                x=round(rng.uniform(5.0, 95.0), 2),
                y=round(rng.uniform(5.0, 95.0), 2),
                is_depot=False,
            )
        )
    return locations


def generate_synthetic_parcels(
    count: int,
    location_names: List[str],
    seed: int = 42,
) -> List[Parcel]:
    """Generate `count` realistic synthetic parcels targeting `location_names`."""
    rng = random.Random(seed)
    delivery_targets = [name for name in location_names if name != "Central Depot"] or location_names
    parcels: List[Parcel] = []
    for i in range(1, count + 1):
        parcels.append(
            Parcel(
                parcel_id=f"SYN-{i:04d}",
                parcel_name=f"Synthetic Parcel {i}",
                destination=rng.choice(delivery_targets),
                weight=round(rng.uniform(0.5, 8.5), 1),
                deadline=rng.randint(1, 10),
                priority=rng.randint(1, 5),
                value=round(rng.uniform(500.0, 5000.0), 2),
                status="Pending",
            )
        )
    return parcels


def run_parcel_benchmarks(
    sizes: Optional[List[int]] = None,
    num_locations: int = 15,
    capacity: float = 40.0,
    trials: int = BENCHMARK_TRIALS,
    graph_mode: str = "knn",
    save_csv: bool = True,
    output_path: Path = PERFORMANCE_RESULTS_FILE,
) -> pd.DataFrame:
    """
    Benchmark all five algorithmic stages across varying parcel counts (10..500)
    using `time.perf_counter()` over `trials` independent trials per size.
    """
    parcel_sizes = sizes or list(BENCHMARK_PARCEL_SIZES)
    rows: List[Dict[str, float | int | str]] = []

    for n in parcel_sizes:
        sort_times: List[float] = []
        knap_times: List[float] = []
        graph_times: List[float] = []
        dijk_times: List[float] = []
        tsp_times: List[float] = []
        total_times: List[float] = []
        selected_counts: List[int] = []

        for trial in range(trials):
            locs = generate_synthetic_locations(num_locations, seed=100 + trial)
            loc_names = [l.location_name for l in locs]
            parcels = generate_synthetic_parcels(n, loc_names, seed=1000 * n + trial)

            t0 = time.perf_counter()
            sort_res = merge_sort_parcels(parcels)
            t1 = time.perf_counter()

            knap_res = solve_knapsack_dp(
                sort_res.sorted_parcels,
                capacity=capacity,
                scale=WEIGHT_SCALE,
                build_full_table=False,
            )
            t2 = time.perf_counter()

            graph, _ = build_graph(locs, mode=graph_mode, k=4)
            t3 = time.perf_counter()

            _ = dijkstra_shortest_paths(graph, "Central Depot", record_steps=False)
            t4 = time.perf_counter()

            targets = sorted({p.destination for p in knap_res.selected_parcels})
            _ = nearest_neighbor_tsp(graph, "Central Depot", targets, return_to_depot=True)
            t5 = time.perf_counter()

            sort_times.append((t1 - t0) * 1000.0)
            knap_times.append((t2 - t1) * 1000.0)
            graph_times.append((t3 - t2) * 1000.0)
            dijk_times.append((t4 - t3) * 1000.0)
            tsp_times.append((t5 - t4) * 1000.0)
            total_times.append((t5 - t0) * 1000.0)
            selected_counts.append(len(knap_res.selected_parcels))

        rows.append(
            {
                "parcel_count": n,
                "location_count": num_locations,
                "capacity_kg": capacity,
                "trials": trials,
                "avg_selected_parcels": round(float(np.mean(selected_counts)), 2),
                "sorting_ms": round(float(np.mean(sort_times)), 4),
                "knapsack_ms": round(float(np.mean(knap_times)), 4),
                "graph_ms": round(float(np.mean(graph_times)), 4),
                "dijkstra_ms": round(float(np.mean(dijk_times)), 4),
                "tsp_ms": round(float(np.mean(tsp_times)), 4),
                "total_ms": round(float(np.mean(total_times)), 4),
                "total_std_ms": round(float(np.std(total_times)), 4),
            }
        )

    df = pd.DataFrame(rows)
    if save_csv:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_path, index=False)
    return df


def run_location_benchmarks(
    location_counts: Optional[List[int]] = None,
    num_parcels: int = 100,
    capacity: float = 40.0,
    trials: int = BENCHMARK_TRIALS,
    graph_mode: str = "knn",
    save_csv: bool = True,
    output_path: Path = LOCATION_BENCHMARK_FILE,
) -> pd.DataFrame:
    """Benchmark graph construction, Dijkstra, and TSP scaling across vertex counts V."""
    loc_sizes = location_counts or list(BENCHMARK_LOCATION_SIZES)
    rows: List[Dict[str, float | int]] = []

    for v in loc_sizes:
        graph_times: List[float] = []
        dijk_times: List[float] = []
        tsp_times: List[float] = []
        edge_counts: List[int] = []

        for trial in range(trials):
            locs = generate_synthetic_locations(v, seed=300 + trial)
            loc_names = [l.location_name for l in locs]
            parcels = generate_synthetic_parcels(num_parcels, loc_names, seed=500 + trial)
            knap_res = solve_knapsack_dp(parcels, capacity=capacity, scale=WEIGHT_SCALE, build_full_table=False)
            targets = sorted({p.destination for p in knap_res.selected_parcels})

            t0 = time.perf_counter()
            graph, _ = build_graph(locs, mode=graph_mode, k=4)
            t1 = time.perf_counter()
            _ = dijkstra_shortest_paths(graph, "Central Depot", record_steps=False)
            t2 = time.perf_counter()
            _ = nearest_neighbor_tsp(graph, "Central Depot", targets, return_to_depot=True)
            t3 = time.perf_counter()

            graph_times.append((t1 - t0) * 1000.0)
            dijk_times.append((t2 - t1) * 1000.0)
            tsp_times.append((t3 - t2) * 1000.0)
            edge_counts.append(sum(len(adj) for adj in graph.values()) // 2)

        rows.append(
            {
                "location_count": v,
                "avg_edges": round(float(np.mean(edge_counts)), 1),
                "graph_ms": round(float(np.mean(graph_times)), 4),
                "dijkstra_ms": round(float(np.mean(dijk_times)), 4),
                "tsp_ms": round(float(np.mean(tsp_times)), 4),
            }
        )

    df = pd.DataFrame(rows)
    if save_csv:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_path, index=False)
    return df


def generate_performance_charts(
    parcel_df: pd.DataFrame,
    location_df: pd.DataFrame,
    charts_dir: Path = CHARTS_DIR,
) -> Dict[str, Path]:
    """Generate Matplotlib performance charts and save as high-DPI PNGs."""
    charts_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "figure.facecolor": "#ffffff",
            "axes.facecolor": "#f8fafc",
            "axes.edgecolor": "#cbd5e1",
            "axes.grid": True,
            "grid.color": "#e2e8f0",
            "font.size": 10,
        }
    )

    # 1. Parcel Scaling Chart
    parcel_chart = charts_dir / "parcel_scaling_chart.png"
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.5), dpi=160)

    x = parcel_df["parcel_count"]
    ax1.plot(x, parcel_df["sorting_ms"], marker="o", linewidth=2, color="#2563eb", label="Merge Sort O(n log n)")
    ax1.plot(x, parcel_df["knapsack_ms"], marker="s", linewidth=2, color="#0891b2", label="0/1 Knapsack DP O(nW)")
    ax1.plot(x, parcel_df["total_ms"], marker="^", linewidth=2.2, color="#0f172a", label="Total Pipeline")
    ax1.set_title("Runtime vs. Parcel Count (n)", fontweight="bold")
    ax1.set_xlabel("Number of Parcels (n)")
    ax1.set_ylabel("Mean Execution Time (ms)")
    ax1.legend(frameon=True, fontsize=8.5)

    bar_width = 0.55
    idx = np.arange(len(parcel_df))
    b1 = parcel_df["sorting_ms"].values
    b2 = parcel_df["knapsack_ms"].values
    b3 = (parcel_df["graph_ms"] + parcel_df["dijkstra_ms"] + parcel_df["tsp_ms"]).values
    ax2.bar(idx, b1, bar_width, label="Sorting", color="#3b82f6")
    ax2.bar(idx, b2, bar_width, bottom=b1, label="Knapsack DP", color="#06b6d4")
    ax2.bar(idx, b3, bar_width, bottom=b1 + b2, label="Graph + Dijkstra + TSP", color="#1e293b")
    ax2.set_xticks(idx)
    ax2.set_xticklabels([str(v) for v in x])
    ax2.set_title("Execution Time Breakdown by Stage", fontweight="bold")
    ax2.set_xlabel("Parcel Count (n)")
    ax2.set_ylabel("Execution Time (ms)")
    ax2.legend(frameon=True, fontsize=8.5)

    plt.tight_layout()
    fig.savefig(parcel_chart, bbox_inches="tight")
    plt.close(fig)

    # 2. Location Scaling Chart
    location_chart = charts_dir / "location_scaling_chart.png"
    fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=160)
    vx = location_df["location_count"]
    ax.plot(vx, location_df["graph_ms"], marker="o", linewidth=2, color="#3b82f6", label="Graph Construction")
    ax.plot(vx, location_df["dijkstra_ms"], marker="s", linewidth=2, color="#06b6d4", label="Dijkstra (1x from Depot)")
    ax.plot(vx, location_df["tsp_ms"], marker="^", linewidth=2.2, color="#0f172a", label="Nearest Neighbor TSP")
    ax.set_title("Graph & Routing Scaling vs. Delivery Location Count (V)", fontweight="bold")
    ax.set_xlabel("Number of Delivery Locations (V)")
    ax.set_ylabel("Mean Execution Time (ms)")
    ax.legend(frameon=True)
    plt.tight_layout()
    fig.savefig(location_chart, bbox_inches="tight")
    plt.close(fig)

    return {
        "parcel_scaling_chart": parcel_chart,
        "location_scaling_chart": location_chart,
    }


def generate_documentation_diagrams(
    locations: List[DeliveryLocation],
    sample_plan: DeliveryPlan,
    charts_dir: Path = CHARTS_DIR,
) -> Dict[str, Path]:
    """Generate clean Architecture, Flowchart, and Route Snapshot PNGs for Phase 1 & 5."""
    charts_dir.mkdir(parents=True, exist_ok=True)

    # 1. System Architecture Diagram
    arch_path = charts_dir / "architecture_diagram.png"
    fig, ax = plt.subplots(figsize=(10.5, 4.8), dpi=160)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 60)
    ax.axis("off")

    boxes = [
        (4, 42, 92, 13, "#0f172a", "#38bdf8", "PRESENTATION LAYER (HTML/CSS/JS Website + FastAPI REST API + Plotly.js)\nDashboard | Parcel CRUD | Sorting | Knapsack DP | Graph | Dijkstra | TSP | Performance | PDF Docs"),
        (4, 24, 44, 13, "#1e293b", "#60a5fa", "APPLICATION MODULES\nparcel_manager.py  |  route_planner.py\nperformance.py  |  report_generator.py"),
        (52, 24, 44, 13, "#1e293b", "#22d3ee", "CORE DAA ALGORITHMS (From Scratch)\nMerge Sort  |  0/1 Knapsack DP\nEuclidean Graph  |  Dijkstra  |  NN-TSP"),
        (4, 5, 92, 13, "#0b1120", "#94a3b8", "DATA & REPORTING LAYER\nCSV Datasets (parcels.csv, locations.csv)  |  JSON Configs  |  Benchmark CSVs  |  ReportLab PDF"),
    ]
    for x, y, w, h, fc, ec, text in boxes:
        rect = mpatches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6,rounding_size=1.5", facecolor=fc, edgecolor=ec, linewidth=1.8)
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", color="#f8fafc", fontsize=8.8, fontweight="bold")

    for ax_x in (26, 74):
        ax.annotate("", xy=(ax_x, 37.5), xytext=(ax_x, 41.5), arrowprops=dict(arrowstyle="<->", color="#38bdf8", lw=1.6))
        ax.annotate("", xy=(ax_x, 18.5), xytext=(ax_x, 23.5), arrowprops=dict(arrowstyle="<->", color="#38bdf8", lw=1.6))
    ax.annotate("", xy=(51.5, 30.5), xytext=(48.5, 30.5), arrowprops=dict(arrowstyle="<->", color="#22d3ee", lw=1.6))

    ax.set_title("CourierIQ Layered System Architecture", fontsize=12, fontweight="bold", color="#0f172a", pad=8)
    fig.savefig(arch_path, bbox_inches="tight")
    plt.close(fig)

    # 2. Algorithmic Workflow Flowchart
    flow_path = charts_dir / "flowchart_diagram.png"
    fig, ax = plt.subplots(figsize=(11.0, 2.8), dpi=160)
    ax.set_xlim(0, 105)
    ax.set_ylim(0, 24)
    ax.axis("off")

    steps = [
        ("1. Input Data", "CSV / UI Parcels\n& Locations"),
        ("2. Parcel Sorting", "Merge Sort\nO(n log n)"),
        ("3. Knapsack DP", "0/1 Selection\nO(n * W)"),
        ("4. Graph Build", "Euclidean Graph\nO(V^2)"),
        ("5. Dijkstra", "Shortest Paths\nO((V+E)logV)"),
        ("6. NN-TSP", "Route Sequence\nApproximation"),
        ("7. Output Plan", "Route, Load,\nPDF & Charts"),
    ]
    x_pos = 1.5
    box_w = 12.8
    gap = 2.0
    for idx, (title, sub) in enumerate(steps):
        fc = "#0f172a" if idx in (0, 6) else "#1e3a5f"
        ec = "#06b6d4" if idx in (2, 4, 5) else "#3b82f6"
        rect = mpatches.FancyBboxPatch((x_pos, 5), box_w, 13, boxstyle="round,pad=0.3,rounding_size=1.2", facecolor=fc, edgecolor=ec, linewidth=1.6)
        ax.add_patch(rect)
        ax.text(x_pos + box_w / 2, 14.0, title, ha="center", va="center", color="#ffffff", fontsize=8.2, fontweight="bold")
        ax.text(x_pos + box_w / 2, 8.8, sub, ha="center", va="center", color="#cbd5e1", fontsize=7.2)
        if idx < len(steps) - 1:
            ax.annotate("", xy=(x_pos + box_w + gap - 0.2, 11.5), xytext=(x_pos + box_w + 0.2, 11.5), arrowprops=dict(arrowstyle="->", color="#0284c7", lw=1.8))
        x_pos += box_w + gap

    ax.set_title("CourierIQ End-to-End Algorithmic Workflow", fontsize=11.5, fontweight="bold", color="#0f172a", pad=4)
    fig.savefig(flow_path, bbox_inches="tight")
    plt.close(fig)

    # 3. Sample Route Visual Output Snapshot
    route_path = charts_dir / "sample_route_snapshot.png"
    loc_map = {l.location_name: l for l in locations}
    fig, ax = plt.subplots(figsize=(8.0, 5.2), dpi=160)
    fig.patch.set_facecolor("#0b1120")
    ax.set_facecolor("#0f172a")

    seen: set[tuple[str, str]] = set()
    for u, nbrs in sample_plan.graph.items():
        for v in nbrs:
            pair = tuple(sorted((u, v)))
            if pair in seen:
                continue
            seen.add(pair)
            ax.plot([loc_map[u].x, loc_map[v].x], [loc_map[u].y, loc_map[v].y], color="#334155", linewidth=0.9, alpha=0.5, zorder=1)

    for seg in sample_plan.tsp.segments:
        path = seg.via_path or [seg.from_node, seg.to_node]
        xs = [loc_map[n].x for n in path]
        ys = [loc_map[n].y for n in path]
        ax.plot(xs, ys, color="#22d3ee", linewidth=2.5, zorder=2)

    depot_name = sample_plan.vehicle.starting_depot
    for loc in locations:
        if loc.location_name == depot_name:
            ax.scatter([loc.x], [loc.y], s=180, marker="D", color="#06b6d4", edgecolors="#ffffff", linewidths=1.5, zorder=4)
            ax.text(loc.x, loc.y + 2.8, f"DEPOT: {loc.location_name}", color="#22d3ee", fontsize=8.5, fontweight="bold", ha="center")
        elif loc.location_name in sample_plan.target_destinations:
            ax.scatter([loc.x], [loc.y], s=95, color="#3b82f6", edgecolors="#bfdbfe", linewidths=1.2, zorder=3)
            ax.text(loc.x, loc.y + 2.3, loc.location_name, color="#f8fafc", fontsize=7.8, ha="center")
        else:
            ax.scatter([loc.x], [loc.y], s=55, color="#475569", zorder=3)
            ax.text(loc.x, loc.y + 2.0, loc.location_name, color="#94a3b8", fontsize=7.2, ha="center")

    ax.set_title(
        f"Sample Delivery Tour (Capacity {sample_plan.vehicle.max_capacity:.1f} kg | Distance {sample_plan.tsp.total_distance:.2f} units)",
        color="#f8fafc",
        fontsize=10.5,
        fontweight="bold",
    )
    ax.set_xlabel("X Coordinate (Sample Units)", color="#cbd5e1")
    ax.set_ylabel("Y Coordinate (Sample Units)", color="#cbd5e1")
    ax.tick_params(colors="#94a3b8")
    ax.grid(color="#1e293b", linestyle="--", linewidth=0.6)
    plt.tight_layout()
    fig.savefig(route_path, bbox_inches="tight")
    plt.close(fig)

    return {
        "architecture_diagram": arch_path,
        "flowchart_diagram": flow_path,
        "sample_route_snapshot": route_path,
    }
