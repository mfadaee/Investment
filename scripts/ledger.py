"""Vintage ledger: the permanent table of every forecast the engine has made and what actually happened.

python3 scripts/ledger.py    -> data/ledger.csv (open in Excel), data/ledger.json (for the website),
                                data/accuracy.json (is the engine getting more accurate?),
                                model/calibration.json (how much to trust analyst targets, learned daily),
                                data/seal.json (tamper-evident fingerprints of each day's forecasts)

One row per day x list x stock. The forecast side (rank, score, price, expected return) is written once and
never changed: data/history.json and data/forecasts.json are append-only, and data/seal.json keeps a SHA-256
fingerprint chain of every day, so anyone can check that no past forecast was edited after the fact.
The outcome side fills in as each check comes due (1 week, 1 month, 3 months, 6 months, 1 year).

How the expected return is made, and how it learns (simple, robust maths, chosen so it can't chase noise):
- Raw forecast: the analysts' 12-month target implies a return; for a shorter check it is scaled by time:
  (1 + upside)^(days/365) - 1.
- Calibrated forecast: raw x b, where b is learned from every matured check so far, by shrinkage regression
  through the origin with a prior of b = 1 worth PRIOR_N observations:
      b = (sum(actual * raw) + PRIOR_N * mean(raw^2) * 1) / (sum(raw^2) + PRIOR_N * mean(raw^2))
  With little data b stays near 1; as evidence builds it moves to what prices actually did. Each forecast uses
  only the b known on its own date (walk-forward), so the accuracy record is never flattered by hindsight.
- Error = actual - expected. Accuracy is the mean absolute error per forecast day; the engine is getting
  better when the calibrated error falls below the raw error and the rolling error trends down.
"""
import json, os, csv, hashlib, datetime as dt

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
P = lambda *a: os.path.join(R, *a)
ld = lambda p, d: json.load(open(p)) if os.path.exists(p) else d
D = dt.date.fromisoformat
mean = lambda v: sum(v) / len(v) if v else None
rnd = lambda v, k=2: None if v is None else round(v, k)

hist = ld(P("data", "history.json"), [])
fc = ld(P("data", "forecasts.json"), [])
bench = {b["date"]: b for b in ld(P("data", "bench.json"), [])}
changes = ld(P("model", "changelog.json"), {}).get("log", [])

H = [("1w", "1 week", 7), ("1m", "1 month", 30), ("3m", "3 months", 91), ("6m", "6 months", 182), ("1y", "1 year", 365)]
LIST = {"1-year": "score_1y", "5-year": "score_5y", "10-year": "score_10y"}
PRIOR_N = 200
# Grades by how far a pick beat the average of the 20 (percentage points), wider bands for longer checks.
BANDS = {"1w": (0.5, 2), "1m": (1, 4), "3m": (2, 8), "6m": (3, 12), "1y": (5, 15)}
def grade(key, ex):
    small, big = BANDS[key]
    return "Excellent" if ex >= big else "Good" if ex >= small else "Even" if ex > -small else "Poor" if ex > -big else "Very poor"  # the prior b = 1 counts as 200 stock-checks (10 days of 20 stocks)

price = {}
for h in hist:
    if h.get("price") is not None: price.setdefault(h["date"], {})[h["ticker"]] = h["price"]
pdates = sorted(price)
fby = {}
for r in fc: fby.setdefault(r["date"], {})[r["ticker"]] = r

def later(d, days):
    t = D(d) + dt.timedelta(days=days)
    return next((e for e in pdates if D(e) >= t), None)

def version_on(d):
    v = 1
    for c in changes:
        if c.get("date", "") <= d and "Promoted" in c.get("change", ""): v = c.get("version", v)
    return f"v{v}" if d >= "2026-12-23" else "v0"

# ---- 1. Fingerprint chain (tamper evidence): a day is sealed once, then only checked ----
def day_hash(d, prev):
    rows = sorted((h["horizon"], h["rank"], h["ticker"], h["score"], h.get("price")) for h in hist if h["date"] == d)
    frows = sorted((r["ticker"], r.get("upside"), r.get("score_1y"), r.get("score_5y"), r.get("score_10y")) for r in fby.get(d, {}).values())
    return hashlib.sha256((prev + json.dumps([d, rows, frows])).encode()).hexdigest()
old = ld(P("data", "seal.json"), [])
seal, broken, prev = [], [], "genesis"
for o in old:
    if day_hash(o["date"], o["prev_full"]) != o["sha256"]: broken.append(o["date"])
    seal.append(o); prev = o["sha256"]
sealed = {o["date"] for o in old}
for d in sorted({h["date"] for h in hist} - sealed):
    if seal and d < seal[-1]["date"]: broken.append(d + " (added late)")
    h = day_hash(d, prev); seal.append({"date": d, "sha256": h, "prev_full": prev, "sealed_on": dt.date.today().isoformat()}); prev = h
json.dump(seal, open(P("data", "seal.json"), "w"), indent=0)

# ---- 2. Calibration learned walk-forward ----
def raw_exp(up, days): return (1 + up / 100) ** (days / 365) - 1 if up is not None and up > -100 else None
obs = []  # (date the outcome became known, horizon key, raw, actual)
for d, rows in fby.items():
    for key, _, days in H:
        e = later(d, days)
        if not e or d not in price: continue
        for t, r in rows.items():
            x = raw_exp(r.get("upside"), days)
            if x is None or t not in price[e] or t not in price[d]: continue
            obs.append((e, key, x, price[e][t] / price[d][t] - 1))

def b_known(on, key):
    o = [(x, y) for e, k, x, y in obs if k == key and e <= on]
    if not o: return 1.0
    sxx = sum(x * x for x, _ in o); sxy = sum(x * y for x, y in o); m2 = sxx / len(o)
    return max(-1.0, min(1.5, (sxy + PRIOR_N * m2) / (sxx + PRIOR_N * m2)))

today = pdates[-1] if pdates else None
cal = {"as_of": today, "prior_n": PRIOR_N, "b": {k: rnd(b_known(today, k), 3) for k, _, _ in H} if today else {},
       "observations": {k: sum(1 for o in obs if o[1] == k) for k, _, _ in H},
       "meaning": "b = how much of the analyst-implied return actually showed up. 1 = analysts right on average, 0.5 = half of it."}
json.dump(cal, open(P("model", "calibration.json"), "w"), indent=1)

# ---- 3. The ledger ----
rows_out = []
for h in sorted(hist, key=lambda x: (x["date"], x["horizon"], x["rank"])):
    d, t = h["date"], h["ticker"]; f = fby.get(d, {}).get(t, {})
    row = {"date": d, "vintage": version_on(d), "list": h["horizon"], "rank": h["rank"], "ticker": t, "score": h["score"],
           "top5": h["rank"] <= 5, "price": h.get("price"), "analyst_upside_pct": f.get("upside")}
    for key, name, days in H:
        e = later(d, days)
        if not e or d not in price or t not in price.get(e, {}) or not price[d].get(t):
            row.update({f"{key}_due": (D(d) + dt.timedelta(days=days)).isoformat(), f"{key}_ret": None, f"{key}_vs20": None,
                        f"{key}_verdict": "due", f"{key}_grade": "due", f"{key}_exp": None, f"{key}_err": None})
            continue
        rt = price[e][t] / price[d][t] - 1
        avg = mean([price[e][s] / price[d][s] - 1 for s in price[d] if s in price[e] and price[d][s]])
        x = raw_exp(f.get("upside"), days)
        b = b_known(d, key)  # only what was known on the forecast date
        ex = None if x is None else x * b
        row.update({f"{key}_due": e, f"{key}_ret": rnd(rt * 100), f"{key}_vs20": rnd((rt - avg) * 100),
                    f"{key}_verdict": "Good" if rt > avg else "Poor", f"{key}_grade": grade(key, (rt - avg) * 100), f"{key}_exp": rnd(ex and ex * 100),
                    f"{key}_err": None if ex is None else rnd((rt - ex) * 100)})
    rows_out.append(row)

json.dump(rows_out, open(P("data", "ledger.json"), "w"), separators=(",", ":"))
if rows_out:
    with open(P("data", "ledger.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows_out[0])); w.writeheader(); w.writerows(rows_out)

# ---- 4. Accuracy over time ----
acc = {"as_of": today, "seal_ok": not broken, "seal_changed": broken, "days": len(seal), "by_horizon": {}}
for key, name, days in H:
    series = []
    for d in sorted(fby):
        e = later(d, days)
        if not e or d not in price: continue
        raw_e, cal_e = [], []
        for t, r in fby[d].items():
            x = raw_exp(r.get("upside"), days)
            if x is None or t not in price[e] or not price[d].get(t): continue
            y = price[e][t] / price[d][t] - 1
            raw_e.append(abs(y - x)); cal_e.append(abs(y - x * b_known(d, key)))
        picks = [r for r in rows_out if r["date"] == d and r["top5"] and r[f"{key}_verdict"] != "due"]
        seen, hits = set(), []
        for r in picks:
            if r["ticker"] in seen: continue
            seen.add(r["ticker"]); hits.append(r[f"{key}_verdict"] == "Good")
        series.append({"date": d, "checked": e, "raw_err": rnd(mean(raw_e) and mean(raw_e) * 100), "cal_err": rnd(mean(cal_e) and mean(cal_e) * 100),
                       "hit": rnd(mean(hits), 3), "picks": len(hits)})
    pk = [r for r in rows_out if r["top5"] and r[f"{key}_verdict"] != "due"]
    acc["by_horizon"][key] = {"name": name, "series": series, "good": sum(r[f"{key}_verdict"] == "Good" for r in pk),
                              "poor": sum(r[f"{key}_verdict"] == "Poor" for r in pk)}
json.dump(acc, open(P("data", "accuracy.json"), "w"), indent=0)
# ---- 5. The engine's notebook: one short self-review per day, kept forever ----
jp = P("model", "journal.json"); jr = ld(jp, [])
if today and not any(j["date"] == today for j in jr):
    notes = []
    for key, name, days in H:
        m = [r for r in rows_out if r[f"{key}_due"] == today and r[f"{key}_verdict"] != "due" and r["top5"]]
        if not m: continue
        u = {}
        for r in m: u.setdefault(r["ticker"], r)
        best = max(u.values(), key=lambda r: r[f"{key}_vs20"]); worst = min(u.values(), key=lambda r: r[f"{key}_vs20"])
        g = sum(r[f"{key}_verdict"] == "Good" for r in u.values())
        notes.append(f"{name} check of {m[0]['date']} picks: {g} of {len(u)} beat the 20. Best {best['ticker']} ({best[f'{key}_vs20']:+} pts), worst {worst['ticker']} ({worst[f'{key}_vs20']:+} pts).")
    ob = ld(P("model", "calibration_prev.json"), {}).get("b", {})
    for k, v in cal["b"].items():
        if ob.get(k) is not None and abs(ob[k] - v) >= 0.01: notes.append(f"Correction for {k} checks moved {ob[k]} -> {v}: analysts' targets {'over' if v < ob[k] else 'under'}-shot.")
    if broken: notes.append("Fingerprint check failed for " + ", ".join(broken) + ".")
    jr.append({"date": today, "notes": notes or ["No check came due today; nothing new to learn."]})
    json.dump(jr, open(jp, "w"), indent=1)
json.dump(cal, open(P("model", "calibration_prev.json"), "w"))
print(f"ledger rows {len(rows_out)}; seal {'ok' if not broken else 'CHANGED: ' + ', '.join(broken)}; calibration b {cal['b']}")
