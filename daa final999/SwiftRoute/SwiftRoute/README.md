# SwiftRoute - Intelligent Courier Planning System

A Python capstone prototype that takes a list of parcels and delivery points and produces
**(1)** a priority order, **(2)** an optimal packing plan per trip, **(3)** a shortest-path based delivery route,
and **(4)** a runtime comparison of every algorithmic component.

| Phase | What SwiftRoute does | Algorithm | File |
|---|---|---|---|
| 1 | Problem model, data formats, design | - | `docs/PHASE1_DESIGN.md`, `swiftroute/models.py` |
| 2a | Prioritise parcels (earliest deadline, then priority) | Merge sort (+ insertion / quick / heap for comparison) | `swiftroute/sorting.py` |
| 2b | Choose best parcels for one van trip (weight **and** volume) | 0/1 Knapsack DP (1-D and 2-D) + greedy baseline | `swiftroute/knapsack.py` |
| 3a | Shortest paths on the city road graph | Dijkstra (heap), naive Dijkstra, Floyd-Warshall (verification) | `swiftroute/graph.py` |
| 3b | Order of the stops | Nearest-Neighbour TSP + 2-opt + urgency-aware NN | `swiftroute/tsp.py` |
| 4 | Runtime tests, charts and implemented optimisation | `perf_counter`, medians, NumPy DP | `swiftroute/benchmark.py` |
| 5 | Report, screenshots, demo | - | `docs/REPORT.md` (+ `docs/SwiftRoute_Report.docx`), `outputs/` |

## Unique features
* **SwiftScore** - knapsack profit = `priority*10 + 60/(1+deadline_h)`, so urgent parcels win seats in the van.
* **2-D knapsack** - van limited by weight *and* volume.
* **Urgency-aware Nearest Neighbour** - the route planner tries NN, NN+2-opt and Urgency-NN and keeps the one with the fewest late parcels, then the shortest length.
* **Multi-trip, multi-van dispatcher** with ETAs and late-parcel detection.
* **Real locality dataset** (Sohna - Gurugram, approximate coordinates) plus two synthetic cities (30 and 120 nodes).
* **Self-verification** - every algorithm is checked against an independent one (brute force, Floyd-Warshall, built-in sort) in `tests/` (8 tests).
* **Profile-driven optimisation** - `--fast` mode (sort once + NumPy knapsack) gives the identical plan up to ~12x faster; proven by tests and charted.
* **Van schedule (Gantt)**, **CSV/JSON export** of every plan and a **self-contained HTML dashboard**.

## How to run
```bash
python -m pip install -r requirements.txt     # matplotlib + numpy
python main.py all                            # data + demo trace + medium/large runs + benchmarks + charts
python -m unittest tests.test_all -v          # correctness tests (8 tests)
```
Single commands: `python main.py gen-data | demo | benchmark | dashboard` and `python main.py run --dataset small|medium|large`.

| `run` option | Meaning | Default |
|---|---|---|
| `--fast` | optimised planner (sort once + NumPy knapsack), same result | off |
| `--vehicles N` | number of vans | per dataset |
| `--cap-weight KG` / `--cap-volume L` | van capacity | 40 kg / 50 L |
| `--pool K` | candidate parcels handed to the DP each trip | 30 |
| `--sort merge\|quick\|heap\|insertion` | sorting algorithm in the pipeline | merge |

Example: `python main.py run --dataset large --fast --vehicles 10 --cap-weight 60`

## Where to find the evidence
| Evidence | Location |
|---|---|
| Phase-by-phase console trace (sorting, DP table, Dijkstra, TSP, full plan) | `outputs/trace_small.txt` |
| Plans for medium / large datasets | `outputs/trace_medium.txt`, `outputs/trace_large.txt` |
| Route screenshots, DP heat-map, overview maps, van schedules (Gantt) | `outputs/screenshots/` |
| Runtime charts (6, incl. optimisation speed-up) | `outputs/charts/` |
| Interactive one-file dashboard | `outputs/dashboard.html` |
| Formatted report (Word + PDF) | `docs/SwiftRoute_Report.docx`, `docs/SwiftRoute_Report.pdf` |
| Plans as CSV / JSON | `outputs/plan_<dataset>.csv`, `.json` |
| Raw benchmark numbers | `outputs/benchmark_results.json` |
| Sample datasets | `data/{small,medium,large}_{graph.json,parcels.csv}` |

## Data formats
`*_parcels.csv`: `pid,dest,weight_kg,volume_l,priority,deadline_h`
`*_graph.json`: `{"nodes": {name: [x, y]}, "edges": [[u, v, km], ...]}` (undirected, node `DEPOT` is the warehouse)

## Project layout
```
main.py            CLI
swiftroute/        models, sorting, knapsack, graph, tsp, planner, benchmark, visualize, dashboard, datagen
tests/test_all.py  unit tests (8)
tools/             make_architecture.py (diagram), build_report_docx.py (formatted Word report from docs/REPORT.md)
data/              sample datasets
docs/              PHASE1_DESIGN.md, REPORT.md
outputs/           traces, screenshots, charts, benchmark results
```
