"""Draws the system architecture diagram -> outputs/screenshots/architecture.png"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch


def box(ax, x, y, w, h, title, sub, color):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=color, ec="#2b2b2b", lw=1.2))
    ax.text(x + w / 2, y + h * 0.66, title, ha="center", va="center", fontsize=10.5, weight="bold")
    ax.text(x + w / 2, y + h * 0.28, sub, ha="center", va="center", fontsize=8.2, color="#222")


def arrow(ax, x1, y1, x2, y2, style="-|>", rad=0.0, color="#333"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle=style, color=color, lw=1.5, connectionstyle=f"arc3,rad={rad}"))


def main(out="outputs/screenshots/architecture.png"):
    fig, ax = plt.subplots(figsize=(12, 5.6))
    ax.set_xlim(0, 12); ax.set_ylim(0, 5.6); ax.axis("off")
    W, H = 2.15, 1.05
    box(ax, 0.2, 4.0, 2.5, H, "INPUT", "parcels.csv + graph.json", "#e8eaf6")
    box(ax, 3.2, 4.0, W, H, "1  SORT", "merge sort: deadline,\npriority (Phase 2a)", "#c8e6c9")
    box(ax, 5.9, 4.0, W, H, "2  BOX FILLING", "top-30 pool -> 2-D\nknapsack DP (Phase 2b)", "#ffcdd2")
    box(ax, 8.6, 4.0, 3.2, H, "3  SHORTEST PATHS", "Dijkstra from depot and every\nstop -> distance table (Phase 3a)", "#bbdefb")
    box(ax, 8.6, 2.3, 3.2, H, "4  ROUTE (TSP)", "NN, NN+2-opt, Urgency-NN ->\npick fewest late, then shortest", "#ffe0b2")
    box(ax, 5.9, 2.3, W, H, "5  SCHEDULE", "road path, ETA per stop,\nlate-parcel check", "#d1c4e9")
    box(ax, 3.2, 2.3, W, H, "NEXT TRIP", "next free van takes the\nremaining parcels", "#fff9c4")
    box(ax, 0.2, 0.35, 11.6, 1.0, "OUTPUT", "trace  |  plan CSV / JSON  |  route maps and Gantt  |  runtime charts  |  dashboard.html  |  report", "#e0f2f1")
    for (x1, y1, x2, y2) in [(2.7, 4.52, 3.2, 4.52), (5.35, 4.52, 5.9, 4.52), (8.05, 4.52, 8.6, 4.52),
                            (10.2, 4.0, 10.2, 3.35), (8.6, 2.82, 8.05, 2.82), (5.9, 2.82, 5.35, 2.82)]:
        arrow(ax, x1, y1, x2, y2)
    arrow(ax, 4.27, 3.35, 4.27, 4.0, rad=0.0, color="#b71c1c")
    ax.text(4.4, 3.65, "repeat until\nall parcels\ndelivered", fontsize=8, color="#b71c1c", va="center")
    arrow(ax, 7.0, 2.3, 7.0, 1.35)
    ax.set_title("SwiftRoute - system architecture", fontsize=13, weight="bold")
    fig.tight_layout(); fig.savefig(out, dpi=140); plt.close(fig)


if __name__ == "__main__":
    main()
