# Phase 4 & 5: Performance Testing, Optimization, and Final Report

## 1. Executive Summary

The **Intelligent Courier Planning System** integrates four foundational algorithmic paradigms into one cohesive Python prototype (`courier_planner/`):

1. **Merge Sort** (`merge_sort_parcels`): Orders incoming parcels deterministically by earliest delivery deadline, then highest priority.
2. **0/1 Knapsack Dynamic Programming** (`solve_knapsack_dp`): Selects the optimal parcel subset maximizing delivery value within vehicle weight capacity.
3. **Dijkstra's Algorithm** (`DeliveryGraph.dijkstra`): Computes exact shortest paths and predecessor chains across a weighted customer road network.
4. **Nearest-Neighbor TSP Approximation** (`nearest_neighbor_tsp`): Sequences active delivery stops into a closed tour starting and ending at `Depot`.

All 12 automated tests in `tests/test_courier_planner.py` pass, verifying sorting stability, exact DP optimality against brute-force enumeration, Dijkstra shortest-path selection, TSP tour completeness, and multi-scale pipeline execution.

---

## 2. Phase 2 & 3 Demonstration Results (Curated Case Study)

Running `main.py --demo` on the canonical 7-node, 12-edge delivery network (`Depot` + `Zone_A` through `Zone_F`) with 10 parcels and vehicle capacity $W = 20\text{ kg}$ produces the full trace saved in `outputs/demo_trace.txt`.

### 2.1 Phase 2A — Parcel Prioritization (Merge Sort)

Parcels are sorted stably by `(deadline ascending, priority descending, value descending, parcel_id ascending)`:

| Order | Parcel ID | Destination | Weight (kg) | Priority | Deadline (h) | Value | Description |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| 1 | `P03` | `Zone_B` | 5 | 5 | 1.5 | 52 | Legal Docs |
| 2 | `P01` | `Zone_A` | 4 | 5 | 2.0 | 45 | Medical Kit |
| 3 | `P07` | `Zone_C` | 2 | 5 | 2.0 | 30 | Express Mail |
| 4 | `P05` | `Zone_E` | 3 | 4 | 2.5 | 34 | Lab Samples |
| 5 | `P02` | `Zone_C` | 6 | 4 | 3.0 | 58 | Server Parts |
| 6 | `P09` | `Zone_F` | 4 | 4 | 4.0 | 44 | Avionics |
| 7 | `P10` | `Zone_D` | 3 | 3 | 4.5 | 28 | Home Goods |
| 8 | `P04` | `Zone_D` | 7 | 3 | 5.0 | 48 | Retail Box |
| 9 | `P06` | `Zone_F` | 8 | 2 | 6.5 | 55 | Machinery |
| 10 | `P08` | `Zone_A` | 5 | 2 | 7.0 | 25 | Office Supply |

### 2.2 Phase 2B — Optimal Box Filling (0/1 Knapsack DP)

Using the bottom-up recurrence $dp[i][w] = \max(dp[i-1][w], dp[i-1][w - w_i] + v_i)$ on the sorted list:

- **Selected Parcels (5 / 10)**: `P03` (`Zone_B`), `P01` (`Zone_A`), `P07` (`Zone_C`), `P05` (`Zone_E`), `P02` (`Zone_C`)
- **Total Weight Packed**: **20 / 20 kg (100.0% capacity utilization)**
- **Optimal Total Value**: **219** (verified identical to exhaustive brute-force enumeration in `TestKnapsackDP.test_dp_matches_brute_force_on_sample_dataset`)
- **Deferred to Next Trip**: `P09`, `P10`, `P04`, `P06`, `P08`
- **Active Delivery Stops**: `Zone_A`, `Zone_B`, `Zone_C`, `Zone_E` (`Zone_D` and `Zone_F` have no packed parcels and are rightly skipped on this trip)

> The complete `11 x 21` DP table `dp[item][capacity]` is recorded in `outputs/demo_trace.txt`.

### 2.3 Phase 3 — Shortest Paths (Dijkstra) & Delivery Route (Nearest-Neighbor TSP)

Dijkstra's Algorithm runs from `Depot` and each of the 4 active zones to produce the shortest-path distance matrix (km):

| From \ To | `Depot` | `Zone_B` | `Zone_A` | `Zone_C` | `Zone_E` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `Depot` | 0.00 | 4.50 | 2.50 | **5.50** | 4.00 |
| `Zone_B` | 4.50 | 0.00 | 6.20 | 3.20 | 5.50 |
| `Zone_A` | 2.50 | 6.20 | 0.00 | 3.00 | 6.50 |
| `Zone_C` | **5.50** | 3.20 | 3.00 | 0.00 | 8.70 |
| `Zone_E` | 4.00 | 5.50 | 6.50 | 8.70 | 0.00 |

Notice that Dijkstra discovers `Depot -> Zone_A -> Zone_C` (2.50 + 3.00 = **5.50 km**) instead of the slower direct road `Depot -> Zone_C` (7.50 km).

Applying **Nearest-Neighbor TSP** from `Depot`:
1. **Leg 1**: `Depot` $\to$ `Zone_A` (`2.50 km`)
2. **Leg 2**: `Zone_A` $\to$ `Zone_C` (`3.00 km`)
3. **Leg 3**: `Zone_C` $\to$ `Zone_B` (`3.20 km`)
4. **Leg 4**: `Zone_B` $\to$ `Zone_E` (`5.50 km`)
5. **Leg 5**: `Zone_E` $\to$ `Depot` (`4.00 km`)

- **Final Route Sequence**: `Depot -> Zone_A -> Zone_C -> Zone_B -> Zone_E -> Depot`
- **Total Tour Distance**: **18.20 km**

![Delivery Route Map](../outputs/route_map.png)

---

## 3. Phase 4 — Performance Testing & Algorithm Scaling

Multi-scale synthetic benchmarks were executed via `main.py --benchmark` across four dataset sizes (averaged over 3 repeats per scale, saved in `outputs/benchmark_results.csv`):

| Dataset | Parcels ($N$) | Nodes ($V$) | Edges ($E$) | Cap ($W$) | Packed | Active Stops ($k$) | Merge Sort (ms) | 0/1 Knapsack DP (ms) | Dijkstra All-Stops (ms) | NN-TSP (ms) | Total (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Small** | 15 | 8 | 23 | 25 | 9 | 5 | 0.0230 | 0.0456 | 0.0672 | 0.0064 | 0.1421 |
| **Medium** | 60 | 20 | 59 | 60 | 20 | 11 | 0.1090 | 0.3104 | 0.2998 | 0.0163 | 0.7355 |
| **Large** | 150 | 45 | 134 | 120 | 43 | 26 | 0.5389 | 2.0390 | 1.9169 | 0.0682 | 4.5630 |
| **X-Large** | 300 | 80 | 239 | 200 | 75 | 48 | 1.0073 | 7.0272 | 7.4283 | 0.1867 | 15.6495 |

### Sorting Comparison (Merge Sort vs. Quick Sort)

| Dataset | $N$ | Merge Sort (ms) | Quick Sort (ms) |
| :--- | :---: | :---: | :---: |
| Small | 15 | 0.0230 | 0.0177 |
| Medium | 60 | 0.1090 | 0.0873 |
| Large | 150 | 0.5389 | 0.3918 |
| X-Large | 300 | 1.0073 | 0.7215 |

![Runtime Scaling Chart](../outputs/runtime_chart.png)

### Key Observations from Phase 4
1. **Dominant Bottlenecks**: As input size grows from Small ($N=15, V=8$) to X-Large ($N=300, V=80$), **0/1 Knapsack DP** ($O(N \cdot W)$) and **Dijkstra All-Stops** ($O(k(V+E)\log V)$) account for **>92%** of total runtime (`7.03 ms` and `7.43 ms` out of `15.65 ms` at X-Large).
2. **Sorting Overhead is Small**: Merge Sort scales smoothly near $O(N \log N)$ (`0.023 ms` to `1.007 ms`). Quick Sort is ~25–30% faster in Python due to lower slice/allocation overhead, though Merge Sort remains preferable when guaranteed $O(N \log N)$ worst-case behavior and strict stability are required.
3. **TSP Heuristic Speed**: Nearest-Neighbor TSP takes under `0.2 ms` even at $k = 48$ active stops, proving its practicality compared to exact exponential TSP solvers.

---

## 4. Optimization Suggestions for Future Improvements

1. **2-Opt / Lin-Kernighan Route Refinement (Phase 3 TSP Quality)**
   - *Current behavior*: Nearest-Neighbor TSP is greedy and can produce crossing edges or a long final return leg back to `Depot`.
   - *Improvement*: Apply $O(k^2)$ **2-opt local search** after Nearest-Neighbor construction to swap crossing tour edges whenever total distance decreases, typically reducing tour length by 5–15% with negligible latency.
2. **Space-Optimized or Sparse-State Knapsack / Multi-Trip Bin Packing (Phase 2)**
   - *Current behavior*: Retaining the full `(n + 1) x (W + 1)` DP table costs $O(n \cdot W)$ memory and degrades if $W$ is expressed in grams (e.g., $W = 20{,}000$).
   - *Improvement*: Use Hirschberg-style divide-and-conquer or 1D rolling arrays when DP tables are not audited, scale weights by GCD, or extend to **multi-trip / multi-vehicle scheduling** so deferred parcels (`P09`, `P10`, `P04`, `P06`, `P08`) are automatically assigned to Trip 2+.
3. **A\* Search or Precomputed Road-Network Contraction (Phase 3 Graph)**
   - *Current behavior*: Dijkstra is re-run from each active stop on every planning call.
   - *Improvement*: On static city maps, precompute and cache all-pairs shortest paths or landmark-based **A\*** heuristics (using Euclidean coordinates `(x, y)` already stored on `DeliveryPoint`) to prune exploration during large-scale dispatch.
4. **Time-Window Constraint Enforcement**
   - *Improvement*: Track cumulative travel + service time along the TSP tour and penalize/reject routes that violate parcel `deadline` constraints (Vehicle Routing Problem with Time Windows, VRPTW).

---

## 5. Verification Summary

- **Automated Tests**: `uv run pytest -v` passed **12/12** tests across sorting, DP optimality vs. brute force, Dijkstra shortest-path correctness, TSP tour validity, and synthetic dataset integration.
- **Reproducibility Artifacts**:
  - Execution Trace: `outputs/demo_trace.txt`
  - Benchmark Data: `outputs/benchmark_results.csv` & `outputs/benchmark_summary.txt`
  - Visuals: `outputs/route_map.png` & `outputs/runtime_chart.png`
