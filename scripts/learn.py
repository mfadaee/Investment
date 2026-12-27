"""The engine's feedback loop: compare past forecasts with what prices actually did, and learn.

Every day:   python3 scripts/learn.py            -> writes data/learning.json (report card)
Monthly:     python3 scripts/learn.py --review   -> may propose a candidate model or promote one

Rules that keep the learning honest (they stop it chasing noise):
- Judge a stock pick against the average of all 20 over the same dates (and against QQQ when known).
- Change nothing until there are at least MIN_DATES forecast days with a 1-month outcome.
- A change is first a *candidate* that runs in the shadow for at least 30 days. It replaces the live
  model only if it beat the live model on days it had not seen (by at least 0.5 points a month).
- Each step moves a weight by at most 0.03; weights stay between 0.05 and 0.5; moat keeps a floor,
  because the long-term, moat-first strategy is the user's choice, not something to optimise away.
- The v1 baseline is frozen forever, so we can always see whether learning helped at all.
"""
import json, os, sys, datetime as dt

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
P = lambda *a: os.path.join(R, *a)
ld = lambda p, d: json.load(open(p)) if os.path.exists(p) else d
hist = ld(P("data", "history.json"), [])
fc = ld(P("data", "forecasts.json"), [])
bench = {b["date"]: b for b in ld(P("data", "bench.json"), [])}
live = ld(P("model", "weights.json"), {})
base = ld(P("model", "baseline.json"), live)
cl = ld(P("model", "changelog.json"), {"candidate": None, "log": []})

MIN_DATES, STEP, LO, HI = 20, 0.03, 0.05, 0.5
MOAT_FLOOR = {"score_1y": 0.2, "score_5y": 0.25, "score_10y": 0.3}
H = [("1 week", 7), ("1 month", 30), ("3 months", 91), ("6 months", 182), ("1 year", 365)]
LISTS = {"score_1y": "1-year", "score_5y": "5-year", "score_10y": "10-year"}
LEARN_H = {"score_1y": "1 month", "score_5y": "3 months", "score_10y": "6 months"}
FACTORS = ["upside_score", "value_score", "growth_score", "safety", "moat", "survivor", "trend", "down_from_high", "buffett", "buffett_public", "buffett_owner"]

D = lambda s: dt.date.fromisoformat(s)
price = {}
for h in hist:
    if h.get("price") is not None: price.setdefault(h["date"], {})[h["ticker"]] = h["price"]
for r in fc:
    if r.get("price") is not None: price.setdefault(r["date"], {})[r["ticker"]] = r["price"]
pdates = sorted(price)
today = pdates[-1] if pdates else None

def later(d, days):
    t = D(d) + dt.timedelta(days=days)
    return next((e for e in pdates if D(e) >= t), None)

def rets(d, e):
    return {t: price[e][t] / price[d][t] - 1 for t in price[d] if t in price[e] and price[d][t]}

def ranks(v):
    s = sorted(range(len(v)), key=lambda i: v[i]); r = [0] * len(v); i = 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and v[s[j + 1]] == v[s[i]]: j += 1
        for k in range(i, j + 1): r[s[k]] = (i + j) / 2
        i = j + 1
    return r

def spearman(x, y):
    if len(x) < 5: return None
    a, b = ranks(x), ranks(y); n = len(a); ma, mb = sum(a) / n, sum(b) / n
    cov = sum((p - ma) * (q - mb) for p, q in zip(a, b)); va = sum((p - ma) ** 2 for p in a); vb = sum((q - mb) ** 2 for q in b)
    return cov / (va * vb) ** 0.5 if va and vb else None

mean = lambda v: sum(v) / len(v) if v else None
r2 = lambda v, k=2: None if v is None else round(v, k)

def evaluate(score_of, dates, days):
    """score_of(date) -> {ticker: score}. Returns top-5 basket excess vs the 20, hit rate, rank IC, vs QQQ."""
    ex, hit, ic, vq, n = [], [], [], [], 0
    for d in dates:
        e = later(d, days)
        if not e or d not in price: continue
        rt = rets(d, e); sc = score_of(d)
        common = [t for t in sc if t in rt]
        if len(common) < 10: continue
        avg = mean([rt[t] for t in common]); top = sorted(common, key=lambda t: -sc[t])[:5]
        b = mean([rt[t] for t in top]); n += 1
        ex.append(b - avg); hit += [rt[t] > avg for t in top]
        c = spearman([sc[t] for t in common], [rt[t] for t in common])
        if c is not None: ic.append(c)
        if d in bench and e in bench and bench[d].get("QQQ") and bench[e].get("QQQ"):
            vq.append(b - (bench[e]["QQQ"] / bench[d]["QQQ"] - 1))
    return {"days": n, "excess_pct": r2(mean(ex) and mean(ex) * 100), "hit_rate": r2(mean(hit), 3),
            "rank_ic": r2(mean(ic), 3), "vs_qqq_pct": r2(mean(vq) and mean(vq) * 100)}

def clampu(x): return max(0, min(1, x))
fby = {}
for r in fc: fby.setdefault(r["date"], {})[r["ticker"]] = r

def model_score(m, row, L):
    f = dict(row); f.setdefault("buffett", 50); sh = m.get("upside_shrink", 1.0)
    f["upside_score"] = clampu((row.get("upside") or 0) * sh / 80) * 100
    v = sum(w * (f.get(k) or 0) for k, w in m["lists"][L].items()) + m.get("trend_points", {}).get(L, 0) * (row.get("trend") or 0)
    return max(0, min(100, v))

def scorer(m, L): return lambda d: {t: model_score(m, r, L) for t, r in fby.get(d, {}).items()}

hs = {}
for h in hist: hs.setdefault((h["date"], h["horizon"]), {})[h["ticker"]] = h["score"]
hdates = sorted({h["date"] for h in hist})
fdates = sorted(fby)

out = {"as_of": today, "days_recorded": len(hdates), "forecast_days": len(fdates), "lists": {}, "baseline_vs_live": {},
       "factor_ic": {}, "analyst": {}, "weights": {"live": live, "baseline": base, "candidate": (cl.get("candidate") or {}).get("model")},
       "candidate": cl.get("candidate"), "log": cl.get("log", [])[-20:]}

for L, hz in LISTS.items():
    out["lists"][L] = {name: evaluate(lambda d, hz=hz: hs.get((d, hz), {}), hdates, days) for name, days in H}
    out["baseline_vs_live"][L] = {name: {"live": evaluate(scorer(live, L), fdates, days), "baseline": evaluate(scorer(base, L), fdates, days)} for name, days in H[:3]}

for name, days in H:
    acc = {f: [] for f in FACTORS}
    for d in fdates:
        e = later(d, days)
        if not e: continue
        rt = rets(d, e); rows = fby[d]
        for f in FACTORS:
            ts = [t for t in rows if t in rt and rows[t].get(f) is not None]
            c = spearman([rows[t][f] for t in ts], [rt[t] for t in ts])
            if c is not None: acc[f].append(c)
    out["factor_ic"][name] = {f: {"ic": r2(mean(v), 3), "days": len(v)} for f, v in acc.items()}

# Analyst calibration: did prices move the way 12-month targets implied (per month)?
imp, real = [], []
for d in fdates:
    e = later(d, 30)
    if not e: continue
    rt = rets(d, e)
    for t, r in fby[d].items():
        if t in rt and r.get("upside") is not None:
            imp.append((1 + r["upside"] / 100) ** (1 / 12) - 1); real.append(rt[t])
ratio = (mean(real) / mean(imp)) if imp and mean(imp) > 0 else None
out["analyst"] = {"days": len({d for d in fdates if later(d, 30)}), "implied_month_pct": r2(mean(imp) and mean(imp) * 100),
                  "actual_month_pct": r2(mean(real) and mean(real) * 100), "ratio": r2(ratio)}

# ---- Monthly review: propose a candidate, or promote / drop one ----
def tweak(m):
    new = json.loads(json.dumps(m)); why = []
    for L, ws in new["lists"].items():
        fixed = {f: ws.pop(f) for f in ("buffett",) if f in ws}  # owner-set weights: learning never moves them
        ic = out["factor_ic"].get(LEARN_H[L], {})
        if not ic or min((ic.get(f, {}).get("days") or 0) for f in ws) < MIN_DATES: continue
        for f in ws:
            c = ic[f]["ic"]
            if c is not None and abs(c) >= 0.05:
                ws[f] = ws[f] + STEP * (1 if c > 0 else -1); why.append(f"{L} {f} {'+' if c > 0 else '-'}{STEP} (IC {c})")
        for _ in range(20):
            for f in ws: ws[f] = max(LO, min(HI, ws[f]))
            if "moat" in ws: ws["moat"] = max(MOAT_FLOOR[L], ws["moat"])
            s = sum(ws.values()); ws.update({f: w / s for f, w in ws.items()})
        ws.update({f: round(w * (1 - sum(fixed.values())), 3) for f, w in ws.items()}); ws.update(fixed)
    # Buffett metric: shift trust between the owner's inside view and Claude's public view, by which one predicted better
    bb = new.get("buffett_blend")
    ic3 = out["factor_ic"].get("3 months", {})
    io, ip = ic3.get("buffett_owner", {}), ic3.get("buffett_public", {})
    if bb and min(io.get("days") or 0, ip.get("days") or 0) >= MIN_DATES and io.get("ic") is not None and ip.get("ic") is not None and abs(io["ic"] - ip["ic"]) >= 0.05:
        old = bb["owner_share"]; bb["owner_share"] = round(max(bb["min"], min(bb["max"], old + bb["step"] * (1 if io["ic"] > ip["ic"] else -1))), 2)
        if bb["owner_share"] != old: why.append(f"Buffett blend owner share {old} -> {bb['owner_share']} (owner IC {io['ic']} vs public IC {ip['ic']})")
    a = out["analyst"]
    if a["ratio"] is not None and a["days"] >= MIN_DATES:
        tgt = max(0.3, min(1.0, a["ratio"])); old = new.get("upside_shrink", 1.0)
        new["upside_shrink"] = round(old + (tgt - old) / 2, 3)
        if new["upside_shrink"] != old: why.append(f"upside_shrink {old} -> {new['upside_shrink']} (targets were {a['ratio']}x as right as implied)")
    return new, why

if "--review" in sys.argv and today:
    cand = cl.get("candidate")
    if cand and (D(today) - D(cand["start"])).days >= 30:
        sd = [d for d in fdates if d >= cand["start"]]
        res = {}
        for L in LISTS:
            res[L] = (evaluate(scorer(cand["model"], L), sd, 30), evaluate(scorer(live, L), sd, 30))
        good = [L for L, (c, l) in res.items() if c["days"] >= 10 and c["excess_pct"] is not None and l["excess_pct"] is not None and c["excess_pct"] >= l["excess_pct"] + 0.5]
        bad = [L for L, (c, l) in res.items() if c["days"] >= 10 and c["excess_pct"] is not None and l["excess_pct"] is not None and c["excess_pct"] < l["excess_pct"]]
        if good and not bad:
            m = cand["model"]; m["version"] = live.get("version", 1) + 1; m["since"] = today
            json.dump(m, open(P("model", "weights.json"), "w"), indent=1)
            cl["log"].append({"date": today, "version": m["version"], "change": "Promoted candidate: it beat the live model on unseen days. " + "; ".join(cand["why"])})
            cl["candidate"] = None; live = m
        elif bad or (D(today) - D(cand["start"])).days >= 90:
            cl["log"].append({"date": today, "version": live.get("version", 1), "change": "Dropped candidate: it did not beat the live model on unseen days."})
            cl["candidate"] = None
    if not cl.get("candidate"):
        new, why = tweak(live)
        if why:
            cl["candidate"] = {"start": today, "model": new, "why": why}
            cl["log"].append({"date": today, "version": live.get("version", 1), "change": "New candidate on trial for 30+ days: " + "; ".join(why)})
        else:
            cl["log"].append({"date": today, "version": live.get("version", 1), "change": f"Review: not enough evidence to change anything yet (need {MIN_DATES} days with a 1-month result)."})
    json.dump(cl, open(P("model", "changelog.json"), "w"), indent=1)
    out["candidate"] = cl.get("candidate"); out["log"] = cl["log"][-20:]
    out["weights"]["live"] = ld(P("model", "weights.json"), live); out["weights"]["candidate"] = (cl.get("candidate") or {}).get("model")

first_1m = later(hdates[0], 30) if hdates else None
n1m = out["analyst"]["days"]
if n1m >= MIN_DATES:
    out["status"] = (f"Learning: {n1m} forecast days now have a 1-month result. Model v{out['weights']['live'].get('version', 1)} is live"
                     + (f"; a candidate has been on trial since {out['candidate']['start']}." if out.get("candidate") else "; no change on trial."))
else:
  out["status"] = (f"Collecting: {len(hdates)} days recorded. First 1-week results from {later(hdates[0], 7) or (D(hdates[0]) + dt.timedelta(days=7)).isoformat()}, "
                 f"first 1-month results from {first_1m or (D(hdates[0]) + dt.timedelta(days=30)).isoformat()}. The model can change only after {MIN_DATES} days have a 1-month result.") if hdates else "No data yet."
json.dump(out, open(P("data", "learning.json"), "w"), indent=1)
print(out["status"])
