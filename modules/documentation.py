"""Structured Phase 1 & Phase 5 academic documentation content for CourierIQ."""
from __future__ import annotations

from typing import Dict, List

PHASE1_PROBLEM_DESIGN: Dict[str, object] = {
    "problem_statement": (
        "Last-mile courier operations face two tightly coupled combinatorial optimization challenges: "
        "(1) selecting the highest-value, deadline-critical subset of parcels without exceeding vehicle "
        "carrying capacity, and (2) determining an efficient delivery route across geographically distributed "
        "customer locations starting from and returning to a central depot. Solving both problems manually "
        "leads to SLA breaches, underutilized vehicle capacity, and excessive travel distance."
    ),
    "objectives": [
        "Prioritize incoming parcels deterministically by delivery deadline, priority level, and weight using Merge Sort.",
        "Maximize total priority and parcel value within strict vehicle capacity using bottom-up 0/1 Knapsack Dynamic Programming.",
        "Model delivery locations and depot as an undirected weighted Euclidean graph.",
        "Compute exact single-source shortest paths from the depot using a custom binary-heap implementation of Dijkstra's Algorithm.",
        "Construct a complete delivery tour using the Nearest Neighbor TSP approximation heuristic and report exact segment distances.",
        "Benchmark empirical execution times across 10 to 500 parcels and compare observed growth against theoretical complexities.",
    ],
    "io_specifications": [
        {
            "stage": "Parcel Input",
            "input": "CSV / UI entries (parcel_id, parcel_name, destination, weight, deadline, priority, value, status)",
            "output": "Validated List[Parcel] objects",
        },
        {
            "stage": "Location Input",
            "input": "CSV / UI entries (location_id, location_name, x, y, is_depot)",
            "output": "Validated List[DeliveryLocation] vertices",
        },
        {
            "stage": "Parcel Sorting",
            "input": "Unsorted List[Parcel]",
            "output": "Sorted List[Parcel], comparison count, Merge Sort runtime (ms)",
        },
        {
            "stage": "Knapsack DP",
            "input": "Sorted parcels, vehicle max_capacity (kg), scale=10",
            "output": "Selected & rejected parcels, total load <= capacity, 2D DP table, backtrack log",
        },
        {
            "stage": "Graph & Dijkstra",
            "input": "Locations, topology mode ('knn' or 'complete'), starting depot",
            "output": "Weighted adjacency dict, shortest distances, predecessor tree, path table",
        },
        {
            "stage": "TSP Route Planner",
            "input": "Weighted graph, depot, unique destinations of selected parcels",
            "output": "Ordered visit sequence, segment distances, total tour distance",
        },
    ],
    "data_structures": [
        ("Parcel / DeliveryLocation / Vehicle (Dataclasses)", "Typed domain records encapsulating entity attributes cleanly."),
        ("List[Parcel]", "Dynamic array storing parcel records for divide-and-conquer Merge Sort slicing."),
        ("2D List[List[float]] & List[bytearray]", "DP state table storing optimal primary/secondary scores and selection bits in O(n*W) memory."),
        ("Adjacency Dictionary (Dict[str, Dict[str, float]])", "Sparse/dense weighted graph representation giving O(1) neighbor lookup."),
        ("Binary Min-Heap (heapq)", "Priority queue extracting the minimum-distance frontier vertex in O(log V) inside Dijkstra."),
        ("Hash Set (set[str]) & Predecessor Map (Dict[str, str])", "O(1) membership tracking for visited/unvisited stops and path reconstruction."),
    ],
    "algorithm_justifications": [
        (
            "Merge Sort vs. Insertion/Bubble Sort",
            "Bubble and Insertion Sort degrade to O(n^2) on large parcel batches. Merge Sort guarantees O(n log n) worst-case "
            "runtime and stability, preserving relative ordering cleanly across multi-key tie-breakers.",
        ),
        (
            "0/1 Knapsack DP vs. Greedy Fractional Knapsack",
            "Parcels are indivisible (cannot deliver half a parcel). Greedy value-per-kg heuristics fail on 0/1 constraints "
            "(e.g., missing optimal combinations that tightly pack capacity), whereas 0/1 Knapsack DP guarantees the mathematically optimal subset.",
        ),
        (
            "Dijkstra (Min-Heap) vs. Bellman-Ford / Floyd-Warshall",
            "Euclidean distances are strictly non-negative, allowing Dijkstra to compute single-source shortest paths in O((V + E) log V) "
            "rather than Bellman-Ford's O(V*E) or Floyd-Warshall's O(V^3).",
        ),
        (
            "Nearest Neighbor TSP vs. Exact Held-Karp / Brute Force",
            "Exact TSP is NP-hard: brute force is O(V!) and Held-Karp DP is O(V^2 * 2^V), infeasible beyond ~15-20 stops. "
            "Nearest Neighbor runs in polynomial O(V^2) time (after pairwise Dijkstra) and yields a practical real-time approximation.",
        ),
    ],
}

PSEUDOCODE_BLOCKS: Dict[str, str] = {
    "Merge Sort (Parcel Prioritization)": """ALGORITHM MergeSortParcels(A[0..n-1])
  IF n <= 1 THEN RETURN A
  mid <- floor(n / 2)
  Left  <- MergeSortParcels(A[0..mid-1])
  Right <- MergeSortParcels(A[mid..n-1])
  RETURN Merge(Left, Right)

FUNCTION Key(p):
  RETURN (p.deadline, -p.priority, p.weight, p.parcel_id)

FUNCTION Merge(L, R):
  result <- []
  i <- 0; j <- 0
  WHILE i < len(L) AND j < len(R) DO
    IF Key(L[i]) <= Key(R[j]) THEN
      append L[i] to result; i <- i + 1
    ELSE
      append R[j] to result; j <- j + 1
  append remaining elements of L and R to result
  RETURN result""",
    "0/1 Knapsack Dynamic Programming": """ALGORITHM Knapsack01(parcels[1..n], capacity, scale)
  W <- floor(capacity * scale)
  w[i] <- ceil(parcels[i].weight * scale)
  Initialize dp[0..n][0..W] <- 0, keep[0..n][0..W] <- 0

  FOR i <- 1 TO n DO
    FOR c <- 0 TO W DO
      dp[i][c] <- dp[i-1][c]
      IF w[i] <= c THEN
        cand <- dp[i-1][c - w[i]] + Score(parcels[i])
        IF cand > dp[i][c] THEN
          dp[i][c] <- cand
          keep[i][c] <- 1

  // Backtrack to recover selected parcels
  c <- W; selected <- []
  FOR i <- n DOWNTO 1 DO
    IF keep[i][c] == 1 THEN
      add parcels[i] to selected
      c <- c - w[i]
  RETURN selected, dp""",
    "Graph Construction (Euclidean Weighted)": """ALGORITHM BuildGraph(locations[1..V], mode, k)
  Initialize adj[u] <- {} for each u in locations
  IF mode == 'complete' THEN
    FOR i <- 1 TO V DO
      FOR j <- i + 1 TO V DO
        d <- sqrt((x_i - x_j)^2 + (y_i - y_j)^2)
        adj[u_i][u_j] <- d; adj[u_j][u_i] <- d
  ELSE // k-Nearest Neighbor Connected Graph
    FOR each u in locations DO
      sort all v != u by EuclideanDistance(u, v)
      FOR each v in first k neighbors DO
        adj[u][v] <- d; adj[v][u] <- d
    Bridge disconnected components using minimum-distance edges
  RETURN adj""",
    "Dijkstra's Shortest Path (Min-Heap)": """ALGORITHM Dijkstra(graph, source)
  FOR each vertex v in graph DO
    dist[v] <- +INFINITY; prev[v] <- NULL
  dist[source] <- 0
  PQ <- MinHeap([(0, source)])
  visited <- empty set

  WHILE PQ is not empty DO
    (d, u) <- ExtractMin(PQ)
    IF u in visited THEN CONTINUE
    add u to visited
    FOR each (v, weight) in graph[u] DO
      IF v not in visited AND d + weight < dist[v] THEN
        dist[v] <- d + weight
        prev[v] <- u
        Insert(PQ, (dist[v], v))
  RETURN dist, prev""",
    "Nearest Neighbor TSP Approximation": """ALGORITHM NearestNeighborTSP(graph, depot, destinations)
  unvisited <- set(destinations) - {depot}
  current <- depot
  route <- [depot]; total_distance <- 0

  WHILE unvisited is not empty DO
    (dist, paths) <- Dijkstra(graph, current)
    next_stop <- argmin_{v in unvisited} dist[v]
    total_distance <- total_distance + dist[next_stop]
    append next_stop to route
    remove next_stop from unvisited
    current <- next_stop

  IF return_to_depot AND current != depot THEN
    (dist, paths) <- Dijkstra(graph, current)
    total_distance <- total_distance + dist[depot]
    append depot to route
  RETURN route, total_distance""",
}

COMPLEXITY_SUMMARY: List[Dict[str, str]] = [
    {
        "Algorithm": "Merge Sort (Parcel Prioritization)",
        "Best": "O(n log n)",
        "Average": "O(n log n)",
        "Worst": "O(n log n)",
        "Space": "O(n)",
        "Notes": "Stable multi-key divide-and-conquer sort.",
    },
    {
        "Algorithm": "0/1 Knapsack (Dynamic Programming)",
        "Best": "O(n * W)",
        "Average": "O(n * W)",
        "Worst": "O(n * W)",
        "Space": "O(n * W)",
        "Notes": "Pseudo-polynomial; W = floor(capacity * 10).",
    },
    {
        "Algorithm": "Graph Construction (Complete / k-NN)",
        "Best": "O(V^2)",
        "Average": "O(V^2)",
        "Worst": "O(V^2)",
        "Space": "O(V + E)",
        "Notes": "E = V(V-1)/2 for complete, ~kV/2 for k-NN.",
    },
    {
        "Algorithm": "Dijkstra's Algorithm (Binary Heap)",
        "Best": "O((V + E) log V)",
        "Average": "O((V + E) log V)",
        "Worst": "O((V + E) log V)",
        "Space": "O(V)",
        "Notes": "Non-negative Euclidean edge weights.",
    },
    {
        "Algorithm": "Nearest Neighbor TSP Heuristic",
        "Best": "O(S * (V + E) log V)",
        "Average": "O(S * (V + E) log V)",
        "Worst": "O(V * (V + E) log V)",
        "Space": "O(V)",
        "Notes": "S = selected unique stops <= V; approximation only.",
    },
]

OPTIMIZATION_STRATEGIES: List[Dict[str, str]] = [
    {
        "Bottleneck": "0/1 Knapsack 2D Table Memory & Loop (O(n * W))",
        "Impact": "Dominates runtime when capacity or weight scale increases (e.g., W=500 -> 250,000 inner iterations for n=500).",
        "Mitigation": "Use a 1D rolling DP array (O(W) space) when the full table is not displayed, vectorize row updates in NumPy, or coarsen weight discretization.",
    },
    {
        "Bottleneck": "Repeated Dijkstra Calls Inside Nearest Neighbor TSP",
        "Impact": "Running Dijkstra from scratch for each of S stops repeats graph traversal S times.",
        "Mitigation": "Precompute all-pairs shortest paths once for target stops or cache Dijkstra results across stops.",
    },
    {
        "Bottleneck": "Complete Graph Edge Density O(V^2)",
        "Impact": "Dense graphs increase heap push operations in Dijkstra when V grows large.",
        "Mitigation": "Use k-NN sparse connected topology (E = O(kV)) or spatial KD-Tree neighbor search for large maps.",
    },
    {
        "Bottleneck": "Greedy Nearest Neighbor Suboptimality",
        "Impact": "Greedy nearest steps can cause route crossings on the final return legs.",
        "Mitigation": "Apply 2-opt or 3-opt local search post-processing to uncross tour edges in O(S^2) per pass.",
    },
]

ADVANTAGES = [
    "Deterministic, mathematically optimal parcel loading via 0/1 Knapsack DP (never exceeds capacity).",
    "Multi-criteria prioritization guarantees urgent deadlines and high-priority items are evaluated first.",
    "Modular pure-Python algorithm implementations separated cleanly from UI, data I/O, and tests.",
    "Real-time responsive web portal (FastAPI + HTML/CSS/JS + Plotly.js) with dark visual theme, CSV/JSON import-export, and dynamic capacity tuning.",
    "Empirical benchmarking framework with automated CSV logging, Matplotlib plots, and PDF report generation.",
]

LIMITATIONS = [
    "Nearest Neighbor TSP is a greedy approximation heuristic; it does not guarantee the globally shortest tour.",
    "Coordinates use synthetic 2D Euclidean units rather than real-world GPS road networks, traffic, or turn restrictions.",
    "0/1 Knapsack runtime and memory grow proportionally to capacity discretization (W = capacity * scale).",
    "Models a single delivery vehicle per planning run rather than a multi-vehicle fleet (VRP).",
]

FUTURE_IMPROVEMENTS = [
    "Add 2-opt / Christofides TSP refinement to tighten tour distance bounds.",
    "Extend single-vehicle routing to Multi-Vehicle Routing Problem (mTSP / CVRP) with time windows.",
    "Integrate real road-network routing via OpenStreetMap / OSRM APIs when GPS coordinates are provided.",
    "Implement NumPy-accelerated or 1D rolling-array Knapsack for ultra-high-capacity cargo planning.",
]

REFERENCES = [
    "Cormen, T. H., Leiserson, C. E., Rivest, R. L., & Stein, C. (2022). Introduction to Algorithms (4th ed.). MIT Press.",
    "Kleinberg, J., & Tardos, E. (2005). Algorithm Design. Pearson / Addison-Wesley.",
    "Dijkstra, E. W. (1959). A note on two problems in connexion with graphs. Numerische Mathematik, 1(1), 269-271.",
    "Rosenkrantz, D. J., Stearns, R. E., & Lewis, P. M. (1977). An analysis of several heuristics for the traveling salesman problem. SIAM Journal on Computing, 6(3), 563-581.",
    "FastAPI, Uvicorn, Plotly.js, NetworkX, Pandas, and ReportLab Official Documentation.",
]
