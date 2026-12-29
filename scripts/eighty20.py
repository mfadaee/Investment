"""80-20 view: the owner's steady core (80%) and growth slice (20%), from scores built up over the last 30 days.

python3 scripts/eighty20.py [history.json] [scores.json] [out.json]
Rules (owner request, 29 Dec 2026):
- Accumulated score = average, over every report day in the last 30 days, of that day's three list scores.
- Steady (80%): survivor >= 75 and safety >= 70 today. Show the top 3 by accumulated score; spread across 2-3.
- Growth (20%): everyone else with survivor >= 40 (so a company that could go to zero can't qualify). Top 2.
- Warn when the picks share a big risk (Taiwan-made chips, or all AI builders).
"""
import json, sys, os, datetime as dt
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
hp = sys.argv[1] if len(sys.argv) > 1 else os.path.join(R, "data", "history.json")
sp = sys.argv[2] if len(sys.argv) > 2 else os.path.join(R, "data", "scores.json")
op = sys.argv[3] if len(sys.argv) > 3 else os.path.join(R, "data", "eighty20.json")
WINDOW, STEADY_SURV, STEADY_SAFE, GROWTH_SURV = 30, 75, 70, 40
TAIWAN = {"TSM", "NVDA", "AVGO", "AMD", "AAPL", "MRVL", "ASML", "ARM", "ANET"}

def build(hist, rows):
    s = {r["ticker"]: r for r in rows}
    dates = sorted({h["date"] for h in hist})
    last = dates[-1]; cut = (dt.date.fromisoformat(last) - dt.timedelta(days=WINDOW)).isoformat()
    win = [d for d in dates if d > cut]
    per = {}
    for h in hist:
        if h["date"] > cut and h["ticker"] in s: per.setdefault(h["ticker"], {}).setdefault(h["date"], []).append(h["score"])
    acc = {t: sum(sum(v) / len(v) for v in d.values()) / len(d) for t, d in per.items()}
    def item(t):
        r = s[t]
        return {"ticker": t, "name": r["name"], "acc": round(acc[t], 1), "today": round((r["score_1y"] + r["score_5y"] + r["score_10y"]) / 3, 1),
                "survivor": r["survivor"], "safety": r["safety"], "moat": r["moat"], "role": r.get("role"), "risk_note": r.get("risk_note")}
    steady = sorted([t for t in acc if s[t]["survivor"] >= STEADY_SURV and s[t]["safety"] >= STEADY_SAFE], key=lambda t: -acc[t])[:3]
    growth = sorted([t for t in acc if t not in steady and s[t]["survivor"] >= GROWTH_SURV and not (s[t]["survivor"] >= STEADY_SURV and s[t]["safety"] >= STEADY_SAFE)], key=lambda t: -acc[t])[:2]
    warn = []
    tw = [t for t in steady + growth if t in TAIWAN]
    if len(tw) >= 2: warn.append(f"{' and '.join(tw)} {'both' if len(tw) == 2 else 'all'} depend on chips made in Taiwan.")
    if growth and all(s[t].get("role") == "Builder" for t in growth): warn.append("Both growth picks are AI builders: they rise and fall with AI spending.")
    return {"as_of": last, "window_days": WINDOW, "report_days": len(win), "steady": [item(t) for t in steady], "growth": [item(t) for t in growth], "warnings": warn,
            "rules": f"Accumulated = average of the three list scores over the last {WINDOW} days. Steady: survivor {STEADY_SURV}+ and safety {STEADY_SAFE}+. Growth: survivor {GROWTH_SURV}+."}

if __name__ == "__main__":
    out = build(json.load(open(hp)), json.load(open(sp))["rows"])
    json.dump(out, open(op, "w"), indent=1)
    print("80-20", out["as_of"], "steady", [x["ticker"] for x in out["steady"]], "growth", [x["ticker"] for x in out["growth"]], out["warnings"])
