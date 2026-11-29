"""Phase 3a - Customer/road graph + shortest paths.
Representation: undirected weighted adjacency list {node: {neighbour: km}}.
Algorithms: Dijkstra (binary heap), Dijkstra (naive O(V^2)), Floyd-Warshall (verification)."""
import heapq
import json
import math
import random

INF = float("inf")


class Graph:
    def __init__(self):
        self.adj, self.pos = {}, {}

    def add_node(self, u, pos=None):
        self.adj.setdefault(u, {})
        if pos is not None:
            self.pos[u] = tuple(pos)

    def add_edge(self, u, v, w):
        self.add_node(u); self.add_node(v)
        self.adj[u][v] = w
        self.adj[v][u] = w

    @property
    def nodes(self):
        return list(self.adj)

    def edge_list(self):
        seen, out = set(), []
        for u in self.adj:
            for v, w in self.adj[u].items():
                if (v, u) not in seen:
                    seen.add((u, v)); out.append([u, v, w])
        return out

    def to_json(self, path):
        with open(path, "w") as f:
            json.dump({"nodes": {n: list(self.pos.get(n, [])) for n in self.adj},
                       "edges": self.edge_list()}, f, indent=1)

    @classmethod
    def from_json(cls, path):
        with open(path) as f:
            d = json.load(f)
        g = cls()
        for n, p in d["nodes"].items():
            g.add_node(n, p or None)
        for u, v, w in d["edges"]:
            g.add_edge(u, v, w)
        return g


def dijkstra(g, src):
    dist = {u: INF for u in g.adj}
    prev = {}
    dist[src] = 0
    pq = [(0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, w in g.adj[u].items():
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd; prev[v] = u
                heapq.heappush(pq, (nd, v))
    return dist, prev


def dijkstra_naive(g, src):
    dist = {u: INF for u in g.adj}
    dist[src] = 0
    done = set()
    for _ in range(len(g.adj)):
        u = min((x for x in g.adj if x not in done), key=lambda x: dist[x], default=None)
        if u is None or dist[u] == INF:
            break
        done.add(u)
        for v, w in g.adj[u].items():
            if dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
    return dist


def reconstruct(prev, src, dst):
    path = [dst]
    while path[-1] != src:
        path.append(prev[path[-1]])
    return path[::-1]


def floyd_warshall(g):
    nodes = g.nodes
    d = {u: {v: (0 if u == v else g.adj[u].get(v, INF)) for v in nodes} for u in nodes}
    for k in nodes:
        for i in nodes:
            for j in nodes:
                if d[i][k] + d[k][j] < d[i][j]:
                    d[i][j] = d[i][k] + d[k][j]
    return d


def haversine_km(p, q):
    """p, q = (lon, lat) in degrees."""
    lon1, lat1, lon2, lat2 = map(math.radians, (p[0], p[1], q[0], q[1]))
    a = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(a))


def euclid(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])


def build_geo_graph(pos, dist_fn, k=3, seed=0, jitter=(1.0, 1.0)):
    """k-nearest-neighbour road network; extra edges added until connected."""
    rng, g, names = random.Random(seed), Graph(), list(pos)
    for n in names:
        g.add_node(n, pos[n])
    for u in names:
        near = sorted((dist_fn(pos[u], pos[v]), v) for v in names if v != u)[:k]
        for d, v in near:
            if v not in g.adj[u]:
                g.add_edge(u, v, round(d * rng.uniform(*jitter), 2))
    while True:  # connect components with the shortest bridging edge
        comp, seen = [], set()
        for s in names:
            if s in seen: continue
            c, stack = set(), [s]
            while stack:
                x = stack.pop()
                if x in c: continue
                c.add(x); stack.extend(g.adj[x])
            seen |= c; comp.append(c)
        if len(comp) == 1:
            return g
        a = comp[0]
        d, u, v = min((dist_fn(pos[u], pos[v]), u, v) for u in a for v in names if v not in a)
        g.add_edge(u, v, round(d * rng.uniform(*jitter), 2))
