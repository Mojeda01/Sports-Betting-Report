"""Pair-level search (co-occurrence / common-origin lens): for every pair of bookmakers, do their deviations from the
market move together beyond what the market explains?

Partial residual: book's normalised probability minus the leave-one-out consensus (home and draw), minus the book's own
linear lean on the consensus (fitted per book), standardised per book. Pair effect = pooled correlation of partial
residuals over joint quotes (same snapshot within a region; nearest earlier quote <= 6 h across regions).
Null: sign-flip permutation of per-event contributions (H0: no shared component, event sums symmetric around 0).
Holdout: discovery on events with half()==0, confirmation on half()==1. Strata: sport, time to kick-off (<24 h / >=24 h).
Writes out/pairtests.json."""
import math, pickle, os, random
from collections import defaultdict
from lib import OUT, save, ts

rows = pickle.load(open(os.path.join(OUT, "quotes.pkl"), "rb"))
# per-book linear lean on the consensus, then standardise
fit = {}
for bm in {r["bm"] for r in rows}:
    R = [r for r in rows if r["bm"] == bm]
    for j in (0, 1):
        x = [r["loo"][j] for r in R]; y = [r["res"][j] for r in R]; n = len(x); mx = sum(x) / n; my = sum(y) / n
        sxx = sum((a - mx) ** 2 for a in x); b = sum((a - mx) * (c - my) for a, c in zip(x, y)) / sxx if sxx else 0
        e = [c - (my + b * (a - mx)) for a, c in zip(x, y)]; sd = math.sqrt(sum(v * v for v in e) / n) or 1
        fit[(bm, j)] = (mx, my, b, sd)
for r in rows:
    r["z"] = []
    for j in (0, 1):
        mx, my, b, sd = fit[(r["bm"], j)]
        r["z"].append((r["res"][j] - (my + b * (r["loo"][j] - mx))) / sd)
# confounder-adjusted version: also remove each book's dependence on its own margin and on time to kick-off
def ols_resid(y, X):
    """Residuals of y on columns X (with intercept), normal equations, small k."""
    k = len(X) + 1; n = len(y); cols = [[1.0] * n] + X
    A = [[sum(cols[i][t] * cols[j][t] for t in range(n)) for j in range(k)] for i in range(k)]
    b = [sum(cols[i][t] * y[t] for t in range(n)) for i in range(k)]
    for i in range(k):                                           # Gauss-Jordan
        piv = A[i][i] or 1e-12
        for j in range(k): A[i][j] /= piv
        b[i] /= piv
        for r_ in range(k):
            if r_ != i:
                f = A[r_][i]
                for j in range(k): A[r_][j] -= f * A[i][j]
                b[r_] -= f * b[i]
    return [y[t] - sum(b[i] * cols[i][t] for i in range(k)) for t in range(n)]
for bm in {r["bm"] for r in rows}:
    R = [r for r in rows if r["bm"] == bm]
    for j in (0, 1):
        e = ols_resid([r["z"][j] for r in R], [[r["ov"] for r in R], [math.log1p(max(r["ttk"], 0)) for r in R]])
        sd = math.sqrt(sum(v * v for v in e) / len(e)) or 1
        for r, v in zip(R, e): r.setdefault("za", [0, 0])[j] = v / sd
pickle.dump(rows, open(os.path.join(OUT, "quotes_z.pkl"), "wb"))

key = defaultdict(dict)
for r in rows: key[(r["eid"], r["region"])].setdefault(r["bm"], {})[r["t"]] = r
books = defaultdict(set)
for r in rows: books[r["region"]].add(r["bm"])

def collect(a, ra, b, rb):
    """Joint observations for pair (a in region ra, b in region rb): list of (eid, sport, ttkbucket, half, product, za, zb)."""
    out = []
    for (eid, reg), S in key.items():
        if reg != ra or a not in S: continue
        Sb = key.get((eid, rb), {}).get(b)
        if not Sb: continue
        if ra == rb:
            for t in set(S[a]) & set(Sb):
                qa, qb = S[a][t], Sb[t]
                for j in (0, 1): out.append((eid, qa["sport"], qa["ttk"] < 24, qa["half"], qa["z"][j], qb["z"][j], qa["za"][j], qb["za"][j]))
        else:                                                   # b's quote vs a's nearest earlier quote (<= 6 h)
            ta = sorted((ts(t), t) for t in S[a])
            for t, qb in Sb.items():
                tb = ts(t); prior = [x for x in ta if 0 <= tb - x[0] <= 6 * 3600]
                if not prior: continue
                qa = S[a][prior[-1][1]]
                for j in (0, 1): out.append((eid, qb["sport"], qb["ttk"] < 24, qb["half"], qa["z"][j], qb["z"][j], qa["za"][j], qb["za"][j]))
    return out

def corr(obs):
    if len(obs) < 20: return None
    xa = [o[4] for o in obs]; xb = [o[5] for o in obs]; n = len(xa); ma = sum(xa) / n; mb = sum(xb) / n
    sa = math.sqrt(sum((v - ma) ** 2 for v in xa)); sb = math.sqrt(sum((v - mb) ** 2 for v in xb))
    return sum((x - ma) * (y - mb) for x, y in zip(xa, xb)) / (sa * sb) if sa and sb else None

def signflip(obs, rng, n=499):
    ev = defaultdict(float)
    for o in obs: ev[o[0]] += o[4] * o[5]
    s = list(ev.values()); T = sum(s)
    if len(s) < 4: return None
    ge = sum(1 for _ in range(n) if sum(v if rng.random() < 0.5 else -v for v in s) >= T)
    return (ge + 1) / (n + 1)

rng = random.Random(20261216)
res = {}
plan = []
for reg, B in books.items():
    B = sorted(B)
    for i, a in enumerate(B):
        for b in B[i + 1:]: plan.append((a, reg, b, reg))
uk, eu = sorted(books["uk"]), sorted(books["eu"])
for a in uk:
    for b in eu: plan.append((a, "uk", b, "eu"))
for a, ra, b, rb in plan:
    obs = collect(a, ra, b, rb)
    r = corr(obs)
    if r is None: continue
    d = dict(a=a, ra=ra, b=b, rb=rb, n=len(obs) // 2, events=len({o[0] for o in obs}), r=round(r, 4), p=signflip(obs, rng))
    for h in (0, 1):
        sub = [o for o in obs if o[3] == h]; d[f"r_h{h}"] = corr(sub) and round(corr(sub), 4)
        d[f"p_h{h}"] = signflip(sub, rng) if len(sub) >= 20 else None
    for s in ("soccer_epl", "soccer_uefa_champs_league"):
        sub = [o for o in obs if o[1] == s]; d["r_" + s[7:10]] = corr(sub) and round(corr(sub), 4)
    for tb, nm in ((True, "r_late"), (False, "r_early")):
        sub = [o for o in obs if o[2] == tb]; d[nm] = corr(sub) and round(corr(sub), 4)
    adj = [(o[0], o[1], o[2], o[3], o[6], o[7]) for o in obs]
    d["r_adj"] = corr(adj) and round(corr(adj), 4); d["p_adj"] = signflip(adj, rng)
    res[f"{a}@{ra}|{b}@{rb}"] = d
save("pairtests.json", res)
print(len(res), "pairs tested")
