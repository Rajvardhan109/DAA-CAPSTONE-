"""Phase 3b - Delivery route: Nearest-Neighbour TSP approximation (+ 2-opt refinement).
D is the shortest-path distance table between stops (built from Dijkstra)."""
from itertools import permutations


def tour_length(tour, D):
    """Closed tour: depot -> ... -> last -> depot."""
    return sum(D[tour[i]][tour[(i + 1) % len(tour)]] for i in range(len(tour)))


def nearest_neighbor(D, stops, depot, urgency=None, alpha=0.0):
    """Greedy NN. With urgency (0..1 per stop) and alpha>0 the distance is discounted for
    urgent stops: cost = d * (1 - alpha*urgency)  -> 'Urgency-aware NN' (our extension)."""
    todo, tour, cur = set(stops), [depot], depot
    while todo:
        nxt = min(sorted(todo), key=lambda v: D[cur][v] * (1 - alpha * urgency[v]) if urgency else D[cur][v])
        tour.append(nxt); todo.remove(nxt); cur = nxt
    return tour


def two_opt(tour, D):
    best, improved = tour[:], True
    while improved:
        improved = False
        for i in range(1, len(best) - 1):
            for j in range(i + 1, len(best)):
                a, b, c = best[i - 1], best[i], best[j]
                d = best[(j + 1) % len(best)]
                if D[a][c] + D[b][d] - D[a][b] - D[c][d] < -1e-9:
                    best[i:j + 1] = reversed(best[i:j + 1])
                    improved = True
    return best


def brute_force(D, stops, depot):
    best, best_len = None, float("inf")
    for perm in permutations(stops):
        t = [depot, *perm]
        L = tour_length(t, D)
        if L < best_len:
            best, best_len = t, L
    return best, best_len
