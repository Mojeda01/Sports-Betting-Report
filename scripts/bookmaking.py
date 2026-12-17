#!/usr/bin/env python3
"""Chapter 10: building your own 1X2 book, on real prices.
(1) worked example on a real match; (2) which margin method do UK books use (fit vs exchange-implied fair probabilities);
(3) laying off at other UK books; (4) running a portfolio of real matches under stake assumptions.
Reuses the loading code at the top of analyse.py. Writes bookmaking.json and fig_k*.dat. Stdlib only, seeded."""
import os, json, math, random, statistics as st
from collections import defaultdict

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # report root (this file is in scripts/)
src = open(os.path.join(HERE, "scripts", "analyse.py")).read()
exec(src[:src.index("# ---------- §1")])
random.seed(23)
UK = ["betvictor", "betano_uk", "livescorebet", "virginbet", "grosvenor", "casumo", "leovegas", "unibet_uk",
      "coral", "ladbrokes_uk", "williamhill", "sport888", "paddypower", "betfair_sb_uk", "skybet",
      "betfred_uk", "betway", "boylesports"]
NM = {"betvictor": "BetVictor", "betano_uk": "Betano", "livescorebet": "LiveScore Bet", "virginbet": "Virgin Bet",
      "grosvenor": "Grosvenor", "casumo": "Casumo", "leovegas": "LeoVegas", "unibet_uk": "Unibet UK",
      "coral": "Coral", "ladbrokes_uk": "Ladbrokes", "williamhill": "William Hill", "sport888": "888sport",
      "paddypower": "Paddy Power", "betfair_sb_uk": "Betfair SB", "skybet": "Sky Bet", "betfred_uk": "Betfred",
      "betway": "Betway", "boylesports": "BoyleSports"}
CLONE = {"betano_uk": "betvictor", "betvictor": "betano_uk", "virginbet": "livescorebet", "livescorebet": "virginbet"}
out = {}

# ---------- margin methods: map fair p (3 outcomes) to implied q with total 1+M
def solve(f, target, lo, hi):
    for _ in range(80):
        m = (lo + hi) / 2
        if f(m) < target: lo = m
        else: hi = m
    return (lo + hi) / 2
def m_prop(p, M): return [x * (1 + M) for x in p]
def m_add(p, M): return [x + M / len(p) for x in p]
def m_power(p, M):
    k = solve(lambda k: -sum(x ** k for x in p), -(1 + M), 0.5, 1.0)   # sum p^k decreases in k
    return [x ** k for x in p]
def m_shin(p, M):
    def q(z):
        r = [math.sqrt(z * x + (1 - z) * x * x) for x in p]; s = sum(r); return [x * s for x in r]
    z = solve(lambda z: sum(q(z)), 1 + M, 0.0, 0.5)
    return q(z)
METHODS = [("Proportional", m_prop), ("Additive", m_add), ("Power", m_power), ("Shin", m_shin)]

# fair probabilities from the UK exchanges (proportional de-vig of the best exchange back prices; exchange overround is small)
EXU = ["betfair_ex_uk", "smarkets", "matchbook"]
err = defaultdict(lambda: defaultdict(list))    # book -> method -> squared errors (pp^2)
n_fit = 0
for (e, t), books in snap.items():
    if t >= fx[e]["commence_time"]: continue
    oc = outcomes[e]
    if len(oc) != 3: continue
    ex = {o: max([books[b][o] for b in EXU if b in books and o in books[b]], default=None) for o in oc}
    if None in ex.values(): continue
    qx = [1 / ex[o] for o in oc]
    if sum(qx) > 1.03 or sum(qx) < 0.99: continue          # only tight exchange markets
    p = [x / sum(qx) for x in qx]
    for b in UK:
        bp = books.get(b)
        if not bp or len(bp) != 3: continue
        q = [1 / bp[o] for o in oc]; M = sum(q) - 1
        if M <= 0: continue
        n_fit += 1
        for name, f in METHODS:
            qq = f(p, M)
            err[b][name].append(sum((a - c) ** 2 for a, c in zip(q, qq)) / 3 * 1e4)
fit = []
for b in UK:
    if not err[b]: continue
    r = {name: math.sqrt(st.mean(err[b][name])) for name, _ in METHODS}
    fit.append([NM[b], len(err[b]["Additive"])] + [r[n] for n, _ in METHODS] + [min(r, key=r.get)])
fit.sort(key=lambda x: x[0])
allr = {n: math.sqrt(st.mean([x for b in err for x in err[b][n]])) for n, _ in METHODS}
out["fit"] = fit; out["fit_all"] = allr; out["fit_n"] = n_fit
wins = defaultdict(int)
for row in fit: wins[row[-1]] += 1
out["fit_wins"] = dict(wins)

# ---------- consensus snapshots (UK), last pre-kick-off per match
last = {}
for (e, t), books in snap.items():
    if t >= fx[e]["commence_time"] or sum(b in books for b in UK) < 10: continue
    if e not in last or t > last[e]: last[e] = t
M_BOOK = 0.06

# ---------- worked example: a real EPL match with a lay-off at a better price
def book_odds(p, M, f=m_add): return [1 / x for x in f(p, M)]
cands = []
for e, t in last.items():
    if fx[e]["sport"] != "soccer_epl": continue
    p = fair(e, t, CONS)
    if not p: continue
    oc = [fx[e]["home"], "Draw", fx[e]["away"]]
    if any(o not in p for o in oc): continue
    pp = [p[o] for o in oc]; od = book_odds(pp, M_BOOK)
    best_draw = max((snap[(e, t)][b]["Draw"], b) for b in UK if b in snap[(e, t)] and "Draw" in snap[(e, t)][b])
    cands.append((best_draw[0] / od[1], e, t, oc, pp, od, best_draw))
cands.sort(key=lambda x: -x[0])
ratio, e, t, oc, pp, od, (bd, bdb) = cands[len(cands) // 4]       # a typical-but-favourable case, not the extreme
stake = 300
book = []
for i in range(3):
    payout = stake * od[i]; res = 3 * stake - payout
    book.append(dict(outcome=oc[i], p=pp[i], odds=od[i], stake=stake, payout=payout, result=res))
ev = sum(pp[i] * book[i]["result"] for i in range(3))
L = stake * od[1]; hedge = L / bd
hedged = []
for i in range(3):
    hedged.append(book[i]["result"] - hedge + (hedge * bd if i == 1 else 0))
out["example"] = dict(match=f'{fx[e]["home"]} v {fx[e]["away"]}', kickoff=fx[e]["commence_time"], snapshot=t, margin=M_BOOK,
                      rows=book, ev=ev, draw_best=bd, draw_best_book=NM[bdb], hedge_stake=hedge, hedged=hedged,
                      ev_hedged=sum(pp[i] * hedged[i] for i in range(3)))

# ---------- laying off: for each UK book, how often is there a strictly better price at another UK book (non-clone)?
lay = defaultdict(lambda: [0, 0, []])
for e, t in last.items():
    books = snap[(e, t)]
    for b in UK:
        bp = books.get(b)
        if not bp or len(bp) != 3: continue
        for o, pr in bp.items():
            others = [books[x][o] for x in UK if x != b and x != CLONE.get(b) and x in books and o in books[x]]
            if not others: continue
            lay[b][1] += 1
            if max(others) > pr: lay[b][0] += 1; lay[b][2].append(max(others) / pr - 1)
out["layoff"] = sorted(([NM[b], v[0] / v[1] * 100, st.mean(v[2]) * 100 if v[2] else 0] for b, v in lay.items()),
                       key=lambda r: -r[1])

# ---------- portfolio: price every match with our own book, simulate results from the consensus
P = []
for e, t in last.items():
    p = fair(e, t, CONS)
    if p and len(p) == 3: P.append([p[o] for o in sorted(p)])
out["portfolio_matches"] = len(P)
def run(f, stakes, n_sims=20000, S=900):
    """stakes: 'equal' (S/3 each) or 'prop' (S*p_i). returns per-match EV and portfolio distribution"""
    per = []
    for p in P:
        od = [1 / x for x in f(p, M_BOOK)]
        s = [S / 3] * 3 if stakes == "equal" else [S * x for x in p]
        res = [sum(s) - s[i] * od[i] for i in range(3)]
        per.append((p, res))
    ev = sum(sum(p[i] * r[i] for i in range(3)) for p, r in per)
    tot = []
    for _ in range(n_sims):
        x = 0
        for p, r in per:
            u = random.random(); i = 0 if u < p[0] else (1 if u < p[0] + p[1] else 2); x += r[i]
        tot.append(x)
    tot.sort()
    one = [r[i] for p, r in per for i in range(3)]
    return dict(ev=ev, p01=tot[int(.01 * n_sims)], p05=tot[int(.05 * n_sims)], p50=tot[n_sims // 2], p95=tot[int(.95 * n_sims)],
                loss=sum(x < 0 for x in tot) / n_sims, worst_match=min(one), handle=S * len(P), dist=tot)
res = {}
for name, f in [("Proportional", m_prop), ("Additive", m_add)]:
    for stakes in ("equal", "prop"):
        r = run(f, stakes); res[f"{name}|{stakes}"] = {k: v for k, v in r.items() if k != "dist"}
        with open(os.path.join(HERE, "gen", f"fig_k_{name[:4].lower()}_{stakes}.dat"), "w") as fh:
            fh.write("x n\n")
            lo, hi, w = -30000, 30000, 1500
            for a in range(lo, hi, w):
                fh.write(f"{a + w / 2:.0f} {sum(a <= x < a + w for x in r['dist']) / len(r['dist']) * 100:.3f}\n")
out["portfolio"] = res
json.dump(out, open(os.path.join(HERE, "results", "bookmaking.json"), "w"), indent=1, default=float)
for k, v in out.items():
    print(k, json.dumps(v, default=float)[:900])
