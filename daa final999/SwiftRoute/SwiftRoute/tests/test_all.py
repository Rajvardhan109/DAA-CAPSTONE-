import os, random, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from swiftroute.datagen import DEPOT, gen_parcels, synthetic_graph
from swiftroute.graph import dijkstra, dijkstra_naive, floyd_warshall, reconstruct
from swiftroute.knapsack import brute_force, greedy_ratio, knapsack_1d, knapsack_2d, knapsack_2d_np
from swiftroute.models import Vehicle
from swiftroute.planner import export_plan, plan, summarize
from swiftroute.sorting import ALGORITHMS, default_key
from swiftroute.tsp import brute_force as tsp_brute, nearest_neighbor, tour_length, two_opt


class T(unittest.TestCase):
    def test_sorts(self):
        g = synthetic_graph(10, 1)
        ps = gen_parcels(g.nodes[1:], 200, 5, 30)
        ref = sorted(ps, key=default_key)
        for name, f in ALGORITHMS.items():
            self.assertEqual(f(ps), ref, name)

    def test_knapsack_vs_bruteforce(self):
        r = random.Random(3)
        for _ in range(30):
            n = r.randint(1, 10)
            w = [r.randint(1, 9) for _ in range(n)]; v = [r.randint(1, 9) for _ in range(n)]
            val = [r.randint(1, 50) for _ in range(n)]
            best, idx, _ = knapsack_1d(w, val, 15)
            self.assertEqual(best, brute_force(w, val, 15))
            self.assertLessEqual(sum(w[i] for i in idx), 15)
            self.assertEqual(sum(val[i] for i in idx), best)
            b2, i2 = knapsack_2d(w, v, val, 15, 12)
            self.assertEqual(b2, brute_force(w, val, 15, v, 12))
            self.assertLessEqual(sum(v[i] for i in i2), 12)
            self.assertLessEqual(greedy_ratio(w, val, 15)[0], best)

    def test_shortest_paths(self):
        g = synthetic_graph(40, 9)
        fw = floyd_warshall(g)
        for s in g.nodes[:6]:
            d, prev = dijkstra(g, s)
            dn = dijkstra_naive(g, s)
            for t in g.nodes:
                self.assertAlmostEqual(d[t], fw[s][t]); self.assertAlmostEqual(dn[t], d[t])
                path = reconstruct(prev, s, t)
                self.assertAlmostEqual(sum(g.adj[a][b] for a, b in zip(path, path[1:])), d[t])

    def test_tsp(self):
        r = random.Random(4)
        for _ in range(10):
            pts = {i: (r.random() * 50, r.random() * 50) for i in range(8)}
            D = {i: {j: ((pts[i][0] - pts[j][0]) ** 2 + (pts[i][1] - pts[j][1]) ** 2) ** .5 for j in pts} for i in pts}
            nn = nearest_neighbor(D, list(range(1, 8)), 0); o2 = two_opt(nn, D)
            _, opt = tsp_brute(D, list(range(1, 8)), 0)
            self.assertLessEqual(tour_length(o2, D), tour_length(nn, D) + 1e-9)
            self.assertLessEqual(opt, tour_length(o2, D) + 1e-9)
            self.assertEqual(sorted(o2), list(range(8)))

    def test_pipeline_delivers_everything_once(self):
        g = synthetic_graph(25, 2); ps = gen_parcels(g.nodes[1:], 80, 6, 24); veh = Vehicle()
        trips, und, _ = plan(ps, g, DEPOT, veh, 2)
        ids = [p.pid for t in trips for p in t.parcels]
        self.assertEqual(sorted(ids), sorted(p.pid for p in ps)); self.assertEqual(und, [])
        for t in trips:
            self.assertLessEqual(t.weight, veh.cap_weight); self.assertLessEqual(t.volume, veh.cap_volume)
            self.assertEqual(t.path[0], DEPOT); self.assertEqual(t.path[-1], DEPOT)

    def test_numpy_knapsack_matches_pure_python(self):
        r = random.Random(8)
        for _ in range(25):
            n = r.randint(1, 25)
            w = [r.randint(1, 12) for _ in range(n)]; v = [r.randint(1, 15) for _ in range(n)]
            val = [r.randint(1, 70) for _ in range(n)]
            self.assertEqual(knapsack_2d(w, v, val, 40, 50), knapsack_2d_np(w, v, val, 40, 50))

    def test_fast_planner_gives_identical_plan(self):
        g = synthetic_graph(30, 4); ps = gen_parcels(g.nodes[1:], 120, 7, 30); veh = Vehicle()
        a, _, _ = plan(ps, g, DEPOT, veh, 3)
        b, _, _ = plan(ps, g, DEPOT, veh, 3, fast=True)
        self.assertEqual(summarize(a), summarize(b))
        self.assertEqual([[p.pid for p in t.parcels] for t in a], [[p.pid for p in t.parcels] for t in b])

    def test_export_plan(self):
        import csv, json, tempfile
        g = synthetic_graph(15, 3); ps = gen_parcels(g.nodes[1:], 25, 2, 20); veh = Vehicle()
        trips, _, _ = plan(ps, g, DEPOT, veh, 1)
        with tempfile.TemporaryDirectory() as d:
            export_plan(trips, veh, d + "/p.csv", d + "/p.json")
            self.assertEqual(len(list(csv.DictReader(open(d + "/p.csv")))), 25)
            self.assertEqual(len(json.load(open(d + "/p.json"))), len(trips))


if __name__ == "__main__":
    unittest.main(verbosity=2)
