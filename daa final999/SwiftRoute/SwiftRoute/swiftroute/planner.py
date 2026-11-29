"""Integration layer: sort -> DP box filling -> Dijkstra -> TSP route -> schedule, repeated until
every parcel is delivered (multi-trip, multi-van dispatch)."""
import heapq
import time
from contextlib import contextmanager
from dataclasses import dataclass, field

from .graph import dijkstra, reconstruct
from .knapsack import knapsack_1d, knapsack_2d, knapsack_2d_np
from .sorting import ALGORITHMS
from .tsp import nearest_neighbor, tour_length, two_opt


class Timer:
    def __init__(self):
        self.t = {}

    @contextmanager
    def track(self, name):
        s = time.perf_counter()
        try:
            yield
        finally:
            self.t[name] = self.t.get(name, 0.0) + time.perf_counter() - s


@dataclass
class Trip:
    tid: int
    vehicle: int
    start: float
    end: float
    parcels: list
    weight: int
    volume: int
    value: int
    tour: list
    path: list
    length: float
    method: str
    lengths: dict = field(default_factory=dict)
    arrivals: dict = field(default_factory=dict)
    late: list = field(default_factory=list)


def schedule(tour, D, start_h, vehicle):
    t, cur, arr = start_h, tour[0], {}
    for v in tour[1:]:
        t += D[cur][v] / vehicle.speed_kmph
        arr[v] = t
        t += vehicle.service_min / 60
        cur = v
    t += D[cur][tour[0]] / vehicle.speed_kmph
    return arr, t


def plan(parcels, g, depot, vehicle, n_vehicles=1, pool=30, sort_algo="merge", use_volume=True, timer=None, fast=False):
    """fast=True enables the two optimisations found in Phase 4: sort ONCE (removing parcels keeps the order)
    and a vectorised NumPy knapsack. Results are identical to fast=False."""
    timer = timer or Timer()
    cache = {}

    def sp(src):
        if src not in cache:
            with timer.track("dijkstra"):
                cache[src] = dijkstra(g, src)
        return cache[src]

    remaining, trips, undeliverable = list(parcels), [], []
    ordered = None
    kn2d = knapsack_2d_np if fast else knapsack_2d
    free = [(0.0, v) for v in range(1, n_vehicles + 1)]
    heapq.heapify(free)

    while remaining:
        if ordered is None or not fast:
            with timer.track("sort"):                  # Phase 2a
                ordered = ALGORITHMS[sort_algo](remaining)
        cand = ordered[:pool]
        w = [p.weight for p in cand]
        vol = [p.volume for p in cand]
        val = [p.score for p in cand]
        with timer.track("knapsack"):                  # Phase 2b
            if use_volume:
                best, idx = kn2d(w, vol, val, vehicle.cap_weight, vehicle.cap_volume)
            else:
                best, idx, _ = knapsack_1d(w, val, vehicle.cap_weight)
        if not idx:                                    # parcel too big for the van
            undeliverable.append(cand[0])
            remaining.remove(cand[0])
            ordered = [x for x in ordered if x.pid != cand[0].pid]
            continue
        chosen = [cand[i] for i in idx]
        ids = {p.pid for p in chosen}
        remaining = [p for p in remaining if p.pid not in ids]
        ordered = [p for p in ordered if p.pid not in ids]
        start, vid = heapq.heappop(free)

        stops = sorted({p.dest for p in chosen})
        nodes = [depot] + stops
        D = {u: {v: sp(u)[0][v] for v in nodes} for u in nodes}   # Phase 3a (Dijkstra)

        with timer.track("tsp"):                       # Phase 3b
            dl = {s: min(p.deadline for p in chosen if p.dest == s) for s in stops}
            lo, hi = min(dl.values()), max(dl.values())
            urg = {s: (1 - (dl[s] - lo) / (hi - lo)) if hi > lo else 0.5 for s in stops}
            nn = nearest_neighbor(D, stops, depot)
            cands = {"NN": nn, "NN+2opt": two_opt(nn, D),
                     "UrgentNN": nearest_neighbor(D, stops, depot, urg, 0.5)}
            scored = {}
            for name, tour in cands.items():
                arr, end = schedule(tour, D, start, vehicle)
                late = [p.pid for p in chosen if arr[p.dest] > p.deadline + 1e-9]
                scored[name] = (len(late), tour_length(tour, D), tour, arr, end, late)
            method = min(scored, key=lambda m: (scored[m][0], scored[m][1]))
            n_late, length, tour, arr, end, late = scored[method]

        path = [depot]
        for i in range(len(tour)):
            a, b = tour[i], tour[(i + 1) % len(tour)]
            path.extend(reconstruct(sp(a)[1], a, b)[1:])
        trips.append(Trip(len(trips) + 1, vid, start, end, chosen, sum(w[i] for i in idx),
                          sum(vol[i] for i in idx), best, tour, path, length, method,
                          {m: round(s[1], 2) for m, s in scored.items()}, arr, late))
        heapq.heappush(free, (end + vehicle.reload_min / 60, vid))
    return trips, undeliverable, timer


def summarize(trips, undeliverable=()):
    delivered = sum(len(t.parcels) for t in trips)
    late = sum(len(t.late) for t in trips)
    return {
        "trips": len(trips), "delivered": delivered, "undeliverable": len(undeliverable),
        "total_km": round(sum(t.length for t in trips), 2),
        "late_parcels": late,
        "on_time_pct": round(100 * (delivered - late) / delivered, 1) if delivered else 0.0,
        "makespan_h": round(max((t.end for t in trips), default=0), 2),
        "total_value": sum(t.value for t in trips),
    }


def hhmm(h):
    return f"{int(h):02d}:{int(round((h - int(h)) * 60)) % 60:02d}"


def render_trip(t, vehicle):
    L = [f"Trip {t.tid} | Van {t.vehicle} | depart {hhmm(t.start)}h -> back {hhmm(t.end)}h | "
         f"load {t.weight}/{vehicle.cap_weight} kg, {t.volume}/{vehicle.cap_volume} L | SwiftScore {t.value}",
         f"  route method: {t.method}   candidate lengths (km): {t.lengths}",
         "  stops: " + " -> ".join(t.tour) + " -> DEPOT  (" + f"{t.length:.2f} km)",
         "  full road path: " + " > ".join(t.path)]
    for p in sorted(t.parcels, key=lambda p: t.tour.index(p.dest)):
        ok = "LATE" if p.pid in t.late else "ok"
        L.append(f"    {p.pid} -> {p.dest:<18} {p.weight:>2}kg {p.volume:>2}L prio {p.priority} "
                 f"deadline {p.deadline:>4}h  ETA {hhmm(t.arrivals[p.dest])}h  [{ok}]")
    return "\n".join(L)


def export_plan(trips, vehicle, csv_path, json_path):
    """Write the plan as CSV (one row per parcel) and JSON (one object per trip)."""
    import csv
    import json
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["trip", "van", "depart_h", "stop_order", "destination", "parcel", "weight_kg", "volume_l",
                    "priority", "deadline_h", "eta_h", "status"])
        for t in trips:
            for p in sorted(t.parcels, key=lambda x: t.tour.index(x.dest)):
                w.writerow([t.tid, t.vehicle, round(t.start, 2), t.tour.index(p.dest), p.dest, p.pid, p.weight,
                            p.volume, p.priority, p.deadline, round(t.arrivals[p.dest], 2),
                            "LATE" if p.pid in t.late else "on-time"])
    with open(json_path, "w") as f:
        json.dump([{"trip": t.tid, "van": t.vehicle, "depart_h": round(t.start, 2), "return_h": round(t.end, 2),
                    "parcels": [p.pid for p in t.parcels], "weight_kg": t.weight, "volume_l": t.volume,
                    "swiftscore": t.value, "stops": t.tour, "road_path": t.path, "length_km": round(t.length, 2),
                    "method": t.method, "late": t.late} for t in trips], f, indent=1)
