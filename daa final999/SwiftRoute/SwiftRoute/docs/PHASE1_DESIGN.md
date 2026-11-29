# Phase 1 - Courier Problem Design and Planning

## 1. Problem statement
A small courier company (depot = **DEPOT**, e.g. the Sohna warehouse) must deliver many parcels using vans of limited
capacity. For every trip the system must decide **which parcels go first**, **which parcels fit in the van**, and
**in what order the customers are visited**, while keeping total distance low and deadlines met.
This is a combination of three classical problems: sorting (priority), 0/1 knapsack (loading) and shortest path + TSP (routing).

## 2. Data design
**Parcel** - `pid`, `dest` (graph node), `weight` (kg, int), `volume` (litres, int), `priority` (1-5), `deadline` (hours from shift start).
Derived value: `SwiftScore = round(priority*10 + 60/(1+deadline))`.

**Vehicle** - weight cap 40 kg, volume cap 50 L, 30 km/h, 5 min service per stop, 15 min reload at depot.

**Graph** - undirected weighted adjacency list `{u: {v: km}}`; node positions stored for plotting.
Chosen over an adjacency matrix because road networks are sparse (E ~ 2V): O(V+E) memory and fast heap-Dijkstra.

## 3. Algorithm selection and justification
| Task | Chosen | Why | Complexity |
|---|---|---|---|
| Parcel priority | Merge sort (compared with insertion, quick, heap) | stable, O(n log n) worst case, predictable | O(n log n) |
| Box filling | 0/1 knapsack DP (1-D table for evidence, 2-D for weight+volume) | optimal; parcels cannot be split; greedy is not guaranteed optimal | O(nW), O(nWV) |
| Shortest paths | Dijkstra with binary heap | non-negative km weights; faster than naive and Floyd-Warshall for few sources | O((V+E) log V) |
| Stop order | Nearest-Neighbour TSP (+2-opt, urgency-aware variant) | TSP is NP-hard; NN is the required approximation, 2-opt shows how to improve it | O(k^2), 2-opt O(k^2) per pass |

## 4. How the pieces work together (flow)
```
 parcels.csv + graph.json
        |
 [1] Merge sort ---- earliest deadline, higher priority first
        |
 [2] Take top-30 pool -> 2-D knapsack DP (weight, volume) maximising SwiftScore  => parcels of this trip
        |
 [3] Dijkstra from DEPOT and from every stop -> distance table D between the stops
        |
 [4] NN / NN+2-opt / Urgency-NN tours on D -> pick fewest late, then shortest
        |
 [5] Expand to real road path (Dijkstra predecessors) + ETA per stop
        |
 repeat with the remaining parcels; the van that frees up first takes the next trip
```
Sorting feeds the DP a *pool* of the most urgent parcels (keeps DP small and urgency-aware); DP guarantees the best
load; Dijkstra supplies true road distances; the TSP heuristic turns the stop set into a route.

## 5. Assumptions
Distances are symmetric km; speed constant; one stop per destination node (several parcels for one node are dropped together);
every parcel fits an empty van (otherwise it is reported as undeliverable); coordinates of the Gurugram dataset are approximate.
