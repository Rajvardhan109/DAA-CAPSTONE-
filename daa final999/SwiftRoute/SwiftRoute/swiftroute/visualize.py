"""Screenshots / evidence images (matplotlib)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

COLORS = ["#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4", "#008080", "#9a6324", "#800000"]


def _base(g, ax):
    for u, v, _ in g.edge_list():
        (x1, y1), (x2, y2) = g.pos[u], g.pos[v]
        ax.plot([x1, x2], [y1, y2], color="#cfcfcf", lw=0.8, zorder=1)
    xs, ys = zip(*[g.pos[n] for n in g.nodes])
    ax.scatter(xs, ys, s=14, color="#9e9e9e", zorder=2)


def plot_route(g, trip, depot, out, title=None):
    fig, ax = plt.subplots(figsize=(9, 7))
    _base(g, ax)
    for a, b in zip(trip.path, trip.path[1:]):
        ax.annotate("", xy=g.pos[b], xytext=g.pos[a],
                    arrowprops=dict(arrowstyle="->", color="#d62728", lw=1.8), zorder=3)
    for k, s in enumerate(trip.tour[1:], 1):
        x, y = g.pos[s]
        ax.scatter([x], [y], s=70, color="#1f77b4", zorder=4)
        ax.annotate(f"{k}. {s}", (x, y), textcoords="offset points", xytext=(6, 6), fontsize=8, zorder=5)
    ax.scatter(*g.pos[depot], marker="*", s=300, color="gold", edgecolor="k", zorder=6)
    ax.annotate("DEPOT", g.pos[depot], textcoords="offset points", xytext=(8, -12), fontsize=9, weight="bold")
    ax.set_title(title or f"Trip {trip.tid} (Van {trip.vehicle}) - {trip.length:.1f} km via {trip.method}")
    ax.set_xlabel("x / longitude"); ax.set_ylabel("y / latitude")
    fig.tight_layout(); fig.savefig(out, dpi=130); plt.close(fig)


def plot_overview(g, trips, depot, out, max_trips=8, title="All trips"):
    fig, ax = plt.subplots(figsize=(9, 7))
    _base(g, ax)
    for t in trips[:max_trips]:
        c = COLORS[(t.tid - 1) % len(COLORS)]
        xs, ys = zip(*[g.pos[n] for n in t.path])
        ax.plot(xs, ys, color=c, lw=1.8, alpha=0.85, label=f"Trip {t.tid} ({t.length:.0f} km)")
    ax.scatter(*g.pos[depot], marker="*", s=300, color="gold", edgecolor="k", zorder=6)
    ax.set_title(f"{title} (first {min(max_trips, len(trips))} of {len(trips)} trips)")
    ax.legend(fontsize=7, loc="best"); fig.tight_layout(); fig.savefig(out, dpi=130); plt.close(fig)


def plot_dp_heatmap(dp, labels, out, title="Knapsack DP table (weight dimension)"):
    fig, ax = plt.subplots(figsize=(11, 4.5))
    im = ax.imshow(dp, aspect="auto", cmap="YlGnBu")
    ax.set_yticks(range(len(dp))); ax.set_yticklabels(["(none)"] + labels, fontsize=8)
    ax.set_xlabel("capacity used (kg)"); ax.set_ylabel("parcels considered (sorted order)")
    ax.set_title(title); fig.colorbar(im, label="best SwiftScore")
    fig.tight_layout(); fig.savefig(out, dpi=130); plt.close(fig)


def plot_gantt(trips, out, title="Van schedule"):
    """Timeline of every trip per van; red outline = trip with late parcels."""
    vans = sorted({t.vehicle for t in trips})
    fig, ax = plt.subplots(figsize=(10, max(2.5, 0.45 * len(vans) + 1.5)))
    for t in trips:
        ax.barh(vans.index(t.vehicle), t.end - t.start, left=t.start, height=0.6,
                color=COLORS[(t.tid - 1) % len(COLORS)], alpha=0.85,
                edgecolor="red" if t.late else "white", linewidth=2 if t.late else 0.8)
        if len(vans) <= 6:
            ax.text(t.start + (t.end - t.start) / 2, vans.index(t.vehicle), f"T{t.tid}", ha="center", va="center",
                    color="white", fontsize=8, weight="bold")
    ax.set_yticks(range(len(vans))); ax.set_yticklabels([f"Van {v}" for v in vans])
    ax.set_xlabel("hours from shift start"); ax.set_title(title + "  (red outline = trip with late parcel)")
    ax.grid(axis="x", alpha=0.3); fig.tight_layout(); fig.savefig(out, dpi=130); plt.close(fig)
