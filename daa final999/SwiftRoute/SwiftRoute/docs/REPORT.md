<div align="center">

# SwiftRoute
## Intelligent Courier Planning System
**Capstone Project (100 marks) - Sorting, Dynamic Programming, Graph Algorithms and Approximation**

Rajvardhan Singh · B.Tech CSE (2nd year) · K.R. Mangalam University · Roll No. 2501010132

</div>

---

## Contents

1. [Abstract](#1-abstract)
2. [Problem and objectives](#2-problem-and-objectives)
3. [System design (Phase 1)](#3-system-design-phase-1)
4. [Package prioritisation and box filling (Phase 2)](#4-package-prioritisation-and-box-filling-phase-2)
5. [Route maker and graph processing (Phase 3)](#5-route-maker-and-graph-processing-phase-3)
6. [Performance testing and optimisation (Phase 4)](#6-performance-testing-and-optimisation-phase-4)
7. [Results, demonstration and originality (Phase 5)](#7-results-demonstration-and-originality-phase-5)
8. [Limitations and future work](#8-limitations-and-future-work)
9. [Conclusion](#9-conclusion)
10. [Appendices](#10-appendices)

---

## 1. Abstract
SwiftRoute is a Python prototype that behaves like a small courier dispatch engine. Given a list of parcels (weight, volume, priority, deadline, destination) and a road graph, it
(1) **sorts** parcels by urgency, (2) uses **0/1 knapsack dynamic programming** to choose the most valuable set of parcels that fits one van trip (weight *and* volume),
(3) runs **Dijkstra's algorithm** for real road distances, (4) builds the visiting order with a **nearest-neighbour TSP approximation** (improved by 2-opt and an urgency-aware variant),
and (5) repeats until all parcels are delivered, scheduling multiple vans with ETAs and late-parcel detection.
The system was tested on three datasets (15, 60 and 500 parcels). The largest plan (500 parcels, 120 nodes, 87 trips) is produced in **237 ms** (and in 26.2 ms with the optimised mode), and every algorithm is verified against an independent reference implementation.

## 2. Problem and objectives
A courier depot has more parcels than one van can carry. For every trip the planner must answer three questions:

| Question | Technique |
|---|---|
| Which parcels are most urgent? | Sorting |
| Which parcels fit in the van and give the most value? | Dynamic programming (knapsack) |
| In which order should the customers be visited, over which roads? | Dijkstra + nearest-neighbour TSP |

**Objectives:** integrate the algorithms of earlier labs into one application; compare runtimes of the components; provide documentation, datasets, screenshots, charts and tests.

## 3. System design (Phase 1)
Full details: [`PHASE1_DESIGN.md`](PHASE1_DESIGN.md).

**Data design**

* Parcel: `pid, dest, weight (kg), volume (L), priority 1-5, deadline (h)`; **SwiftScore** = `round(priority*10 + 60/(1+deadline))` is the knapsack profit.
* Vehicle: 40 kg, 50 L, 30 km/h, 5 min per stop, 15 min reload.
* Graph: undirected weighted adjacency list (JSON); parcels in CSV.

**Pipeline**

![Architecture](../outputs/screenshots/architecture.png)

*Figure 1 - System architecture: five stages repeated per trip until every parcel is delivered.*

Text form:
```
parcels.csv + graph.json
   -> [1] Merge sort (deadline, priority)
   -> [2] top-30 pool -> 2-D knapsack DP (weight, volume) -> parcels of this trip
   -> [3] Dijkstra from depot and every stop -> distance table
   -> [4] NN / NN+2-opt / Urgency-NN -> choose fewest late, then shortest
   -> [5] expand to road path + ETA per stop
   -> repeat for remaining parcels (next free van)
```

**Algorithm selection**

| Task | Algorithm | Why | Complexity |
|---|---|---|---|
| Priority | Merge sort (vs insertion, quick, heap) | stable, worst case O(n log n) | O(n log n) |
| Box filling | 0/1 knapsack DP | optimal, parcels are indivisible | O(nW); 2-D: O(nWV) |
| Shortest path | Dijkstra with binary heap | non-negative km weights | O((V+E) log V) |
| Stop order | Nearest-neighbour (+2-opt) | TSP is NP-hard, heuristic needed | O(k²) |

## 4. Package prioritisation and box filling (Phase 2)

### 4.1 Sorting
Parcels are ordered by *(deadline, -priority, id)*. Four hand-written algorithms were implemented; all produce the same order (checked automatically).
First three parcels of the small dataset: **P007** (2.8 h, prio 5), **P013** (2.8 h, prio 1), **P003** (3.1 h, prio 2).

### 4.2 Dynamic-programming box filling (trip 1, van 40 kg / 50 L)

| Variant | Best SwiftScore | Selected parcels | Load |
|---|---|---|---|
| 1-D DP (weight only) | **383** | P007, P015, P012, P011, P001, P009, P006, P004, P014 | - |
| **2-D DP (weight + volume)** - used by planner | **356** | P007, P015, P012, P011, P010, P009, P004, P005 | 38 kg / 48 L |
| Greedy value/weight (approximation baseline) | 353 | - | 92.2 % of 1-D optimum |

The 2-D score is lower than the 1-D score because volume is an additional constraint. Parcel P013 (early deadline but low priority and poor score per kg) is deliberately left for a later trip: DP maximises total urgency of the van, not the single earliest deadline.

DP table excerpt (rows = first 8 sorted parcels, columns = capacity in kg):

```
cap      0    5   10   15   20   25   30   35   40
none     0    0    0    0    0    0    0    0    0
P007     0   66   66   66   66   66   66   66   66
P013     0   66   92   92   92   92   92   92   92
P003     0   66   92  101  101  127  127  127  127
P015     0   87   92  122  122  148  148  148  148
P012     0  126  126  152  161  187  187  187  187
P011     0  143  164  169  199  204  225  225  225
P001     0  143  164  190  211  237  246  251  272
P010     0  143  164  190  211  248  248  274  283
```

![DP table heat-map](../outputs/screenshots/dp_table_small.png)

*Figure 2 - DP table as heat-map (colour = best SwiftScore achievable with that capacity).*

## 5. Route maker and graph processing (Phase 3)

### 5.1 Graph and Dijkstra
The small dataset models 16 localities around Sohna-Gurugram with 31 road edges (approximate coordinates, road length = straight distance x 1.15-1.40). Dijkstra from the depot (excerpt):

| Destination | km | Shortest path |
|---|---|---|
| Sohna Chowk | 2.13 | DEPOT > Sohna Chowk |
| Badshahpur | 18.04 | DEPOT > Badshahpur |
| Vatika Chowk | 19.18 | DEPOT > Badshahpur > Vatika Chowk |
| Sector 56 | 27.18 | DEPOT > Badshahpur > Sector 49 > Sector 56 |
| IFFCO Chowk | 34.64 | DEPOT > Badshahpur > Sector 49 > Sector 56 > Golf Course Road > IFFCO Chowk |

Dijkstra equals Floyd-Warshall for every node (automatic check).

### 5.2 TSP approximation
Trip 1 has 8 stops. Candidate tours:

| Method | Length (km) |
|---|---|
| Nearest neighbour | 87.93 |
| NN + 2-opt | 87.93 |
| Urgency-aware NN | 88.32 |
| Brute-force optimum | 87.93 (NN gap 0 %) |

Final route: `DEPOT -> Vatika Chowk -> Sector 49 -> Golf Course Road -> IFFCO Chowk -> Sikanderpur -> DLF Phase 3 -> Cyber Hub -> Sector 14 -> DEPOT` = **87.93 km**, all 8 parcels on time (ETA 00:38 to 02:14 h).

![Trip 1 route](../outputs/screenshots/route_trip1.png)

*Figure 3 - Trip 1 route on the road graph (red arrows = real road path, blue = stops in visiting order).*

### 5.3 Complete small plan
| Trip | Departs | Returns | Load | SwiftScore | Length | Method |
|---|---|---|---|---|---|---|
| 1 | 00:00 | 03:36 | 38 kg / 48 L | 356 | 87.93 km | NN |
| 2 | 03:51 | 06:14 | 40 kg / 41 L | 164 | 66.64 km | NN |
| 3 | 06:29 | 09:32 | 16 kg / 26 L | 66 | 84.14 km | Urgency-NN |

Total **238.71 km**, 15/15 parcels delivered, 2 late (86.7 % on time). Further maps: `route_trip2.png`, `route_trip3.png`, `overview_small.png` in `outputs/screenshots/`.

![Overview small](../outputs/screenshots/overview_small.png)

*Figure 4 - All three trips of the small dataset.*

## 6. Performance testing and optimisation (Phase 4)

### 6.1 Test datasets and correctness
| Dataset | Nodes | Parcels | Vans | Trips | Total km | On-time | End-to-end |
|---|---|---|---|---|---|---|---|
| small | 16 | 15 | 1 | 3 | 238.71 | 86.7 % | 2.3 ms |
| medium | 30 | 60 | 3 | 11 | 1255.43 | 78.3 % | 17.9 ms |
| large | 120 | 500 | 15 | 87 | 9280.23 | 96.0 % | 237.5 ms |

Eight unit tests (`python -m unittest tests.test_all -v`) pass:

| Test | What it proves |
|---|---|
| `test_sorts` | all four sorts equal Python's `sorted` on 200 parcels |
| `test_knapsack_vs_bruteforce` | 1-D and 2-D DP equal exhaustive search on 30 random cases; capacity never exceeded; greedy never beats DP |
| `test_numpy_knapsack_matches_pure_python` | the vectorised DP returns exactly the same value and parcel set as the pure-Python DP (25 cases) |
| `test_shortest_paths` | heap Dijkstra = naive Dijkstra = Floyd-Warshall; reconstructed path length = distance |
| `test_tsp` | optimum <= NN+2-opt <= NN; tour visits every stop once |
| `test_pipeline_delivers_everything_once` | every parcel delivered exactly once, van limits respected, routes start/end at depot |
| `test_fast_planner_gives_identical_plan` | the optimised planner produces the same trips as the baseline |
| `test_export_plan` | CSV/JSON export contains every parcel and every trip |

### 6.2 Runtime comparison of the components

**Sorting**
![Sorting runtime](../outputs/charts/1_sorting_runtime.png)

| n | insertion | merge | quick | heap | built-in |
|---|---|---|---|---|---|
| 1000 | 22.3 ms | 1.8 ms | 2.7 ms | 2.4 ms | 0.2 ms |
| 2000 | 91.1 ms | 3.8 ms | 6.1 ms | 5.6 ms | 0.4 ms |
| 4000 | skipped | 8.5 ms | 13.8 ms | 12.6 ms | 1.6 ms |

Insertion sort grows quadratically (about 4.1x when n doubles from 1000 to 2000); the three O(n log n) sorts stay close to each other. Merge sort is kept for stability and no bad case; Python's built-in Timsort is faster still because it is written in C.

**Knapsack**
![Knapsack](../outputs/charts/2_knapsack_runtime_quality.png)

At n = 160 candidates: 1-D DP 0.3 ms, 2-D DP 14.5 ms, **2-D DP with NumPy 0.7 ms** (21x faster than pure Python), greedy 0.0 ms. Greedy reached 98.5-100.0 % of the optimum on random data (92.2 % in the trip-1 demo), so DP is the safe choice.

**Shortest paths**
![Dijkstra](../outputs/charts/3_dijkstra_runtime.png)

At V = 400: heap Dijkstra 0.2 ms vs naive 6.6 ms per source (about 29x). All-pairs at V = 200: repeated Dijkstra 23.8 ms vs Floyd-Warshall 540.9 ms (about 23x).

**TSP heuristics**
![TSP](../outputs/charts/4_tsp_runtime_quality.png)

| Stops | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|
| NN above optimal (avg of 10) | 8.54 % | 12.67 % | 7.63 % | 16.19 % | 7.75 % |
| NN + 2-opt above optimal | 0.54 % | 0.91 % | 1.06 % | 1.65 % | 0.0 % |
| Brute-force time | 0.1 ms | 0.5 ms | 4.1 ms | 34.5 ms | 327.4 ms |

2-opt shortened NN tours by 3-20 % on 10-160 random stops (9.1 ms at 160 stops). Brute force becomes impractical after about 10 stops (n! growth).

**End-to-end pipeline (baseline)**
![Pipeline](../outputs/charts/5_pipeline_breakdown.png)

Large dataset (237 ms): knapsack 190 ms (80 %), sorting 31 ms (13 %), Dijkstra 9 ms, TSP 3 ms. **The DP is the bottleneck, followed by repeated sorting.**

### 6.3 Optimisation implemented (not only suggested)
The profile above pointed to two fixes, both implemented and switchable with `--fast`:

1. **Sort once.** Removing delivered parcels from a sorted list keeps it sorted, so the planner sorts a single time instead of before every trip.
2. **Vectorised knapsack.** `knapsack_2d_np` fills each DP layer with one NumPy operation instead of nested Python loops (same result, same tie-breaking).

![Optimisation speed-up](../outputs/charts/6_optimization_speedup.png)

| Dataset | Parcels | Baseline | Optimised | Speed-up | Identical plan? |
|---|---|---|---|---|---|
| small | 15 | 2.3 ms | 0.5 ms | 4.5x | yes |
| medium | 60 | 18.0 ms | 2.4 ms | 7.5x | yes |
| large | 500 | 223.1 ms | 26.2 ms | 8.5x | yes |
| xlarge | 2000 | 1423.1 ms | 113.6 ms | 12.5x | yes |

`xlarge` is an extra in-memory stress test (200 nodes, 2000 parcels, 40 vans, 348 trips). In the baseline, sorting (0.62 s) and knapsack (0.73 s) dominate; after optimisation the whole plan takes 113.6 ms and the remaining time is spread over knapsack, Dijkstra and TSP. The speed-up grows with problem size because the removed work (re-sorting, Python loops) grows faster than the rest.

### 6.4 Further optimisation ideas

* Dijkstra is already cached per stop; precompute all-pairs for the active region if queries repeat.
* TSP: Or-opt or Christofides for routes longer than about 15 stops.
* Planning quality: time windows, multiple depots, traffic-dependent edge weights.
* Value-scaling FPTAS for the knapsack if vans become very large.

## 7. Results, demonstration and originality (Phase 5)

![Overview large](../outputs/screenshots/overview_large.png)

*Figure 5 - First 8 of the 87 trips planned for the 500-parcel dataset.*

![Van schedule large](../outputs/screenshots/gantt_large.png)

*Figure 6 - Schedule of the 15 vans (red outline = trip that carries a late parcel).*

**Interactive dashboard.** `python main.py dashboard` builds `outputs/dashboard.html`, a single self-contained page with result cards, trip tables, screenshots and all charts.

**Exports.** Every run writes the plan as CSV and JSON (`outputs/plan_<dataset>.csv/.json`).

**Explanation of results.** Sorting decides who is urgent, DP decides what fits, Dijkstra supplies true road distances and the TSP heuristic turns the stop set into a route. On the medium dataset, going from 2 vans (65.0 % on time in an earlier run) to 3 vans gives 78.3 %; on the large dataset 15 vans reach 96.0 %. The vans setting is therefore the main lever for lateness, which the planner reports but does not change by itself.

**Originality**

* SwiftScore objective that merges priority and deadline into one knapsack value.
* 2-D (weight + volume) knapsack.
* Urgency-aware nearest neighbour; the planner tries three tours and picks by (late parcels, length).
* Multi-trip, multi-van dispatcher with ETAs and a van-schedule (Gantt) view.
* Profile-driven optimisation (sort once + NumPy DP) proven identical by tests.
* Configurable CLI (`--fast --vehicles --cap-weight --cap-volume --pool --sort`), CSV/JSON export and an HTML dashboard.
* Real-locality dataset plus two synthetic cities, all reproducible from seeds.
* Cross-verification of every algorithm against an independent implementation.

**Demonstration steps**

1. `python main.py demo` - show trace and `route_trip1.png`.
2. `python main.py run --dataset large` - 500 parcels planned in well under a second.
3. `python main.py benchmark` then `python main.py dashboard` - open the six charts and `outputs/dashboard.html`.
   Try `python main.py run --dataset large --fast` to show the optimised planner.
4. `python -m unittest tests.test_all -v` - eight passing tests.

## 8. Limitations and future work

* Constant speed, symmetric roads, one stop per node; Gurugram coordinates are approximate and large-dataset deadlines are synthetic.
* NN and 2-opt give no optimality guarantee (measured 7.6-16.2 % above optimal for NN on 5-9 stops).
* Future: live map data, time windows, driver shifts, a live web app on top of the exported plan.

## 9. Conclusion
SwiftRoute shows that classical algorithms combine into a practical planner: each stage is correct (verified), fast (237 ms for 500 parcels, 26 ms optimised) and replaceable. The measurements confirm the theory - O(n log n) sorts beat insertion sort, heap Dijkstra beats the naive and Floyd-Warshall versions, 2-opt fixes most of nearest neighbour's error - and show where the time goes; the two optimisations that followed from that profile (sort once, vectorised DP) made the planner up to 13x faster with identical results.

## 10. Appendices

### A. Rubric to evidence map
| Phase | Marks | Evidence |
|---|---|---|
| 1 Design and planning | 20 | Section 3, `docs/PHASE1_DESIGN.md`, `swiftroute/models.py`, `data/` |
| 2 Sorting and box filling | 20 | Section 4, `swiftroute/sorting.py`, `knapsack.py`, `outputs/trace_small.txt`, Figure 1 |
| 3 Route maker | 20 | Section 5, `graph.py`, `tsp.py`, Figures 2-3 |
| 4 Performance testing | 20 | Section 6, `benchmark.py`, `outputs/charts/` (6 charts), `tests/test_all.py` (8 tests), implemented optimisation |
| 5 Report and demo | 20 | This report, `README.md`, `outputs/dashboard.html`, `outputs/screenshots/`, demonstration steps |

### B. Trace excerpt (trip 1, from `outputs/trace_small.txt`)
```
Trip 1 | Van 1 | depart 00:00h -> back 03:36h | load 38/40 kg, 48/50 L | SwiftScore 356
  route method: NN   candidate lengths (km): {'NN': 87.93, 'NN+2opt': 87.93, 'UrgentNN': 88.32}
    P010 -> Vatika Chowk        9kg  4L prio 3 deadline  8.0h  ETA 00:38h  [ok]
    P004 -> Sector 49           3kg  2L prio 5 deadline 11.7h  ETA 00:46h  [ok]
    P015 -> Golf Course Road    2kg  1L prio 1 deadline  4.6h  ETA 01:08h  [ok]
    P007 -> IFFCO Chowk         1kg 14L prio 5 deadline  2.8h  ETA 01:25h  [ok]
    P011 -> Sikanderpur         2kg  8L prio 3 deadline  6.9h  ETA 01:35h  [ok]
    P005 -> DLF Phase 3        11kg  1L prio 5 deadline 13.8h  ETA 01:44h  [ok]
    P009 -> Cyber Hub           8kg  6L prio 4 deadline  9.1h  ETA 01:50h  [ok]
    P012 -> Sector 14           2kg 12L prio 3 deadline  5.8h  ETA 02:14h  [ok]
```

### C. Viva questions

* **Why DP and not greedy?** 0/1 knapsack has no optimal greedy rule; DP is optimal for O(nW).
* **Why is Dijkstra valid?** All edge weights (km) are non-negative.
* **Is nearest neighbour optimal?** No; we measured its gap against brute force and reduced it with 2-opt.
* **Why merge sort?** Stable and O(n log n) worst case; quick sort can degrade, heap sort is not stable.
* **Why 2-D knapsack?** A van is limited by volume as well as weight.

### D. Reproduce
```
pip install -r requirements.txt   # matplotlib + numpy
python main.py all
python -m unittest tests.test_all -v
```
All runtimes are medians of 3 runs on the development machine; absolute values differ per computer, the trends do not.
