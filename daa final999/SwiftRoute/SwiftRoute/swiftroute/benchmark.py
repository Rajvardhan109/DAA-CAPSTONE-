"""Phase 4 - Performance testing: runtimes of every major component + charts."""
import json
import random
import statistics
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .datagen import CONFIG, DEPOT, gen_parcels, read_parcels, synthetic_graph
from .graph import Graph, dijkstra, dijkstra_naive, floyd_warshall
from .knapsack import greedy_ratio, knapsack_1d, knapsack_2d, knapsack_2d_np
from .models import Parcel, Vehicle
from .planner import Timer, plan, summarize
from .sorting import ALGORITHMS
from .tsp import brute_force, nearest_neighbor, tour_length, two_opt


def timeit(fn, repeat=3):
    ts = []
    for _ in range(repeat):
        s = time.perf_counter(); fn(); ts.append(time.perf_counter() - s)
    return statistics.median(ts)


def rand_parcels(n, seed=1):
    r = random.Random(seed)
    return [Parcel(f"P{i:05d}", "X", r.randint(1, 12), r.randint(1, 15), r.randint(1, 5),
                   round(r.uniform(2, 48), 1)) for i in range(n)]


def bench_sorting(sizes=(100, 250, 500, 1000, 2000, 4000)):
    res = {a: {} for a in list(ALGORITHMS) + ["builtin"]}
    for n in sizes:
        data = rand_parcels(n)
        for a, f in ALGORITHMS.items():
            res[a][n] = None if (a == "insertion" and n > 2000) else timeit(lambda: f(data))
        from .sorting import default_key
        res["builtin"][n] = timeit(lambda: sorted(data, key=default_key))
    return res


def bench_knapsack(sizes=(10, 20, 40, 80, 160), cap_w=40, cap_v=50):
    out = {"dp1d": {}, "dp2d": {}, "dp2d_numpy": {}, "greedy": {}, "greedy_quality_pct": {}}
    for n in sizes:
        ps = rand_parcels(n)
        w, v, s = [p.weight for p in ps], [p.volume for p in ps], [p.score for p in ps]
        out["dp1d"][n] = timeit(lambda: knapsack_1d(w, s, cap_w))
        out["dp2d"][n] = timeit(lambda: knapsack_2d(w, v, s, cap_w, cap_v))
        out["dp2d_numpy"][n] = timeit(lambda: knapsack_2d_np(w, v, s, cap_w, cap_v))
        out["greedy"][n] = timeit(lambda: greedy_ratio(w, s, cap_w))
        q = []
        for seed in range(10):
            pp = rand_parcels(n, seed + 100)
            ww, ss = [p.weight for p in pp], [p.score for p in pp]
            q.append(100 * greedy_ratio(ww, ss, cap_w)[0] / knapsack_1d(ww, ss, cap_w)[0])
        out["greedy_quality_pct"][n] = round(statistics.mean(q), 2)
    return out


def bench_graph(sizes=(25, 50, 100, 200, 400)):
    out = {"dijkstra_heap": {}, "dijkstra_naive": {}, "all_pairs_dijkstra": {}, "floyd_warshall": {}}
    for n in sizes:
        g = synthetic_graph(n, n)
        src = g.nodes[:5]
        out["dijkstra_heap"][n] = timeit(lambda: [dijkstra(g, s) for s in src]) / len(src)
        out["dijkstra_naive"][n] = timeit(lambda: [dijkstra_naive(g, s) for s in src]) / len(src)
        out["all_pairs_dijkstra"][n] = timeit(lambda: [dijkstra(g, s) for s in g.nodes], 1)
        out["floyd_warshall"][n] = timeit(lambda: floyd_warshall(g), 1) if n <= 200 else None
    return out


def _matrix(pts):
    return {i: {j: ((pts[i][0] - pts[j][0]) ** 2 + (pts[i][1] - pts[j][1]) ** 2) ** 0.5 for j in pts} for i in pts}


def bench_tsp(sizes=(10, 20, 40, 80, 160), opt_sizes=(5, 6, 7, 8, 9)):
    out = {"nn_time": {}, "2opt_time": {}, "2opt_gain_pct": {}, "gap_nn_pct": {}, "gap_2opt_pct": {}, "brute_time": {}}
    for n in sizes:
        r = random.Random(n)
        pts = {i: (r.uniform(0, 100), r.uniform(0, 100)) for i in range(n + 1)}
        D = _matrix(pts)
        stops = list(range(1, n + 1))
        nn = nearest_neighbor(D, stops, 0)
        out["nn_time"][n] = timeit(lambda: nearest_neighbor(D, stops, 0))
        out["2opt_time"][n] = timeit(lambda: two_opt(nn, D), 1)
        out["2opt_gain_pct"][n] = round(100 * (1 - tour_length(two_opt(nn, D), D) / tour_length(nn, D)), 2)
    for k in opt_sizes:
        gn, g2, tb = [], [], []
        for seed in range(10):
            r = random.Random(1000 * k + seed)
            pts = {i: (r.uniform(0, 100), r.uniform(0, 100)) for i in range(k + 1)}
            D = _matrix(pts); stops = list(range(1, k + 1))
            s = time.perf_counter(); _, opt = brute_force(D, stops, 0); tb.append(time.perf_counter() - s)
            nn = nearest_neighbor(D, stops, 0)
            gn.append(100 * (tour_length(nn, D) / opt - 1))
            g2.append(100 * (tour_length(two_opt(nn, D), D) / opt - 1))
        out["gap_nn_pct"][k] = round(statistics.mean(gn), 2)
        out["gap_2opt_pct"][k] = round(statistics.mean(g2), 2)
        out["brute_time"][k] = statistics.mean(tb)
    return out


def bench_optimization(folder="data"):
    """Baseline vs optimised planner (sort once + NumPy knapsack) - results must be identical."""
    out, vehicle = {}, Vehicle()
    cases = {}
    for name, cfg in CONFIG.items():
        cases[name] = (Graph.from_json(f"{folder}/{name}_graph.json"), read_parcels(f"{folder}/{name}_parcels.csv"), cfg["vehicles"])
    g = synthetic_graph(200, 5)
    cases["xlarge"] = (g, gen_parcels([n for n in g.nodes if n != DEPOT], 2000, 5, 48), 40)
    for name, (g, parcels, vans) in cases.items():
        row = {"parcels": len(parcels)}
        for label, fast in (("baseline", False), ("optimised", True)):
            tm = Timer(); s = time.perf_counter()
            trips, und, _ = plan(parcels, g, DEPOT, vehicle, vans, timer=tm, fast=fast)
            row[label] = {"total_s": time.perf_counter() - s, "stages_s": dict(tm.t), "summary": summarize(trips, und)}
        row["identical"] = row["baseline"]["summary"] == row["optimised"]["summary"]
        row["speedup"] = row["baseline"]["total_s"] / row["optimised"]["total_s"]
        out[name] = row
    return out


def bench_pipeline(folder="data"):
    out, vehicle = {}, Vehicle()
    for name, cfg in CONFIG.items():
        g = Graph.from_json(f"{folder}/{name}_graph.json")
        parcels = read_parcels(f"{folder}/{name}_parcels.csv")
        tm = Timer(); s = time.perf_counter()
        trips, und, _ = plan(parcels, g, DEPOT, vehicle, cfg["vehicles"], timer=tm)
        total = time.perf_counter() - s
        out[name] = {"parcels": len(parcels), "nodes": len(g.nodes), "total_s": total,
                     "stages_s": {k: tm.t.get(k, 0.0) for k in ("sort", "knapsack", "dijkstra", "tsp")},
                     "summary": summarize(trips, und)}
    return out


# ------------------------------------------------------------------ charts
def _lines(ax, series, title, xlabel, ylabel, logy=True):
    for label, d in series.items():
        pts = [(k, v) for k, v in d.items() if v is not None]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], marker="o", label=label)
    ax.set_title(title); ax.set_xlabel(xlabel); ax.set_ylabel(ylabel)
    if logy: ax.set_yscale("log")
    ax.grid(alpha=0.3); ax.legend()


def make_charts(R, folder="outputs/charts"):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    _lines(ax, R["sorting"], "Parcel sorting runtime", "number of parcels (n)", "seconds (log)")
    fig.tight_layout(); fig.savefig(f"{folder}/1_sorting_runtime.png", dpi=130); plt.close(fig)

    fig, axs = plt.subplots(1, 2, figsize=(12, 4.5))
    k = R["knapsack"]
    _lines(axs[0], {"DP 1-D (weight)": k["dp1d"], "DP 2-D (weight+volume)": k["dp2d"], "DP 2-D NumPy": k["dp2d_numpy"], "Greedy ratio": k["greedy"]},
           "Knapsack runtime (capacity 40 kg / 50 L)", "candidate parcels (n)", "seconds (log)")
    axs[1].bar([str(n) for n in k["greedy_quality_pct"]], list(k["greedy_quality_pct"].values()), color="#4c72b0")
    axs[1].axhline(100, color="k", ls="--", lw=1); axs[1].set_ylim(80, 102)
    axs[1].set_title("Greedy value as % of DP optimum (avg of 10 runs)")
    axs[1].set_xlabel("candidate parcels (n)"); axs[1].set_ylabel("% of optimal")
    fig.tight_layout(); fig.savefig(f"{folder}/2_knapsack_runtime_quality.png", dpi=130); plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    gr = R["graph"]
    _lines(ax, {"Dijkstra (heap), 1 source": gr["dijkstra_heap"], "Dijkstra (naive O(V^2)), 1 source": gr["dijkstra_naive"],
                "All-pairs via Dijkstra": gr["all_pairs_dijkstra"], "Floyd-Warshall": gr["floyd_warshall"]},
           "Shortest-path runtime", "graph nodes (V)", "seconds (log)")
    fig.tight_layout(); fig.savefig(f"{folder}/3_dijkstra_runtime.png", dpi=130); plt.close(fig)

    fig, axs = plt.subplots(1, 2, figsize=(12, 4.5))
    t = R["tsp"]
    _lines(axs[0], {"Nearest Neighbour": t["nn_time"], "2-opt refinement": t["2opt_time"]},
           "TSP heuristic runtime", "delivery stops", "seconds (log)")
    ks = list(t["gap_nn_pct"])
    axs[1].plot(ks, [t["gap_nn_pct"][x] for x in ks], marker="o", label="Nearest Neighbour")
    axs[1].plot(ks, [t["gap_2opt_pct"][x] for x in ks], marker="s", label="NN + 2-opt")
    axs[1].set_title("Route-length gap vs optimal (brute force)"); axs[1].set_xlabel("delivery stops")
    axs[1].set_ylabel("% longer than optimal"); axs[1].grid(alpha=0.3); axs[1].legend()
    fig.tight_layout(); fig.savefig(f"{folder}/4_tsp_runtime_quality.png", dpi=130); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4.8))
    names = list(R["pipeline"]); bottom = [0] * len(names)
    for stage, c in zip(("sort", "knapsack", "dijkstra", "tsp"), ("#55a868", "#c44e52", "#4c72b0", "#dd8452")):
        vals = [R["pipeline"][n]["stages_s"][stage] for n in names]
        ax.bar(names, vals, bottom=bottom, label=stage, color=c)
        bottom = [b + v for b, v in zip(bottom, vals)]
    ax.set_title("End-to-end pipeline: time per stage"); ax.set_ylabel("seconds"); ax.legend()
    for i, n in enumerate(names):
        ax.text(i, bottom[i], f"{R['pipeline'][n]['parcels']} parcels", ha="center", va="bottom", fontsize=8)
    fig.tight_layout(); fig.savefig(f"{folder}/5_pipeline_breakdown.png", dpi=130); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4.8))
    names = list(R["optimization"]); x = range(len(names))
    base = [R["optimization"][n]["baseline"]["total_s"] for n in names]
    opt = [R["optimization"][n]["optimised"]["total_s"] for n in names]
    ax.bar([i - 0.2 for i in x], base, 0.4, label="baseline", color="#c44e52")
    ax.bar([i + 0.2 for i in x], opt, 0.4, label="optimised (sort once + NumPy DP)", color="#55a868")
    for i, n in enumerate(names):
        ax.text(i, max(base[i], opt[i]), f"{R['optimization'][n]['speedup']:.1f}x", ha="center", va="bottom", fontsize=9)
    ax.set_xticks(list(x)); ax.set_xticklabels([f"{n}\n({R['optimization'][n]['parcels']} parcels)" for n in names])
    ax.set_yscale("log"); ax.set_ylabel("seconds (log)"); ax.set_title("Optimisation: baseline vs optimised planner")
    ax.legend(); fig.tight_layout(); fig.savefig(f"{folder}/6_optimization_speedup.png", dpi=130); plt.close(fig)


def run_all(folder="data", out="outputs"):
    R = {"sorting": bench_sorting(), "knapsack": bench_knapsack(), "graph": bench_graph(),
         "tsp": bench_tsp(), "pipeline": bench_pipeline(folder), "optimization": bench_optimization(folder)}
    with open(f"{out}/benchmark_results.json", "w") as f:
        json.dump(R, f, indent=1, default=str)
    make_charts(R, f"{out}/charts")
    return R
