# CourierIQ — Intelligent Courier Planning & Optimization System

**BCA Capstone Project | Design and Analysis of Algorithms (DAA) | Full-Stack Python Website**

CourierIQ is a full-stack intelligent courier planning and route optimization **website** built with a **FastAPI** backend and a modern dark-themed **HTML5 / CSS3 / JavaScript + Plotly.js** frontend. It demonstrates real, from-scratch implementations of classical DAA algorithms across all five project phases: problem design, sorting, 0/1 Knapsack Dynamic Programming, weighted graph construction, Dijkstra's shortest-path algorithm, Nearest Neighbor TSP approximation, empirical performance benchmarking, and automated PDF reporting.

---

## Features & Rubric Coverage

- **Phase 1 — Problem Design & Planning**: Complete entity modeling (`Parcel`, `DeliveryLocation`, `Vehicle`), system architecture, workflow flowchart, data structure analysis, and algorithm justifications.
- **Phase 2 — Package Prioritization & Box Filling**:
  - **Merge Sort** (from scratch) prioritizing parcels by earliest deadline, higher priority, and lighter weight.
  - **0/1 Knapsack Dynamic Programming** (from scratch) maximizing priority/value without ever exceeding vehicle weight capacity, complete with 2D DP heatmap, numeric DP matrix, and backtracking trace.
- **Phase 3 — Route Maker & Graph Processing**:
  - **Weighted Euclidean Graph** (`k-NN` connected graph or `Complete` graph) built from 2D sample coordinates.
  - **Dijkstra's Shortest-Path Algorithm** (from scratch using `heapq` binary min-heap) with step-by-step vertex settlement log and interactive shortest-path highlighter.
  - **Nearest Neighbor TSP Approximation** computing an ordered delivery tour starting and ending at the depot, with explicit explanation of heuristic approximation limits.
- **Phase 4 — Performance Testing & Optimization**: Automated multi-trial benchmarking using `time.perf_counter()` across **10, 50, 100, 250, and 500 parcels** (and **5 to 50 locations**), exported to CSV with Matplotlib and Plotly charts.
- **Phase 5 — Final Report & Demonstration**: Built-in 19-section documentation portal and one-click downloadable PDF report (`reports/CourierIQ_Project_Report.pdf`).
- **Full-Stack Web UI**: Responsive dark navy/cyan SaaS interface with modal CRUD forms, live search & multi-filter, CSV import/export, JSON plan export, and toast feedback.

---

## Project Structure

```text
CourierIQ/
├── app.py                        # Website launcher (runs Uvicorn on port 8000)
├── server.py                     # FastAPI REST API & static website server
├── run_pipeline.py               # CLI pipeline runner, benchmarks & PDF generator
├── config.py                     # Central configuration constants & paths
├── requirements.txt              # Python package dependencies
├── README.md                     # Project documentation
│
├── static/
│   ├── index.html                # 10-section responsive web portal
│   ├── css/styles.css            # Dark navy/cyan theme styling
│   └── js/app.js                 # Frontend state, REST calls, Plotly.js charts
│
├── algorithms/
│   ├── __init__.py
│   ├── sorting.py                # Merge Sort from scratch (O(n log n))
│   ├── knapsack.py               # 0/1 Knapsack Dynamic Programming (O(nW))
│   ├── graph.py                  # Weighted Euclidean graph builder (k-NN / Complete)
│   ├── dijkstra.py               # Custom min-heap Dijkstra's algorithm
│   └── tsp.py                    # Nearest Neighbor TSP approximation
│
├── modules/
│   ├── __init__.py
│   ├── models.py                 # Dataclasses for Parcel, Location, Vehicle, Results
│   ├── parcel_manager.py         # Validation, CRUD, search/filter, CSV & JSON I/O
│   ├── route_planner.py          # 5-stage pipeline orchestrator
│   ├── performance.py            # Multi-trial benchmarking & Matplotlib diagrams
│   ├── documentation.py          # Phase 1 & 5 pseudocode, complexity & notes
│   └── report_generator.py       # ReportLab 19-section PDF compiler
│
├── data/
│   ├── parcels.csv               # 22 realistic sample parcels
│   ├── locations.csv             # 1 depot + 10 delivery locations (sample X/Y coords)
│   └── config_default.json       # Default vehicle & algorithm configuration
│
├── tests/
│   ├── test_sorting.py
│   ├── test_knapsack.py
│   ├── test_dijkstra.py
│   ├── test_tsp.py
│   └── test_integration.py
│
└── reports/
    ├── performance_results.csv
    ├── location_performance_results.csv
    ├── CourierIQ_Project_Report.pdf
    └── charts/
```

---

## Installation Instructions

1. Navigate to the `CourierIQ` directory:
   ```bash
   cd CourierIQ
   ```
2. Create and activate a virtual environment (or use the included `.venv`):
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .\.venv\Scripts\Activate.ps1
   # Linux/macOS:
   source .venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

---

## How to Run the Website

### 1. Launch the CourierIQ Website
```bash
python app.py
```
Then open **http://127.0.0.1:8000** in any browser (or pass `--port 8080` to customize the port).

### 2. Run CLI Pipeline, Benchmarks & PDF Report Generation
```bash
python run_pipeline.py
```
Optional flags:
```bash
python run_pipeline.py --capacity 25 --depot "Central Depot" --trials 5
python run_pipeline.py --skip-benchmarks
```

---

## Testing Instructions

Run the complete automated test suite (algorithms, CSV I/O, PDF report, and FastAPI website API) using `pytest`:
```bash
pytest -v
```

---

## Algorithm Complexity Summary

| Stage | Algorithm | Time Complexity | Space Complexity | Notes |
|---|---|---|---|---|
| Parcel Sorting | Merge Sort | `O(n log n)` | `O(n)` | Stable, deterministic multi-key sort |
| Parcel Selection | 0/1 Knapsack DP | `O(n * W)` | `O(n * W)` | `W = floor(capacity * 10)` |
| Graph Construction | k-NN / Complete | `O(V^2)` | `O(V + E)` | Euclidean X/Y sample coordinates |
| Shortest Path | Dijkstra (Min-Heap) | `O((V + E) log V)` | `O(V)` | Implemented from scratch via `heapq` |
| Delivery Tour | Nearest Neighbor TSP | `O(S * (V + E) log V)` | `O(V)` | Greedy heuristic; not guaranteed optimal |

---

## Note on Coordinates
Delivery location coordinates (`x`, `y`) are synthetic 2D map units used solely for Euclidean distance computation and visual route plotting. They do not represent real-world GPS coordinates or road-network travel distances.
