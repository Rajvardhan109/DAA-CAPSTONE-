"""One-file HTML dashboard (images embedded) - open outputs/dashboard.html in any browser."""
import base64
import html
import json
import os


def _img(path, alt):
    with open(path, "rb") as f:
        b = base64.b64encode(f.read()).decode()
    return f'<figure><img alt="{html.escape(alt)}" src="data:image/png;base64,{b}"><figcaption>{html.escape(alt)}</figcaption></figure>'


def build(out_dir="outputs", path=None):
    path = path or f"{out_dir}/dashboard.html"
    R = json.load(open(f"{out_dir}/benchmark_results.json"))
    plan = json.load(open(f"{out_dir}/plan_small.json"))
    cards = "".join(
        f'<div class="card"><h3>{n}</h3><p class="big">{d["summary"]["on_time_pct"]}%</p><p>on time</p>'
        f'<p>{d["parcels"]} parcels · {d["summary"]["trips"]} trips<br>{d["summary"]["total_km"]} km · {d["total_s"] * 1000:.1f} ms</p></div>'
        for n, d in R["pipeline"].items())
    rows = "".join(
        f'<tr><td>{t["trip"]}</td><td>{t["van"]}</td><td>{t["weight_kg"]} kg / {t["volume_l"]} L</td><td>{t["swiftscore"]}</td>'
        f'<td>{" → ".join(t["stops"][1:])}</td><td>{t["length_km"]}</td><td>{t["method"]}</td><td>{len(t["late"])}</td></tr>'
        for t in plan)
    opt = "".join(
        f'<tr><td>{n}</td><td>{d["parcels"]}</td><td>{d["baseline"]["total_s"] * 1000:.1f} ms</td>'
        f'<td>{d["optimised"]["total_s"] * 1000:.1f} ms</td><td>{d["speedup"]:.1f}x</td><td>{"yes" if d["identical"] else "NO"}</td></tr>'
        for n, d in R["optimization"].items())
    shots = "".join(_img(f"{out_dir}/screenshots/{f}", f) for f in
                    ("route_trip1.png", "overview_small.png", "dp_table_small.png", "gantt_large.png") if os.path.exists(f"{out_dir}/screenshots/{f}"))
    charts = "".join(_img(f"{out_dir}/charts/{f}", f) for f in sorted(os.listdir(f"{out_dir}/charts")) if f.endswith(".png"))
    doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SwiftRoute dashboard</title><style>
:root{{--bg:#fff;--fg:#1d2433;--mut:#5b6577;--card:#f3f5f9;--line:#dde2ea;--acc:#2457d6}}
@media (prefers-color-scheme:dark){{:root{{--bg:#12151c;--fg:#e8ecf4;--mut:#9aa5b8;--card:#1c212b;--line:#2c3340;--acc:#7aa2ff}}}}
body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,Segoe UI,Arial,sans-serif}}
main{{max-width:1100px;margin:auto;padding:24px}} h1{{margin:0}} h2{{margin-top:36px;border-bottom:1px solid var(--line);padding-bottom:6px}}
.sub{{color:var(--mut)}} .cards{{display:flex;gap:14px;flex-wrap:wrap}} .card{{background:var(--card);border-radius:12px;padding:14px 18px;min-width:200px;flex:1}}
.card h3{{margin:0;text-transform:capitalize}} .big{{font-size:34px;margin:4px 0;color:var(--acc);font-weight:700}} .card p{{margin:2px 0}}
.wrap{{overflow-x:auto}} table{{border-collapse:collapse;width:100%}} th,td{{border:1px solid var(--line);padding:6px 10px;text-align:left;font-size:14px}} th{{background:var(--card)}}
figure{{margin:14px 0}} img{{max-width:100%;border:1px solid var(--line);border-radius:8px;background:#fff}} figcaption{{color:var(--mut);font-size:13px}}
</style></head><body><main>
<h1>SwiftRoute</h1><p class="sub">Intelligent courier planner · sorting + knapsack DP + Dijkstra + nearest-neighbour TSP</p>
<h2>Pipeline results</h2><div class="cards">{cards}</div>
<h2>Small dataset: planned trips</h2><div class="wrap"><table><tr><th>Trip</th><th>Van</th><th>Load</th><th>SwiftScore</th><th>Stops</th><th>km</th><th>Route method</th><th>Late</th></tr>{rows}</table></div>
<h2>Optimisation: baseline vs optimised</h2><div class="wrap"><table><tr><th>Dataset</th><th>Parcels</th><th>Baseline</th><th>Optimised</th><th>Speed-up</th><th>Same plan?</th></tr>{opt}</table></div>
<h2>Screenshots</h2>{shots}<h2>Runtime charts</h2>{charts}
</main></body></html>"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(doc)
    return path
