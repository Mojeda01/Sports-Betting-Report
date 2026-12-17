"""Derived features shared by the search: per-quote features, and pairwise 'common origin' metrics for every pair of
bookmakers. UK and EU are polled at different times (never within 30 min, checked in the ledger), so pairs are formed
within a region on identical snapshot times, and across regions on the nearest earlier quote (<= 6 h).
Writes out/quotes.pkl (per-quote features) and out/pairs.json."""
import math, pickle, statistics, os
from collections import defaultdict
from lib import tables, probs, ts, half, save, OUT, pearson

T = tables(); Q = T["Q"]; fx = T["fx"]
# ------------------------------------------------------------------ per-quote features (h2h only; lay handled separately)
by_snap = defaultdict(dict)                                   # (eid, t, region) -> bm -> quote
for (eid, t, bm, m), q in Q.items():
    if m == "h2h": by_snap[(eid, t, q["region"])][bm] = q
rows = []
for (eid, t, reg), books in by_snap.items():
    P = {bm: probs(q) for bm, q in books.items()}
    f = fx[eid]; ttk = (ts(f["commence_time"]) - ts(t)) / 3600
    for bm, (p, ov) in P.items():
        others = [P[b][0] for b in P if b != bm]
        if len(others) < 4: continue
        loo = [statistics.median(o[i] for o in others) for i in range(3)]       # leave-one-out consensus
        q = books[bm]
        rows.append(dict(eid=eid, t=t, region=reg, bm=bm, sport=f["sport"], ttk=ttk, half=half(eid),
                         p=p, ov=ov, res=[p[i] - loo[i] for i in range(3)], loo=loo, nbooks=len(P),
                         stale=(ts(t) - ts(q["lu"])) / 60, lu=q["lu"], vec=(q["home"], q["draw"], q["away"]),
                         dow=__import__("datetime").datetime.utcfromtimestamp(ts(f["commence_time"])).weekday()))
pickle.dump(rows, open(os.path.join(OUT, "quotes.pkl"), "wb"))

# ------------------------------------------------------------------ within-region pair metrics
series = defaultdict(lambda: defaultdict(dict))               # (eid, region) -> bm -> t -> quote
for r in rows: series[(r["eid"], r["region"])][r["bm"]][r["t"]] = r
books_by_region = defaultdict(set)
for r in rows: books_by_region[r["region"]].add(r["bm"])
pairs = {}
for reg, B in books_by_region.items():
    B = sorted(B)
    for i, a in enumerate(B):
        for b in B[i + 1:]:
            acc = {h: dict(n=0, same=0, samelu=0, O=0.0, E=0.0, V=0.0, both=0, samenew=0, ra=[], rb=[], ev=0) for h in ("all", 0, 1, "soccer_epl", "soccer_uefa_champs_league")}
            for (eid, rg), S in series.items():
                if rg != reg or a not in S or b not in S: continue
                joint = sorted(set(S[a]) & set(S[b]))
                if len(joint) < 2: continue
                ca, cb, prev = [], [], None
                for t in joint:
                    qa, qb = S[a][t], S[b][t]
                    for h in ("all", half(eid), fx[eid]["sport"]):
                        x = acc[h]; x["n"] += 1; x["same"] += qa["vec"] == qb["vec"]; x["samelu"] += qa["lu"] == qb["lu"]
                        x["ra"].append(qa["res"][0]); x["rb"].append(qb["res"][0])
                    if prev:
                        ca.append(qa["vec"] != S[a][prev]["vec"]); cb.append(qb["vec"] != S[b][prev]["vec"])
                        if ca[-1] and cb[-1]:
                            for h in ("all", half(eid), fx[eid]["sport"]):
                                acc[h]["both"] += 1; acc[h]["samenew"] += qa["vec"] == qb["vec"]
                    prev = t
                n = len(ca); ka, kb = sum(ca), sum(cb); o = sum(x and y for x, y in zip(ca, cb))
                if n >= 2:
                    e = ka * kb / n; v = ka * kb * (n - ka) * (n - kb) / (n * n * (n - 1))   # hypergeometric mean/var
                    for h in ("all", half(eid), fx[eid]["sport"]):
                        acc[h]["O"] += o; acc[h]["E"] += e; acc[h]["V"] += v; acc[h]["ev"] += 1
            out = {}
            for h, x in acc.items():
                if x["n"] == 0: continue
                z = (x["O"] - x["E"]) / math.sqrt(x["V"]) if x["V"] > 0 else 0.0
                out[str(h)] = dict(n=x["n"], events=x["ev"], same=x["same"] / x["n"], samelu=x["samelu"] / x["n"], cochange_obs=x["O"],
                                   cochange_exp=round(x["E"], 2), z=round(z, 3), ratio=round(x["O"] / x["E"], 3) if x["E"] > 0 else None,
                                   both=x["both"], samenew=x["samenew"] / x["both"] if x["both"] else None,
                                   rescorr=round(pearson(x["ra"], x["rb"]), 4) if x["n"] > 10 else None)
            pairs[f"{a}|{b}"] = dict(region=reg, **out)

# ------------------------------------------------------------------ cross-region pairs: identity with nearest earlier quote
cross = {}
uk = defaultdict(lambda: defaultdict(list)); eu = defaultdict(lambda: defaultdict(list))
for r in rows: (uk if r["region"] == "uk" else eu)[r["eid"]][r["bm"]].append((ts(r["t"]), r["vec"], r["res"][0]))
for eid in eu:
    for b, eq in eu[eid].items():
        for a, uq in uk[eid].items():
            uq.sort() if False else None
            s = sorted(uq)
            for (te, ve, re_) in eq:
                prior = [x for x in s if 0 <= te - x[0] <= 6 * 3600]
                if not prior: continue
                tu, vu, ru = prior[-1]
                c = cross.setdefault(f"{a}|{b}", dict(n=0, same=0, ra=[], rb=[], h0n=0, h0s=0, h1n=0, h1s=0))
                c["n"] += 1; c["same"] += vu == ve; c["ra"].append(ru); c["rb"].append(re_)
                hk = "h%d" % half(eid); c[hk + "n"] += 1; c[hk + "s"] += vu == ve
cross = {k: dict(n=v["n"], same=v["same"] / v["n"], rescorr=round(pearson(v["ra"], v["rb"]), 4) if v["n"] > 10 else None,
                 same_h0=v["h0s"] / v["h0n"] if v["h0n"] else None, same_h1=v["h1s"] / v["h1n"] if v["h1n"] else None)
         for k, v in cross.items() if v["n"] >= 20}
save("pairs.json", dict(within=pairs, cross=cross))
print(len(rows), "quotes;", len(pairs), "within-region pairs;", len(cross), "cross-region pairs")
