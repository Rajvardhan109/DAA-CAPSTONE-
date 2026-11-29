"""Phase 2b - Box filling with Dynamic Programming (0/1 knapsack).
 * knapsack_1d : weight constraint only (classic table, used for DP evidence)
 * knapsack_2d : weight AND volume constraints (used by the planner)
 * greedy_ratio: approximation baseline (value/weight) for comparison
"""
from itertools import combinations


def knapsack_1d(weights, values, cap):
    n = len(weights)
    dp = [[0] * (cap + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        w, v = weights[i - 1], values[i - 1]
        prev, cur = dp[i - 1], dp[i]
        for c in range(cap + 1):
            cur[c] = prev[c]
            if w <= c and prev[c - w] + v > cur[c]:
                cur[c] = prev[c - w] + v
    chosen, c = [], cap
    for i in range(n, 0, -1):
        if dp[i][c] != dp[i - 1][c]:
            chosen.append(i - 1)
            c -= weights[i - 1]
    chosen.reverse()
    return dp[n][cap], chosen, dp


def knapsack_2d(weights, volumes, values, cap_w, cap_v):
    n = len(weights)
    dp = [[[0] * (cap_v + 1) for _ in range(cap_w + 1)] for _ in range(n + 1)]
    for i in range(1, n + 1):
        w, vol, val = weights[i - 1], volumes[i - 1], values[i - 1]
        prev, cur = dp[i - 1], dp[i]
        for a in range(cap_w + 1):
            pa, ca = prev[a], cur[a]
            pw = prev[a - w] if w <= a else None
            for b in range(cap_v + 1):
                best = pa[b]
                if pw is not None and vol <= b:
                    cand = pw[b - vol] + val
                    if cand > best:
                        best = cand
                ca[b] = best
    chosen, a, b = [], cap_w, cap_v
    for i in range(n, 0, -1):
        if dp[i][a][b] != dp[i - 1][a][b]:
            chosen.append(i - 1)
            a -= weights[i - 1]
            b -= volumes[i - 1]
    chosen.reverse()
    return dp[n][cap_w][cap_v], chosen


def knapsack_2d_np(weights, volumes, values, cap_w, cap_v):
    """Vectorised 2-D knapsack (NumPy). Same result and tie-breaking as knapsack_2d, much faster."""
    import numpy as np
    n = len(weights)
    dp = np.zeros((n + 1, cap_w + 1, cap_v + 1), dtype=np.int32)
    for i in range(1, n + 1):
        w, vol, val = weights[i - 1], volumes[i - 1], values[i - 1]
        dp[i] = dp[i - 1]
        if w <= cap_w and vol <= cap_v:
            tgt = dp[i, w:, vol:]
            np.maximum(tgt, dp[i - 1, :cap_w + 1 - w, :cap_v + 1 - vol] + val, out=tgt)
    chosen, a, b = [], cap_w, cap_v
    for i in range(n, 0, -1):
        if dp[i, a, b] != dp[i - 1, a, b]:
            chosen.append(i - 1)
            a -= weights[i - 1]
            b -= volumes[i - 1]
    chosen.reverse()
    return int(dp[n, cap_w, cap_v]), chosen


def greedy_ratio(weights, values, cap):
    order = sorted(range(len(weights)), key=lambda i: values[i] / weights[i], reverse=True)
    total, used, chosen = 0, 0, []
    for i in order:
        if used + weights[i] <= cap:
            used += weights[i]; total += values[i]; chosen.append(i)
    return total, sorted(chosen)


def brute_force(weights, values, cap, volumes=None, cap_v=None):
    """Exhaustive search (testing only, n <= ~15)."""
    n, best = len(weights), 0
    for r in range(n + 1):
        for comb in combinations(range(n), r):
            if sum(weights[i] for i in comb) > cap:
                continue
            if volumes is not None and sum(volumes[i] for i in comb) > cap_v:
                continue
            best = max(best, sum(values[i] for i in comb))
    return best
