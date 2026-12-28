"""Draws the daily dashboard snapshot (PNG) from scores.json and history.json.
Usage: python3 snapshot.py scores.json history.json out.png "19 Dec 2026"
"""
import json, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle

scores_path, hist_path, out, date_label = sys.argv[1:5]
rows = json.load(open(scores_path))["rows"]
hist = json.load(open(hist_path))

GREEN, AMBER, RED = "#1e8e3e", "#c27c0e", "#c5221f"
INK, MUTED, LINE, PANEL = "#1f1f1f", "#6b6b6b", "#e6e4df", "#f7f6f3"
col = lambda s: GREEN if s >= 75 else AMBER if s >= 50 else RED

# tallies
firsts = {}
points = {}
for h in hist:
    k = (h["ticker"], h["horizon"]); r = int(h["rank"])
    if r == 1: firsts[k] = firsts.get(k, 0) + 1
    if r <= 3: points[h["ticker"]] = points.get(h["ticker"], 0) + 4 - r
days = len({h["date"] for h in hist})
byt = {r["ticker"]: r for r in rows}
avg = lambda t: (byt[t]["score_1y"] + byt[t]["score_5y"] + byt[t]["score_10y"]) / 3
# rank change vs the previous history day
_dates = sorted({h["date"] for h in hist})
_rank = lambda d: {(h["ticker"], h["horizon"]): int(h["rank"]) for h in hist if h["date"] == d}
prev_rank = _rank(_dates[-2]) if len(_dates) > 1 else {}
winners = sorted(points, key=lambda t: (-points[t], -avg(t)))[:3]

LISTS = [("Next 1 year", "score_1y", "1-year", "upside", "analyst 12-mo"),
         ("Next 5 years", "score_5y", "5-year", "ret_5y", "expected return a year"),
         ("Next 10 years", "score_10y", "10-year", "ret_10y", "expected return a year")]
N = 10
W, H = 10.8, 25.0
fig = plt.figure(figsize=(W, H), dpi=100)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
fig.patch.set_facecolor("white")

y = H - 0.7
ax.text(0.5, y, "Daily tech stock scores", fontsize=30, color=INK, family="serif", va="top")
y -= 0.85
ax.text(0.5, y, f"{date_label}  ·  20 tech & AI stocks  ·  day {days} of tracking", fontsize=14, color=MUTED, va="top")

# podium
y -= 0.9
ax.text(0.5, y, "TOP 3 WINNERS SO FAR", fontsize=14, color=MUTED, weight="bold", va="top")
y -= 0.45
bw, gap, bh = 3.1, 0.3, 2.3
places = ["1st", "2nd", "3rd"]
for i, t in enumerate(winners):
    x = 0.5 + i * (bw + gap)
    ax.add_patch(FancyBboxPatch((x, y - bh), bw, bh, boxstyle="round,pad=0,rounding_size=0.15",
                                fc=PANEL, ec=GREEN if i == 0 else LINE, lw=3 if i == 0 else 1.2))
    ax.text(x + 0.25, y - 0.3, places[i] + " place", fontsize=13, color=MUTED, va="top")
    ax.text(x + 0.25, y - 0.75, t, fontsize=40, color=INK, family="serif", va="top")
    ax.text(x + 0.25, y - 1.6, byt[t]["name"], fontsize=13, color=MUTED, va="top")
    ax.text(x + 0.25, y - 1.95, f"{points[t]} points", fontsize=14, color=GREEN, weight="bold", va="top")
y -= bh + 0.35
ax.text(0.5, y, "Each day in each list: #1 = 3 points, #2 = 2, #3 = 1. Points add up over time.",
        fontsize=11.5, color=MUTED, va="top")

# three lists
for title, key, hz, rk, rl in LISTS:
    y -= 0.75
    ax.text(0.5, y, title + f" — top {N}", fontsize=20, color=INK, weight="bold", va="top")
    ax.text(W - 0.5, y - 0.1, f"green % = {rl}", fontsize=11.5, color=MUTED, va="top", ha="right")
    y -= 0.55
    rs = sorted(rows, key=lambda r: -r[key])[:N]
    for i, r in enumerate(rs):
        rowh = 0.52
        cy = y - rowh / 2
        ax.text(0.5, cy, f"{i+1}.", fontsize=13, color=MUTED, va="center")
        n1 = firsts.get((r["ticker"], hz), 0)
        ax.add_patch(Circle((1.15, cy), 0.19, fc=GREEN if n1 else "white", ec=GREEN if n1 else LINE, lw=1.2))
        ax.text(1.15, cy, str(n1), fontsize=10.5, color="white" if n1 else MUTED, ha="center", va="center", weight="bold")
        ax.text(1.5, cy, r["ticker"], fontsize=14, color=INK, weight="bold", va="center")
        if False and r.get("buffett_set"):  # owner asked for no B badge (27 Dec 2026)
            ax.add_patch(FancyBboxPatch((2.18, cy - 0.12), 0.24, 0.24, boxstyle="round,pad=0,rounding_size=0.05", fc=RED if r.get("outside_circle") else ("white" if r.get("buffett_by") == "claude" else "#f2b134"), ec="#f2b134", lw=1.3))
            ax.text(2.30, cy, "B", fontsize=9.5, color="white" if r.get("outside_circle") else INK, weight="bold", ha="center", va="center")
        tr = r.get("trend", 0)
        if tr:
            ax.add_patch(Circle((2.5, cy), 0.08, fc=GREEN if tr > 0 else RED, ec="none"))
        x0, x1 = 2.75, 7.6
        ax.add_patch(FancyBboxPatch((x0, cy - 0.11), x1 - x0, 0.22, boxstyle="round,pad=0,rounding_size=0.11", fc=LINE, ec="none"))
        ax.add_patch(FancyBboxPatch((x0, cy - 0.11), max(0.15, (x1 - x0) * r[key] / 100), 0.22,
                                    boxstyle="round,pad=0,rounding_size=0.11", fc=col(r[key]), ec="none"))
        ax.text(7.95, cy, str(r[key]), fontsize=14, color=INK, weight="bold", va="center", ha="right")
        old = prev_rank.get((r["ticker"], hz))
        if old is not None and old != i + 1:
            d = old - (i + 1)
            c = GREEN if d > 0 else RED
            ax.plot(8.3, cy, marker="^" if d > 0 else "v", ms=11, color=c, mec=c)
            ax.text(8.5, cy, str(abs(d)), fontsize=13, color=c, weight="bold", va="center")
        v = r.get(rk)
        if v is None:
            ax.text(W - 0.5, cy, "loss-making", fontsize=11, color=MUTED, va="center", ha="right")
        else:
            ax.text(W - 0.5, cy, f"{'+' if v >= 0 else ''}{v:g}%", fontsize=13, color=GREEN if v >= 0 else RED, va="center", ha="right")
        y -= rowh

y -= 0.5
ax.text(0.5, y, "Green circle = days ranked #1 in that list.  Arrow = places up/down since yesterday.  Bars: green 75+, amber 50–74, red under 50.",
        fontsize=11, color=MUTED, va="top")
y -= 0.4
ax.text(0.5, y, "Small dot after a ticker: analysts raised (green) or cut (red) more price targets in the past 30 days.",
        fontsize=11, color=MUTED, va="top")
y -= 0.4
ax.text(0.5, y, "A screen, not financial advice. ANT is Anthropic, which makes Claude, the AI that makes this.",
        fontsize=11, color=MUTED, va="top")
y -= 0.6
fig.savefig(out, dpi=100, facecolor="white", bbox_inches=matplotlib.transforms.Bbox([[0, (y - 0.2)], [W, H]]))
print("saved", out)
