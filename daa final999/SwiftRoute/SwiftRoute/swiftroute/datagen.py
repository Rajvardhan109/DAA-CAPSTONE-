"""Sample dataset generator (deterministic seeds). Creates data/<name>_graph.json + data/<name>_parcels.csv.
 small  : 16 real localities around Sohna-Gurugram (approximate coordinates), 15 parcels, 1 van
 medium : 30-node synthetic city, 60 parcels, 2 vans
 large  : 120-node synthetic city, 500 parcels, 15 vans
"""
import csv
import os
import random

from .graph import build_geo_graph, euclid, haversine_km
from .models import Parcel

DEPOT = "DEPOT"
CONFIG = {
    "small": dict(vehicles=1, max_deadline=14),
    "medium": dict(vehicles=3, max_deadline=24),
    "large": dict(vehicles=15, max_deadline=48),
}

# (lon, lat) - approximate, for demonstration only
GURUGRAM = {
    "DEPOT": (77.0690, 28.2635),           # KRMU / Sohna depot
    "Sohna Chowk": (77.0680, 28.2480),
    "Sector 82": (77.0200, 28.3980),
    "Badshahpur": (77.0420, 28.3980),
    "Vatika Chowk": (77.0510, 28.4020),
    "Sector 49": (77.0490, 28.4120),
    "Sector 56": (77.1000, 28.4240),
    "Golf Course Road": (77.1010, 28.4350),
    "Huda City Centre": (77.0720, 28.4590),
    "Sector 14": (77.0300, 28.4670),
    "IFFCO Chowk": (77.0720, 28.4720),
    "Sikanderpur": (77.0930, 28.4810),
    "DLF Phase 3": (77.0950, 28.4930),
    "Cyber Hub": (77.0890, 28.4950),
    "Udyog Vihar": (77.0840, 28.5030),
    "Palam Vihar": (77.0230, 28.5150),
}


def gen_parcels(dests, n, seed, max_deadline):
    rng = random.Random(seed)
    return [Parcel(f"P{i + 1:03d}", rng.choice(dests), rng.randint(1, 12), rng.randint(1, 15),
                   rng.randint(1, 5), round(rng.uniform(2, max_deadline), 1)) for i in range(n)]


def write_parcels(parcels, path):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pid", "dest", "weight_kg", "volume_l", "priority", "deadline_h"])
        for p in parcels:
            w.writerow([p.pid, p.dest, p.weight, p.volume, p.priority, p.deadline])


def read_parcels(path):
    with open(path) as f:
        return [Parcel(r["pid"], r["dest"], int(r["weight_kg"]), int(r["volume_l"]),
                       int(r["priority"]), float(r["deadline_h"])) for r in csv.DictReader(f)]


def synthetic_graph(n_nodes, seed):
    rng = random.Random(seed)
    pos = {DEPOT: (15.0, 15.0)}
    for i in range(1, n_nodes):
        pos[f"C{i:03d}"] = (round(rng.uniform(0, 30), 2), round(rng.uniform(0, 30), 2))
    return build_geo_graph(pos, euclid, k=3, seed=seed, jitter=(1.0, 1.25))


def make_all(folder="data"):
    os.makedirs(folder, exist_ok=True)
    specs = {
        "small": (build_geo_graph(GURUGRAM, haversine_km, k=3, seed=7, jitter=(1.15, 1.40)), 15, 11),
        "medium": (synthetic_graph(30, 21), 60, 22),
        "large": (synthetic_graph(120, 33), 500, 33),
    }
    for name, (g, n_parcels, seed) in specs.items():
        dests = [n for n in g.nodes if n != DEPOT]
        parcels = gen_parcels(dests, n_parcels, seed, CONFIG[name]["max_deadline"])
        g.to_json(f"{folder}/{name}_graph.json")
        write_parcels(parcels, f"{folder}/{name}_parcels.csv")
        print(f"[data] {name:6s}: {len(g.nodes):4d} nodes, {len(g.edge_list()):4d} edges, {n_parcels:4d} parcels")
