# Phase 1: Courier Problem Design and Planning

## 1. Problem Formulation & Clarity

An intelligent courier dispatch hub receives a batch of $n$ customer parcels and operates a single delivery vehicle of maximum weight capacity $W$ (kg) stationed at a central **Depot**. For each trip, the planner must decide:

1. **Which parcels to load** so total weight $\sum_{p \in S} w_p \le W$ while prioritizing urgent deadlines and maximizing total delivery value $\sum_{p \in S} v_p$.
2. **In what order to visit the delivery points** of the selected parcels across a weighted road network $G = (V, E)$, starting at `Depot`, visiting every active customer stop at least once, and returning to `Depot` with minimal total travel distance.

Because exact route optimization (Traveling Salesperson Problem, TSP) is NP-hard and capacity selection (0/1 Knapsack) is weakly NP-hard, the system decomposes planning into four deterministic, complementary algorithmic stages.

---

## 2. Data Design

### 2.1 Parcel Attributes (`courier_planner/models.py`)

| Attribute | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `parcel_id` | `str` | Unique ID (e.g., `"P01"`) | Tracking and DP backtracking |
| `destination` | `str` | Must exist in `DeliveryGraph.nodes` | Links packed parcel to a graph stop |
| `weight` | `int` | $w_p > 0$ (kg) | Capacity constraint in 0/1 Knapsack DP |
| `priority` | `int` | $1 \le \text{priority} \le 5$ | Urgency tier (5 = critical) |
| `deadline` | `float` | $d_p > 0$ (hours) | Primary sorting key (earliest deadline first) |
| `value` | `int` | $v_p \ge 0$ | Objective reward maximized by Knapsack DP |
| `description` | `str` | Optional label | Human-readable trace & report output |

### 2.2 Delivery Points & Graph Format (`courier_planner/graph.py`)

- **Nodes (`DeliveryPoint`)**: Each location holds `(node_id, label, x, y)` where `(x, y)` provides 2D coordinates (km) for route map visualization. Node `"Depot"` serves as the origin and return hub.
- **Graph Representation**: **Weighted Adjacency List** (`Dict[str, List[Tuple[str, float]]]`), chosen over an adjacency matrix for $O(V + E)$ memory efficiency on sparse road networks.
- **Edges**: Bidirectional (or directed) roads with non-negative weights (`weight >= 0.0`, km). Some direct edges are longer than multi-hop arterial roads so shortest-path routing provides tangible savings.

---

## 3. Algorithm Selection & Justification

| Stage | Algorithm Selected | Complexity | Suitability & Justification |
| :--- | :--- | :--- | :--- |
| **1. Parcel Prioritization** | **Merge Sort** (`merge_sort_parcels`) | Time: $O(n \log n)$ worst-case<br>Space: $O(n)$ | Guaranteed $O(n \log n)$ regardless of input order and **stable**, preserving secondary tie-breakers (`priority`, `value`, `parcel_id`) when deadlines match. Quick Sort is also implemented for Phase 4 benchmarking. |
| **2. Box Filling** | **0/1 Knapsack DP** (`solve_knapsack_dp`) | Time: $O(n \cdot W)$<br>Space: $O(n \cdot W)$ | Guarantees the **globally optimal** parcel subset for integer capacity $W$, unlike greedy heuristics (by weight or value/weight ratio) which can leave capacity under-utilized or miss better combinations. Retaining `dp[i][w]` enables exact backtracking and tabular proof. |
| **3. Shortest Paths** | **Dijkstra's Algorithm** (`DeliveryGraph.dijkstra`) | Time: $O((V + E) \log V)$ per source<br>Space: $O(V)$ | Road distances are strictly non-negative, making binary min-heap Dijkstra optimal for finding exact shortest paths and predecessor chains between `Depot` and all active customer stops. |
| **4. Route Ordering** | **Nearest-Neighbor TSP** (`nearest_neighbor_tsp`) | Time: $O(k^2)$ over $k$ stops<br>Space: $O(k)$ | Exact TSP ($O(k!)$ or Held-Karp $O(k^2 2^k)$) grows exponentially with stops. Nearest-Neighbor constructs a valid tour in $O(k^2)$ over the Dijkstra distance matrix while expanding every leg into physical road hops. |

---

## 4. End-to-End Integration Architecture

```mermaid
flowchart LR
    A["Input: Parcel List + Capacity W + Road Graph G(V, E)"] --> B["Phase 2A: Merge Sort<br/>Order by deadline asc, priority desc"]
    B --> C["Phase 2B: 0/1 Knapsack DP<br/>Select optimal parcel subset <= W"]
    C --> D["Extract Unique Active Stops<br/>S_stops = {Depot} U {p.destination}"]
    D --> E["Phase 3A: Dijkstra's Algorithm<br/>All-pairs shortest distances & paths over S_stops"]
    E --> F["Phase 3B: Nearest-Neighbor TSP<br/>Greedy tour starting & ending at Depot"]
    F --> G["Output: Packing Plan + Ordered Route + Road Hops + Metrics"]
```

### How the Four Algorithms Collaborate
1. **Merge Sort** orders parcels deterministically by urgency (`deadline` ascending, `priority` descending) so DP tie-breaking and reporting reflect operational priorities.
2. **0/1 Knapsack DP** selects the highest-value feasible subset of parcels within vehicle capacity `W`, automatically deferring remaining items to subsequent trips.
3. **Dijkstra's Algorithm** computes exact road-network distances and hop paths among only the unique destinations present in the packed parcels plus `Depot` (avoiding wasted visits to unloaded zones).
4. **Nearest-Neighbor TSP** sequences those active stops into a single closed tour (`Depot -> ... -> Depot`) using the Dijkstra shortest-path matrix, outputting both the stop sequence and the full physical path per leg.
