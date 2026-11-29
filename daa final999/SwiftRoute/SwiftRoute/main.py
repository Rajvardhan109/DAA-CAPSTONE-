"""SwiftRoute - Intelligent Courier Planner (CLI).
  python main.py gen-data            create sample datasets
  python main.py demo                full phase-by-phase trace on the small dataset (+ screenshots)
  python main.py run --dataset large plan all parcels of a dataset
      options: --fast --vehicles N --cap-weight KG --cap-volume L --pool K --sort merge|quick|heap|insertion
  python main.py dashboard           build outputs/dashboard.html (self-contained)
  python main.py benchmark           runtime tests + charts
  python main.py all                 everything above
"""
import argparse
import os

from swiftroute import datagen
from swiftroute.graph import Graph, dijkstra, reconstruct, floyd_warshall
from swiftroute.datagen import CONFIG, DEPOT, read_parcels
from swiftroute.knapsack import greedy_ratio, knapsack_1d, knapsack_2d
from swiftroute.models import Vehicle
from swiftroute.planner import export_plan, plan, render_trip, summarize
from swiftroute.sorting import ALGORITHMS, prioritise
from swiftroute.tsp import brute_force, nearest_neighbor, tour_length, two_opt
from swiftroute import visualize

OUT = "outputs"


class Tee:
    """print to console and collect for trace file"""
    def __init__(self): self.lines = []
    def __call__(self, s=""):
        print(s); self.lines.append(str(s))
    def save(self, path):
        with open(path, "w") as f: f.write("\n".join(self.lines) + "\n")


def load(name):
    return Graph.from_json(f"data/{name}_graph.json"), read_parcels(f"data/{name}_parcels.csv")


def demo():
    p, vehicle = Tee(), Vehicle()
    g, parcels = load("small")
    p("=" * 78); p("SWIFTROUTE DEMO - dataset: small (Sohna-Gurugram, 16 nodes, 15 parcels)"); p("=" * 78)

    p("\n[PHASE 1] Problem set-up")
    p(f"Van: {vehicle.cap_weight} kg / {vehicle.cap_volume} L, {vehicle.speed_kmph} km/h, {vehicle.service_min} min per stop")
    p("Graph adjacency list (neighbour:km):")
    for u in g.nodes:
        p(f"  {u:<18}-> " + ", ".join(f"{v}:{w}" for v, w in sorted(g.adj[u].items())))
    p("Parcels (as loaded):")
    for x in parcels:
        p(f"  {x.pid} dest={x.dest:<17} {x.weight:>2}kg {x.volume:>2}L prio={x.priority} deadline={x.deadline:>4}h SwiftScore={x.score}")

    p("\n[PHASE 2a] Sorting - earliest deadline, then priority (merge sort)")
    ordered = prioritise(parcels)
    for i, x in enumerate(ordered, 1):
        p(f"  {i:>2}. {x.pid} deadline={x.deadline:>4}h prio={x.priority} -> {x.dest}")
    assert all(ALGORITHMS[a](parcels) == ordered for a in ALGORITHMS), "sorting algorithms disagree"
    p("  check: insertion / merge / quick / heap sort give identical order  [OK]")

    p("\n[PHASE 2b] DP box filling for trip 1")
    w = [x.weight for x in ordered]; vol = [x.volume for x in ordered]; sc = [x.score for x in ordered]
    best1, idx1, dp = knapsack_1d(w, sc, vehicle.cap_weight)
    p(f"  1-D DP (weight only, cap {vehicle.cap_weight} kg): best SwiftScore = {best1}")
    p("  DP table rows = first 8 sorted parcels, columns = capacity 0,5,10,...,40")
    p("  cap   " + " ".join(f"{c:>4}" for c in range(0, vehicle.cap_weight + 1, 5)))
    for i in range(0, 9):
        lab = "none" if i == 0 else ordered[i - 1].pid
        p(f"  {lab:<5} " + " ".join(f"{dp[i][c]:>4}" for c in range(0, vehicle.cap_weight + 1, 5)))
    p("  selected (weight only): " + ", ".join(ordered[i].pid for i in idx1))
    best2, idx2 = knapsack_2d(w, vol, sc, vehicle.cap_weight, vehicle.cap_volume)
    p(f"  2-D DP (weight + volume): best SwiftScore = {best2}")
    p("  selected (final packing plan): " + ", ".join(ordered[i].pid for i in idx2))
    p(f"  load = {sum(w[i] for i in idx2)} kg, {sum(vol[i] for i in idx2)} L")
    gv, gi = greedy_ratio(w, sc, vehicle.cap_weight)
    p(f"  greedy value/weight baseline (weight only) = {gv}  vs DP = {best1}  ({100 * gv / best1:.1f}% of optimal)")
    visualize.plot_dp_heatmap([row for row in dp[:11]], [x.pid for x in ordered[:10]],
                              f"{OUT}/screenshots/dp_table_small.png")

    p("\n[PHASE 3] Graph processing + route")
    dist, prev = dijkstra(g, DEPOT)
    p("  Dijkstra from DEPOT (shortest distance and path):")
    for n in sorted(g.nodes, key=lambda x: dist[x]):
        if n != DEPOT:
            p(f"    {n:<18}{dist[n]:>7.2f} km   " + " > ".join(reconstruct(prev, DEPOT, n)))
    fw = floyd_warshall(g)
    assert all(abs(fw[DEPOT][n] - dist[n]) < 1e-9 for n in g.nodes)
    p("  check: Dijkstra == Floyd-Warshall for every node  [OK]")

    trips, und, tm = plan(parcels, g, DEPOT, vehicle, CONFIG["small"]["vehicles"])
    t1 = trips[0]
    stops = t1.tour[1:]
    D = {u: dijkstra(g, u)[0] for u in t1.tour}
    nn = nearest_neighbor(D, stops, DEPOT)
    p(f"\n  Trip-1 stops ({len(stops)}): {stops}")
    p(f"  Nearest Neighbour : {' > '.join(nn)}  = {tour_length(nn, D):.2f} km")
    opt2 = two_opt(nn, D)
    p(f"  NN + 2-opt        : {' > '.join(opt2)}  = {tour_length(opt2, D):.2f} km")
    if len(stops) <= 9:
        bt, bl = brute_force(D, stops, DEPOT)
        p(f"  Brute-force optimum: {' > '.join(bt)}  = {bl:.2f} km   (NN gap {100 * (tour_length(nn, D) / bl - 1):.1f}%)")

    p("\n[FULL PLAN] all trips")
    for t in trips:
        p(render_trip(t, vehicle)); p()
        visualize.plot_route(g, t, DEPOT, f"{OUT}/screenshots/route_trip{t.tid}.png")
    s = summarize(trips, und)
    p("SUMMARY: " + ", ".join(f"{k}={v}" for k, v in s.items()))
    visualize.plot_overview(g, trips, DEPOT, f"{OUT}/screenshots/overview_small.png", title="Small dataset")
    p.save(f"{OUT}/trace_small.txt")


def run(name, a=None):
    g, parcels = load(name)
    vehicle = Vehicle()
    vans, pool, sort, fast = CONFIG[name]["vehicles"], 30, "merge", False
    if a is not None:
        vehicle.cap_weight = a.cap_weight or vehicle.cap_weight
        vehicle.cap_volume = a.cap_volume or vehicle.cap_volume
        vans, pool, sort, fast = a.vehicles or vans, a.pool, a.sort, a.fast
    trips, und, tm = plan(parcels, g, DEPOT, vehicle, vans, pool=pool, sort_algo=sort, fast=fast)
    s = summarize(trips, und)
    print(f"[{name}] " + ", ".join(f"{k}={v}" for k, v in s.items()))
    print(f"[{name}] stage time (s): " + ", ".join(f"{k}={v:.3f}" for k, v in tm.t.items()))
    tf = "plan_trace_small.txt" if name == "small" else f"trace_{name}.txt"   # keep the detailed demo trace intact
    with open(f"{OUT}/{tf}", "w") as f:
        for t in trips: f.write(render_trip(t, vehicle) + "\n\n")
        f.write("SUMMARY: " + str(s) + "\n")
    visualize.plot_overview(g, trips, DEPOT, f"{OUT}/screenshots/overview_{name}.png", title=f"{name} dataset")
    visualize.plot_gantt(trips, f"{OUT}/screenshots/gantt_{name}.png", title=f"Van schedule - {name}")
    export_plan(trips, vehicle, f"{OUT}/plan_{name}.csv", f"{OUT}/plan_{name}.json")
    print(f"[{name}] exported outputs/plan_{name}.csv / .json and screenshots/gantt_{name}.png")


def main():
    ap = argparse.ArgumentParser(description="SwiftRoute courier planner")
    ap.add_argument("cmd", choices=["gen-data", "demo", "run", "benchmark", "dashboard", "all"])
    ap.add_argument("--dataset", default="small", choices=list(CONFIG))
    ap.add_argument("--fast", action="store_true", help="optimised planner (sort once + NumPy knapsack)")
    ap.add_argument("--vehicles", type=int, help="number of vans")
    ap.add_argument("--cap-weight", type=int, help="van weight capacity (kg)")
    ap.add_argument("--cap-volume", type=int, help="van volume capacity (L)")
    ap.add_argument("--pool", type=int, default=30, help="candidate parcels given to the DP")
    ap.add_argument("--sort", default="merge", choices=list(ALGORITHMS))
    a = ap.parse_args()
    os.makedirs(f"{OUT}/charts", exist_ok=True); os.makedirs(f"{OUT}/screenshots", exist_ok=True)
    if a.cmd in ("gen-data", "all"): datagen.make_all("data")
    if a.cmd in ("demo", "all"): demo()
    if a.cmd == "run": run(a.dataset, a)
    if a.cmd == "all":
        run("small"); run("medium"); run("large")
    if a.cmd in ("benchmark", "all"):
        from swiftroute import benchmark
        benchmark.run_all("data", OUT)
        print("[benchmark] charts saved to outputs/charts/")
    if a.cmd in ("dashboard", "all"):
        from swiftroute import dashboard
        print("[dashboard]", dashboard.build(OUT))


if __name__ == "__main__":
    main()
