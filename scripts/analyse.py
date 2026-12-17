#!/usr/bin/env python3
"""Microstructure analysis of the odds archive (odds_all.json from fetch_all.py)
plus EPL results (football-data.co.uk E0.csv). Writes stats.json and fig_*.dat.
Stdlib only."""
import csv, json, math, os, random, statistics as st, sys
from collections import defaultdict
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # report root (this file is in scripts/)
D = json.load(open(os.path.join(HERE, "data", "odds_all.json")))
RES = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "data", "E0.csv")
EXCH = {"betfair_ex_uk", "betfair_ex_eu", "smarkets", "matchbook", "betfair_ex_au"}
MOVE = 0.01      # 1 pp in fair probability
EV_T = 0.02      # backtest threshold
random.seed(7)

def ts(s): return datetime.fromisoformat(s.replace("Z", "+00:00"))
def med(v): return st.median(v) if v else float("nan")
def pct(v, q):
    if not v: return float("nan")
    v = sorted(v); return v[min(len(v) - 1, int(q * len(v)))]

# ---------- de-vigging
def prop(q):
    s = sum(q); return [x / s for x in q]
def shin(q):
    s = sum(q)
    def ps(z): return [(math.sqrt(z * z + 4 * (1 - z) * x * x / s) - z) / (2 * (1 - z)) for x in q]
    lo, hi = 0.0, 0.4
    if sum(ps(lo)) <= 1: return prop(q), 0.0
    for _ in range(60):
        m = (lo + hi) / 2
        if sum(ps(m)) > 1: lo = m
        else: hi = m
    p = ps(hi); t = sum(p); return [x / t for x in p], hi

# ---------- build books: event -> snapshot -> book -> {outcome: price}, plus last_update
fx = {f["event_id"]: f for f in D["fixtures"]}
snap = defaultdict(lambda: defaultdict(dict))       # (eid, taken_at) -> book -> outcome -> price
lupd = {}                                           # (eid, taken_at, book) -> last_update
region = {}
for eid, rows in D["odds"].items():
    for r in rows:
        if r.get("market", "h2h") != "h2h": continue
        k = (eid, r["taken_at"]); snap[k][r["bookmaker"]][r["outcome"]] = float(r["price"])
        lupd[(eid, r["taken_at"], r["bookmaker"])] = r.get("last_update")
        region[k] = r.get("region")
events = defaultdict(list)
for (eid, t) in snap: events[eid].append(t)
for e in events: events[e].sort()
outcomes = {e: sorted({o for t in events[e] for b in snap[(e, t)].values() for o in b}) for e in events}
allbooks = sorted({b for k in snap for b in snap[k]})
times = sorted(t for e in events for t in events[e])
stats = dict(window=[times[0], times[-1]], snapshots=len({t for (e, t) in snap}),
             event_snapshots=len(snap), events=len(events), fixtures=len(fx), books=len(allbooks),
             prices=sum(len(v) for v in D["odds"].values()))

def complete(e, book_prices): return len(book_prices) == len(outcomes[e]) == 3

CONS = "consensus"
COMM = 0.02
def net(b, pr): return 1 + (pr - 1) * (1 - COMM) if b in EXCH else pr
_fc = {}
def fair(e, t, b, method=shin):
    if b == CONS:
        k = (e, t)
        if k not in _fc:
            ps = [fair(e, t, x) for x in snap[k] if x not in EXCH]
            ps = [p for p in ps if p]
            if len(ps) < 3: _fc[k] = None
            else:
                m = {o: st.median(p[o] for p in ps) for o in outcomes[e]}; z = sum(m.values())
                _fc[k] = {o: v / z for o, v in m.items()}
        return _fc[k]
    bp = snap[(e, t)].get(b)
    if not bp or not complete(e, bp): return None
    oc = outcomes[e]; p = method([1 / bp[o] for o in oc])
    return dict(zip(oc, p[0] if method is shin else p))

def pre(e):   # snapshots before kickoff
    k = fx[e]["commence_time"]; return [t for t in events[e] if t < k]

# ---------- §1 overround and where it sits
orr = defaultdict(list); orf = defaultdict(list); orl = defaultdict(list); gap_long = []
for (e, t), books in snap.items():
    if t >= fx[e]["commence_time"]: continue
    oc = outcomes[e]
    for b, bp in books.items():
        if not complete(e, bp): continue
        q = [1 / bp[o] for o in oc]; o_ = sum(q) - 1; orr[b].append(o_)
        ps, z = shin(q); pp = prop(q)
        fi = min(range(3), key=lambda i: bp[oc[i]]); li = max(range(3), key=lambda i: bp[oc[i]])
        # margin loaded on an outcome = q_i - p_i^shin, as share of p_i
        orf[b].append(q[fi] / ps[fi] - 1); orl[b].append(q[li] / ps[li] - 1)
        gap_long.append((pp[li] - ps[li]) * 100)
sec1 = sorted(([b, len(v), st.mean(v) * 100, med(v) * 100, st.mean(orf[b]) * 100, st.mean(orl[b]) * 100]
               for b, v in orr.items() if len(v) >= 30), key=lambda r: r[2])
stats["s1"] = dict(table=sec1, shin_prop_gap_longshot_pp_mean=st.mean(gap_long), shin_prop_gap_p90=pct(gap_long, .9))

# ---------- results (EPL only)
def canon(n):
    n = n.lower().replace("manchester", "man").replace("nottingham", "nott'm").replace("&", "and")
    for w in [" united", " city", " town", " hotspur", " wanderers", " and hove albion", "afc ", " albion"]:
        n = n.replace(w, "")
    return n.replace("man utd", "man").strip() if False else n.strip()
def key(n):
    c = canon(n); t = c.split()
    return " ".join(t[:2]) if t and t[0] == "man" else (t[0] if t else c)
res = {}
if os.path.exists(RES):
    for r in csv.DictReader(open(RES, encoding="utf-8-sig")):
        if not r.get("FTR"): continue
        d = datetime.strptime(r["Date"], "%d/%m/%Y").date().isoformat()
        res[(d, key(r["HomeTeam"]), key(r["AwayTeam"]))] = r["FTR"]
def result(e):
    f = fx[e]; d = f["commence_time"][:10]
    r = res.get((d, key(f["home"]), key(f["away"])))
    if not r: return None
    return {"H": f["home"], "A": f["away"], "D": "Draw"}[r]
scored = [e for e in events if fx[e]["sport"] == "soccer_epl" and result(e) and pre(e)]
stats["scored_events"] = len(scored)
stats["epl_finished"] = sum(1 for e in events if fx[e]["sport"] == "soccer_epl" and fx[e]["commence_time"] < times[-1])

# ---------- §2 closing scores
def closing(e, b):
    for t in reversed(pre(e)):
        p = fair(e, t, b)
        if p: return p, t
    return None, None
ll = defaultdict(list); br = defaultdict(list); rel = defaultdict(list)
cons_ll, cons_br = [], []
for e in scored:
    y = result(e); oc = outcomes[e]; cps = []
    for b in allbooks:
        p, _ = closing(e, b)
        if not p: continue
        cps.append(p)
        ll[b].append(-math.log(max(p[y], 1e-9)))
        br[b].append(sum((p[o] - (o == y)) ** 2 for o in oc))
        for o in oc: rel[b].append((p[o], o == y))
    pc_, _ = closing(e, CONS)
    if pc_:
        for o in oc: rel[CONS].append((pc_[o], o == y))
    if cps:
        c = {o: st.mean(p[o] for p in cps) for o in oc}
        cons_ll.append(-math.log(c[y])); cons_br.append(sum((c[o] - (o == y)) ** 2 for o in oc))
nmin = max(5, int(0.8 * len(scored)))
sec2 = sorted(([b, len(ll[b]), st.mean(ll[b]), st.mean(br[b])] for b in ll if len(ll[b]) >= nmin), key=lambda r: r[2])
# paired bootstrap: is the best book really better than consensus / the median book?
stats["s2"] = dict(table=sec2, consensus=[len(cons_ll), st.mean(cons_ll) if cons_ll else None,
                                          st.mean(cons_br) if cons_br else None], nmin=nmin)
REF = sec2[0][0] if sec2 else "pinnacle"
# robust ref choice: the best book among those quoted in >=95% of pre-kickoff snapshots
cover = {b: sum(1 for e in events for t in pre(e) if fair(e, t, b)) for b in allbooks}
tot = sum(len(pre(e)) for e in events)
stats["coverage"] = {b: cover[b] / tot for b in allbooks}
REF = CONS
# paired bootstrap of per-match log-loss: best book vs consensus
best = sec2[0][0]; diffs = []
for e in scored:
    y = result(e); pb, _ = closing(e, best); pc, _ = closing(e, CONS)
    if pb and pc: diffs.append(-math.log(pb[y]) + math.log(pc[y]))
bs = sorted(st.mean(random.choice(diffs) for _ in diffs) for _ in range(5000))
stats["s2"]["best_vs_cons"] = [best, st.mean(diffs), bs[125], bs[4875]]
# worst vs consensus
worst = sec2[-1][0]; dw = []
for e in scored:
    y = result(e); pb, _ = closing(e, worst); pc, _ = closing(e, CONS)
    if pb and pc: dw.append(-math.log(pb[y]) + math.log(pc[y]))
bw = sorted(st.mean(random.choice(dw) for _ in dw) for _ in range(5000))
stats["s2"]["worst_vs_cons"] = [worst, st.mean(dw), bw[125], bw[4875]]
stats["ref"] = REF
spread = sec2[-1][2] - sec2[0][2] if sec2 else 0
stats["s2"]["ll_spread"] = spread
# reliability for ref (10 bins), across all outcomes
bins = [[0, 0, 0] for _ in range(10)]
for p, hit in rel[REF]:
    i = min(9, int(p * 10)); bins[i][0] += 1; bins[i][1] += p; bins[i][2] += hit
with open(os.path.join(HERE, "gen", "fig_rel.dat"), "w") as f:
    f.write("pred obs n\n")
    for n, sp, sh in bins:
        if n: f.write(f"{sp/n:.4f} {sh/n:.4f} {n}\n")
stats["s2"]["rel_bins"] = [[n, sp / n if n else None, sh / n if n else None] for n, sp, sh in bins]

# ---------- §3 lead-lag (snapshot resolution + last_update timestamps)
lags = defaultdict(list); lead = defaultdict(lambda: [0, 0]); follow = defaultdict(lambda: [0, 0])
refmoves = 0
opp = defaultdict(int)
for e in events:
    ts_ = pre(e)
    for t0, t1, t2 in zip(ts_, ts_[1:], ts_[2:] + [None]):
        r0, r1 = fair(e, t0, REF), fair(e, t1, REF)
        if not (r0 and r1): continue
        for o in outcomes[e]:
            d = r1[o] - r0[o]
            if abs(d) < MOVE: continue
            refmoves += 1
            mv = [lupd[(e, t1, b)] for b in snap[(e, t1)] if b != REF and lupd.get((e, t1, b)) and fair(e, t0, b) and fair(e, t1, b) and (fair(e, t1, b)[o] - fair(e, t0, b)[o]) * d > 0 and abs(fair(e, t1, b)[o] - fair(e, t0, b)[o]) >= MOVE / 2]
            ru = sorted(mv)[len(mv) // 2] if mv else None
            for b in allbooks:
                if b == REF: continue
                b0, b1 = fair(e, t0, b), fair(e, t1, b)
                if not (b0 and b1): continue
                db = b1[o] - b0[o]; opp[b] += 1
                if db * d > 0 and abs(db) >= MOVE / 2:          # moved with ref in the same interval
                    bu = lupd.get((e, t1, b))
                    if ru and bu: lags[b].append((ts(bu) - ts(ru)).total_seconds())
                    lead[b][1] += 1
                    if ru and bu and ts(bu) < ts(ru): lead[b][0] += 1
                elif t2:                                       # did it follow next snapshot?
                    b2 = fair(e, t2, b)
                    if b2:
                        follow[b][1] += 1
                        if (b2[o] - b1[o]) * d > 0 and abs(b2[o] - b1[o]) >= MOVE / 2: follow[b][0] += 1
sec3 = []
for b in allbooks:
    if b == REF or len(lags[b]) < 20: continue
    sec3.append([b, len(lags[b]), med(lags[b]), pct(lags[b], .9),
                 100 * lead[b][0] / max(1, lead[b][1]),
                 100 * follow[b][0] / max(1, follow[b][1]) if follow[b][1] else None, follow[b][1], 100 * lead[b][1] / max(1, opp[b]), opp[b]])
sec3.sort(key=lambda r: r[2])
# baseline: P(book moves >=0.5pp in an interval) unconditionally
base_mv = defaultdict(lambda: [0, 0])
for e in events:
    ts_ = pre(e)
    for t0, t1 in zip(ts_, ts_[1:]):
        for b in allbooks:
            b0, b1 = fair(e, t0, b), fair(e, t1, b)
            if b0 and b1:
                for o in outcomes[e]:
                    base_mv[b][1] += 1; base_mv[b][0] += abs(b1[o] - b0[o]) >= MOVE / 2
stats["s3"] = dict(table=sec3, refmoves=refmoves,
                   base_move_rate={b: 100 * v[0] / v[1] for b, v in base_mv.items() if v[1]})
# cadence
gaps = [(ts(b) - ts(a)).total_seconds() / 3600 for e in events for a, b in zip(pre(e), pre(e)[1:])]
stats["cadence_h"] = dict(median=med(gaps), p10=pct(gaps, .1), p90=pct(gaps, .9))

# ---------- §4 CLV by time to start
BK = [("$>$48h", 48, 1e9), ("24--48h", 24, 48), ("6--24h", 6, 24), ("1--6h", 1, 6), ("15m--1h", .25, 1), ("$<$15m", 0, .25)]
clv = defaultdict(list); clv_b = defaultdict(lambda: defaultdict(list))
for e in events:
    ko = ts(fx[e]["commence_time"]); P = pre(e)
    if len(P) < 2: continue
    close = snap[(e, P[-1])]
    for t in P[:-1]:
        h = (ko - ts(t)).total_seconds() / 3600
        lab = next(l for l, lo, hi in BK if lo <= h < hi)
        for b, bp in snap[(e, t)].items():
            cb = close.get(b)
            if not cb: continue
            for o, pr in bp.items():
                if o in cb:
                    c = pr / cb[o] - 1; clv[lab].append(c); clv_b[lab][o == min(cb, key=cb.get)].append(c)
sec4 = [[l, len(clv[l]), st.mean(clv[l]) * 100 if clv[l] else None,
         st.mean(clv_b[l][True]) * 100 if clv_b[l][True] else None,
         st.mean(clv_b[l][False]) * 100 if clv_b[l][False] else None] for l, _, _ in BK]
stats["s4"] = sec4
with open(os.path.join(HERE, "gen", "fig_clv.dat"), "w") as f:
    f.write("i lab clv fav dog\n")
    for i, r in enumerate(sec4):
        if r[2] is not None: f.write(f"{i} {{{r[0]}}} {r[2]:.3f} {r[3] or 0:.3f} {r[4] or 0:.3f}\n")

# ---------- §5 EV vs reference
evs = defaultdict(list); evpos = defaultdict(lambda: [0, 0]); life = []
first_bets = {}
for e in events:
    P = pre(e); run = {}
    for t in P:
        ref = fair(e, t, REF)
        if not ref: continue
        cur = set()
        for b, bp in snap[(e, t)].items():
            if b == REF: continue
            for o, pr in bp.items():
                if o not in ref: continue
                ev = ref[o] * net(b, pr) - 1
                evs[b].append(ev); evpos[b][1] += 1
                if ev > 0: evpos[b][0] += 1
                if ev > EV_T:
                    cur.add((b, o)); run.setdefault((b, o), t)
                    if (o) not in first_bets.get(e, {}):
                        first_bets.setdefault(e, {})[o] = (net(b, pr), ev, b, t)
        for k in list(run):
            if k not in cur:
                life.append((ts(t) - ts(run[k])).total_seconds() / 3600); del run[k]
    for k, t0 in run.items():   # alive until last pre-kickoff snapshot: censored
        life.append((ts(P[-1]) - ts(t0)).total_seconds() / 3600)
sec5 = sorted(([b, evpos[b][1], 100 * evpos[b][0] / evpos[b][1], 100 * pct(evs[b], .99)]
               for b in evs if evpos[b][1] >= 200), key=lambda r: -r[2])
# backtest on scored EPL matches, first sighting of EV>2% per event/outcome, 1 unit flat
pnl = []
for e in scored:
    y = result(e)
    for o, (pr, ev, b, t) in first_bets.get(e, {}).items():
        pnl.append((e, (pr - 1) if o == y else -1.0, b, ev))
def boot(p, n=5000):
    if not p: return None, None, None
    byev = defaultdict(list)
    for e, x, *_ in p: byev[e].append(x)
    keys = list(byev); out = []
    for _ in range(n):
        s = [x for k in (random.choice(keys) for _ in keys) for x in byev[k]]
        out.append(sum(s) / len(s))
    out.sort(); return sum(x for _, x, *_ in p) / len(p), out[int(.025 * n)], out[int(.975 * n)]
roi = boot(pnl)
stats["s5"] = dict(table=sec5, life_h=[med(life), pct(life, .9), len(life)], bets=len(pnl),
                   roi=roi, mean_ev=st.mean(x[3] for x in pnl) if pnl else None,
                   by_book=sorted(([b, sum(1 for x in pnl if x[2] == b)] for b in {x[2] for x in pnl}), key=lambda r: -r[1])[:6])
# same backtest excluding exchanges (commission)
pnl_ne = [x for x in pnl if x[2] not in EXCH]
stats["s5"]["roi_no_exch"] = boot(pnl_ne); stats["s5"]["bets_no_exch"] = len(pnl_ne)

# ---------- §6 arbitrage
def arbs(exclude):
    found = {}
    for (e, t), books in snap.items():
        if t >= fx[e]["commence_time"]: continue
        oc = outcomes[e]; best = {}
        for b, bp in books.items():
            if b in exclude: continue
            for o, pr in bp.items():
                if o in oc and net(b, pr) > best.get(o, (0,))[0]: best[o] = (net(b, pr), b)
        if len(best) == 3:
            s = sum(1 / best[o][0] for o in oc)
            if s < 1: found[(e, t)] = (1 / s - 1, best)
    return found
def arbstats(found):
    days = (ts(times[-1]) - ts(times[0])).total_seconds() / 86400
    edges = [v[0] * 100 for v in found.values()]
    lifes, surv, n = [], 0, 0
    for e in events:
        P = pre(e); i = 0
        while i < len(P):
            if (e, P[i]) in found:
                j = i
                while j + 1 < len(P) and (e, P[j + 1]) in found: j += 1
                n += 1; surv += j > i
                lifes.append((ts(P[j]) - ts(P[i])).total_seconds() / 3600)
                i = j + 1
            else: i += 1
    return dict(snapshots=len(found), episodes=n, per_day=n / days, med_edge=med(edges), max_edge=max(edges) if edges else None,
                med_life_h=med(lifes), surv_pct=100 * surv / n if n else None,
                books=sorted({b for v in found.values() for _, b in v[1].values()}))
A_all, A_ne = arbs(set()), arbs(EXCH)
stats["s6"] = dict(all=arbstats(A_all), no_exch=arbstats(A_ne))
# stale share: in arb snapshots (no exch), was a leg's last_update older than 2h at capture?
stale = 0
for (e, t), (edge, best) in A_ne.items():
    if any(lupd.get((e, t, b)) and (ts(t) - ts(lupd[(e, t, b)])).total_seconds() > 7200 for _, b in best.values()): stale += 1
stats["s6"]["stale_leg_pct"] = 100 * stale / len(A_ne) if A_ne else None

# ---------- §7 biases (closing ref, EPL scored)
fl = []; home = []; draw = []
for e in scored:
    p, _ = closing(e, REF)
    if not p: continue
    y = result(e); f = fx[e]
    for o in outcomes[e]: fl.append((p[o], 1.0 if o == y else 0.0))
    home.append((p[f["home"]], y == f["home"])); draw.append((p["Draw"], y == "Draw"))
def ols(xy):
    n = len(xy); mx = sum(x for x, _ in xy) / n; my = sum(y for _, y in xy) / n
    sxx = sum((x - mx) ** 2 for x, _ in xy); b = sum((x - mx) * (y - my) for x, y in xy) / sxx
    res_ = [y - (my + b * (x - mx)) for x, y in xy]; se = math.sqrt(sum(r * r for r in res_) / (n - 2) / sxx)
    return b, se, my - b * mx
fb = [[lo, hi, 0, 0.0, 0.0] for lo, hi in [(0, .15), (.15, .3), (.3, .5), (.5, 1)]]
for p, y in fl:
    for r in fb:
        if r[0] <= p < r[1]: r[2] += 1; r[3] += p; r[4] += y
stats["s7"] = dict(n=len(home), slope=ols(fl) if len(fl) > 3 else None,
                   buckets=[[lo, hi, n, sp / n if n else None, sy / n if n else None] for lo, hi, n, sp, sy in fb],
                   home=[st.mean(p for p, _ in home), st.mean(y for _, y in home)] if home else None,
                   draw=[st.mean(p for p, _ in draw), st.mean(y for _, y in draw)] if draw else None)
lg = {}
for s in sorted({f["sport"] for f in fx.values()}):
    E = [e for e in events if fx[e]["sport"] == s]
    nb = [len([b for b in snap[(e, t)] if complete(e, snap[(e, t)][b])]) for e in E for t in pre(e)]
    o_ = [sum(1 / x for x in bp.values()) - 1 for e in E for t in pre(e) for bp in snap[(e, t)].values() if complete(e, bp)]
    lg[s] = [len(E), st.mean(nb) if nb else None, st.mean(o_) * 100 if o_ else None]
stats["s7"]["leagues"] = lg

# ---------- §8 data quality
stale_q = [(ts(t) - ts(lupd[(e, t, b)])).total_seconds() / 3600 for (e, t, b) in lupd if lupd[(e, t, b)]]
inc = sum(1 for (e, t), books in snap.items() for bp in books.values() if not complete(e, bp))
totq = sum(len(books) for books in snap.values())
cr = D["credits"]["data"]
stats["s8"] = dict(stale_gt1h=100 * sum(x > 1 for x in stale_q) / len(stale_q),
                   stale_gt6h=100 * sum(x > 6 for x in stale_q) / len(stale_q),
                   incomplete_pct=100 * inc / totq,
                   credits=sum(r.get("cost", 0) for r in cr), credit_calls=len(cr),
                   credit_first=cr[-1]["ts"] if cr else None, meta=D["credits"].get("meta"),
                   snaps_per_event=[med([len(pre(e)) for e in events]), min(len(pre(e)) for e in events), max(len(pre(e)) for e in events)],
                   regions={r: sum(1 for v in region.values() if v == r) for r in set(region.values())})
first_b = {b: 0 for b in allbooks}; drop = 0; tot_e = 0
for e in events:
    P = pre(e)
    if len(P) < 3: continue
    tot_e += 1
    a, z = set(snap[(e, P[0])]), set(snap[(e, P[-1])])
    drop += len(a - z) / max(1, len(a))
stats["s8"]["dropout_share"] = 100 * drop / max(1, tot_e)
stats["s8"]["postko_snaps"] = sum(1 for (e, t) in snap if t >= fx[e]["commence_time"])
json.dump(stats, open(os.path.join(HERE, "results", "stats.json"), "w"), indent=1, default=str)

