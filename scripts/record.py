"""Record today's forecast: every stock's factors, scores and price, plus benchmark prices.
This is the engine's memory. Later, learn.py compares these forecasts with what prices actually did.

Usage (from the repo root):
  python3 scripts/record.py data/scores.json 2026-12-24 --spy 612.30 --qqq 540.10
Days are only added or replaced, never dropped.
"""
import json, sys, os, argparse

ap = argparse.ArgumentParser()
ap.add_argument("scores")
ap.add_argument("date")
ap.add_argument("--spy", type=float)
ap.add_argument("--qqq", type=float)
ap.add_argument("--out", default="data")
ap.add_argument("--watch", default="data/watch.json")
a = ap.parse_args()

sc = json.load(open(a.scores))
mw = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "model", "weights.json")))
keep = ["ret_5y", "ret_10y", "buffett", "buffett_set", "buffett_public", "buffett_owner", "ticker", "price", "asof", "target", "upside", "pe", "growth", "upside_score", "value_score", "growth_score",
        "safety", "moat", "survivor", "trend", "down_from_high", "score_1y", "score_5y", "score_10y"]
rows = [dict({k: r.get(k) for k in keep}, date=a.date, model=mw.get("version", 1)) for r in sc["rows"]]

fp = os.path.join(a.out, "forecasts.json")
old = json.load(open(fp)) if os.path.exists(fp) else []
old = [r for r in old if r["date"] != a.date]
json.dump(old + rows, open(fp, "w"), indent=0)

bp = os.path.join(a.out, "bench.json")
b = json.load(open(bp)) if os.path.exists(bp) else []
if a.spy or a.qqq:
    b = [x for x in b if x["date"] != a.date] + [{"date": a.date, "SPY": a.spy, "QQQ": a.qqq, "asof": rows[0]["asof"]}]
    json.dump(sorted(b, key=lambda x: x["date"]), open(bp, "w"), indent=1)
# Watch list memory (stocks outside the 20): price, scores and the rank each would take among the 20.
if os.path.exists(a.watch):
    wk = ["ticker", "price", "asof", "trend", "score_1y", "score_5y", "score_10y", "rank_1y", "rank_5y", "rank_10y", "upside", "down_from_high"]
    wr = [dict({k: r.get(k) for k in wk}, date=a.date) for r in json.load(open(a.watch)).get("rows", [])]
    wp = os.path.join(a.out, "watch_history.json")
    wh = json.load(open(wp)) if os.path.exists(wp) else []
    json.dump([r for r in wh if r["date"] != a.date] + wr, open(wp, "w"), indent=0)
print("recorded", len(rows), "forecasts for", a.date, "| days on file:", len({r["date"] for r in old + rows}))
