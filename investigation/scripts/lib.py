"""Shared loaders and statistics for the hidden-connections investigation (stdlib only, deterministic).

Sources (all under ../data relative to investigation/):
  S1 fixtures   odds_all.json["fixtures"]   one row per event
  S2 odds       odds_all.json["odds"][eid]   one row per (snapshot, region, bookmaker, market, outcome)
  S3 credits    odds_all.json["credits"]     collector's API-credit log
  S4 results    E0.csv                       football-data.co.uk Premier League results + their own odds
"""
import csv, json, math, os, pickle, random, re, statistics, hashlib
from collections import defaultdict
from datetime import datetime

INV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))          # investigation/
ROOT = os.path.dirname(INV)                                                   # reports/odds/
DATA = os.path.join(ROOT, "data"); OUT = os.path.join(INV, "out"); CACHE = os.path.join(OUT, "cache.pkl")
os.makedirs(OUT, exist_ok=True)

def ts(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").timestamp()

def raw():
    return json.load(open(os.path.join(DATA, "odds_all.json")))

def e0():
    return list(csv.DictReader(open(os.path.join(DATA, "E0.csv"), encoding="utf-8-sig")))

def half(eid):
    """Deterministic holdout split: discovery = 0, confirmation = 1 (md5 parity, independent of time and league)."""
    return int(hashlib.md5(eid.encode()).hexdigest(), 16) % 2

def tables():
    """Quotes keyed by (eid, taken_at, bookmaker, market) -> dict(home, draw, away prices, lu=last_update, region).
    Built once and cached; the cache is derived and safe to delete."""
    if os.path.exists(CACHE):
        return pickle.load(open(CACHE, "rb"))
    d = raw(); fx = {f["event_id"]: f for f in d["fixtures"]}
    Q = {}
    for eid, rows in d["odds"].items():
        f = fx[eid]
        for r in rows:
            k = (eid, r["taken_at"], r["bookmaker"], r["market"])
            q = Q.setdefault(k, {"region": r["region"], "lu": r["last_update"]})
            side = "home" if r["outcome"] == f["home"] else "away" if r["outcome"] == f["away"] else "draw" if r["outcome"] == "Draw" else None
            if side is None: raise ValueError("unknown outcome " + r["outcome"])
            q[side] = r["price"]
            if r["last_update"] != q["lu"]: q["lu_mixed"] = True
    Q = {k: v for k, v in Q.items() if all(s in v for s in ("home", "draw", "away"))}
    out = {"fx": fx, "Q": Q, "credits": d["credits"]}
    pickle.dump(out, open(CACHE, "wb"))
    return out

def probs(q):
    inv = [1 / q["home"], 1 / q["draw"], 1 / q["away"]]; s = sum(inv)
    return [x / s for x in inv], s - 1          # normalised implied probabilities, overround

def consensus(Q, market="h2h"):
    """Median normalised probability per (eid, taken_at, region) across bookmakers (exchanges included)."""
    by = defaultdict(list)
    for (eid, t, bm, m), q in Q.items():
        if m != market: continue
        by[(eid, t, q["region"])].append(probs(q)[0])
    return {k: [statistics.median(p[i] for p in v) for i in range(3)] for k, v in by.items() if len(v) >= 5}

# ------------------------------------------------------------------ statistics
def pearson(x, y):
    n = len(x)
    if n < 3: return float("nan")
    mx, my = sum(x) / n, sum(y) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y)); sx = sum((a - mx) ** 2 for a in x); sy = sum((b - my) ** 2 for b in y)
    return sxy / math.sqrt(sx * sy) if sx > 0 and sy > 0 else float("nan")

def ranks(v):
    o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[o[j + 1]] == v[o[i]]: j += 1
        for k in range(i, j + 1): r[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return r

def spearman(x, y):
    return pearson(ranks(x), ranks(y))

def mutual_info(x, y, bins=5):
    """Plug-in mutual information (nats) on quantile bins."""
    def qb(v):
        r = ranks(v); n = len(v); return [min(bins - 1, int((ri - 1) * bins / n)) for ri in r]
    bx, by = qb(x), qb(y); n = len(x); pxy = defaultdict(int); px = defaultdict(int); py = defaultdict(int)
    for a, b in zip(bx, by): pxy[(a, b)] += 1; px[a] += 1; py[b] += 1
    return sum(c / n * math.log(c * n / (px[a] * py[b])) for (a, b), c in pxy.items())

def perm_p(stat, observed, shuffles, rng, n=999, two_sided=False):
    """Monte-Carlo permutation p-value: stat(shuffled) vs observed. shuffles(rng) returns a shuffled input for stat."""
    null = []
    for _ in range(n):
        null.append(stat(shuffles(rng)))
    null = [v for v in null if v == v]
    if two_sided: ge = sum(abs(v) >= abs(observed) for v in null)
    else: ge = sum(v >= observed for v in null)
    mu = sum(null) / len(null) if null else float("nan")
    sd = statistics.pstdev(null) if len(null) > 1 else float("nan")
    return (ge + 1) / (len(null) + 1), mu, sd

def bh(pvals):
    """Benjamini-Hochberg adjusted p-values (same order as input)."""
    m = len(pvals); o = sorted(range(m), key=lambda i: pvals[i]); adj = [0.0] * m; run = 1.0
    for rank in range(m, 0, -1):
        i = o[rank - 1]; run = min(run, pvals[i] * m / rank); adj[i] = run
    return adj

def save(name, obj):
    json.dump(obj, open(os.path.join(OUT, name), "w"), indent=1, default=str)

def load(name):
    return json.load(open(os.path.join(OUT, name)))
