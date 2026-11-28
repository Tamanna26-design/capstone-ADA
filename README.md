# Intelligent Courier Planning System (Capstone)

A modular Python prototype that generates an **optimized vehicle packing plan** and an **ordered delivery route** from a batch of parcels and a weighted customer road network.

## Algorithm Pipeline

1. **Phase 1 — Problem & Data Design** ([docs/PHASE1_DESIGN.md](docs/PHASE1_DESIGN.md))
   - Structured dataclasses (`Parcel`, `DeliveryPoint`, `PackingPlan`, `RoutePlan`) and weighted adjacency-list graph.
2. **Phase 2 — Package Prioritization & Box Filling**
   - **Merge Sort** ([courier_planner/sorting.py](courier_planner/sorting.py)): Stable $O(n \log n)$ sorting by earliest deadline and highest priority (with Quick Sort included for comparison).
   - **0/1 Knapsack DP** ([courier_planner/knapsack.py](courier_planner/knapsack.py)): Exact bottom-up dynamic programming ($O(n \cdot W)$) with full DP table generation and backtracking.
3. **Phase 3 — Route Maker & Graph Processing**
   - **Dijkstra's Algorithm** ([courier_planner/graph.py](courier_planner/graph.py)): Min-heap shortest paths ($O((V + E) \log V)$) and path reconstruction across active stops.
   - **Nearest-Neighbor TSP Approximation** ([courier_planner/routing.py](courier_planner/routing.py)): Closed-tour heuristic ($O(k^2)$) starting and ending at `Depot`.
4. **Phase 4 — Performance Testing & Optimization** ([courier_planner/benchmarks.py](courier_planner/benchmarks.py))
   - Multi-scale benchmarking (`Small`, `Medium`, `Large`, `X-Large`), CSV export, runtime scaling chart, and Merge vs Quick Sort comparison.
5. **Phase 5 — Final Report & Demonstration** ([docs/FINAL_REPORT.md](docs/FINAL_REPORT.md))
   - Complete explanation of results, trace evidence, visualizations, and optimization roadmap.

## Project Structure

```text
cap aad/
├── courier_planner/
│   ├── __init__.py
│   ├── models.py        # Parcel, DeliveryPoint, PackingPlan, RoutePlan, BenchmarkRecord
│   ├── sorting.py       # Merge Sort & Quick Sort
│   ├── knapsack.py      # 0/1 Knapsack DP + DP table formatter
│   ├── graph.py         # DeliveryGraph + Dijkstra + path reconstruction
│   ├── routing.py       # Nearest-Neighbor TSP approximation
│   ├── planner.py       # End-to-end pipeline & formatted report generator
│   ├── datasets.py      # Curated sample dataset & synthetic multi-scale generator
│   └── benchmarks.py    # Phase 4 benchmarking & matplotlib chart generation
├── docs/
│   ├── PHASE1_DESIGN.md # Phase 1 design & architecture
│   └── FINAL_REPORT.md  # Phase 4 & 5 analysis, traces, and charts
├── tests/
│   └── test_courier_planner.py
├── outputs/             # Generated traces, CSV benchmarks, and PNG charts
├── main.py              # CLI entry point
└── pyproject.toml
```

## Quick Start

```powershell
# Install dependencies (Python >= 3.10)
uv sync

# Run full demo (Phases 1-3) and scalability benchmarks (Phase 4)
uv run python main.py --all

# Run only the curated demo with custom capacity or sorting rule
uv run python main.py --demo --capacity 20 --sort-by deadline_then_priority

# Run automated unit & integration tests
uv run pytest -v
```
