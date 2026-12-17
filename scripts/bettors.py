#!/usr/bin/env python3
"""Chapter 9: three hypothetical bettors, measured on costs only (no match results).
Cost of a £1 bet at price o when the consensus fair probability is p*:  c = 1 - p* * o  (expected loss per £1).
Reuses the data loading and consensus code from analyse.py (its top part, executed, not imported).
Writes bettors.json and fig_b*.dat. Stdlib only. Seeded."""
import os, json, math, random, itertools, statistics as st
from collections import defaultdict

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # report root (this file is in scripts/)
src = open(os.path.join(HERE, "scripts", "analyse.py")).read()
exec(src[:src.index("# ---------- §1")])          # D, fx, snap, events, outcomes, fair(), CONS, EXCH, net(), pre()
random.seed(11)

UK = ["betvictor", "betano_uk", "livescorebet", "virginbet", "grosvenor", "casumo", "leovegas", "unibet_uk",
      "coral", "ladbrokes_uk", "williamhill", "sport888", "paddypower", "betfair_sb_uk", "skybet",
      "betfred_uk", "betway", "boylesports"]
UKX = ["betfair_ex_uk", "smarkets", "matchbook"]
ENGINE = {b: b for b in UK}; ENGINE["betano_uk"] = "betvictor"; ENGINE["virginbet"] = "livescorebet"
NM = {"betvictor": "BetVictor", "betano_uk": "Betano", "livescorebet": "LiveScore Bet", "virginbet": "Virgin Bet",
      "grosvenor": "Grosvenor", "casumo": "Casumo", "leovegas": "LeoVegas", "unibet_uk": "Unibet UK",
      "coral": "Coral", "ladbrokes_uk": "Ladbrokes", "williamhill": "William Hill", "sport888": "888sport",
      "paddypower": "Paddy Power", "betfair_sb_uk": "Betfair SB", "skybet": "Sky Bet", "betfred_uk": "Betfred",
      "betway": "Betway", "boylesports": "BoyleSports"}
def h(t, e): return (ts(fx[e]["commence_time"]) - ts(t)).total_seconds() / 3600

# UK pre-kick-off snapshots with a consensus
S = []
for (e, t), books in snap.items():
    if t >= fx[e]["commence_time"]: continue
    if sum(b in books for b in UK) < 10: continue
    p = fair(e, t, CONS)
    if p: S.append((e, t, p))
out = {"uk_snapshots": len(S), "events": len({e for e, _, _ in S})}

def legs(e, t, p):
    """outcomes ordered favourite, middle, longshot by consensus probability"""
    oc = sorted(p, key=lambda o: -p[o]); return oc
def is_draw(o): return o == "Draw"

# ---------- A. fun bettor: cost per £1 by book and by what they back (match day = last 24 h)
cost = defaultdict(lambda: defaultdict(list))     # book -> kind -> costs
for e, t, p in S:
    if h(t, e) > 24: continue
    oc = legs(e, t, p)
    kinds = {oc[0]: "fav", oc[2]: "long"}
    for o in oc:
        if is_draw(o): kinds[o] = "draw"
    for b in UK:
        bp = snap[(e, t)].get(b)
        if not bp or len(bp) != 3: continue
        for o in oc:
            c = 1 - p[o] * bp[o]
            cost[b]["any"].append(c)
            if o in kinds: cost[b][kinds[o]].append(c)
A = []
for b in UK:
    m = {k: st.mean(v) * 100 for k, v in cost[b].items()}
    A.append([b, m["fav"], m["draw"], m["long"], m["any"], len(cost[b]["any"])])
A.sort(key=lambda r: r[1])
out["fun_by_book"] = A
allfav = [c for b in UK for c in cost[b]["fav"]]; alllong = [c for b in UK for c in cost[b]["long"]]
alldraw = [c for b in UK for c in cost[b]["draw"]]
out["fun_kinds"] = dict(fav=st.mean(allfav) * 100, draw=st.mean(alldraw) * 100, long=st.mean(alllong) * 100)
with open(os.path.join(HERE, "gen", "fig_b_fun.dat"), "w") as f:
    f.write("i,fav,draw,long,label\n")
    for i, r in enumerate(A): f.write(f"{i},{r[1]:.3f},{r[2]:.3f},{r[3]:.3f},{NM[r[0]]}\n")

# season: 38 bets of £10 on the favourite
out["season_cost"] = {NM[r[0]]: 380 * r[1] / 100 for r in A}

# accumulators: random favourite legs from different matches on the same day, same book
fav_legs = defaultdict(lambda: defaultdict(list))   # book -> day -> [(event, return per £1)]
for e, t, p in S:
    if h(t, e) > 24: continue
    o = legs(e, t, p)[0]
    for b in UK:
        bp = snap[(e, t)].get(b)
        if bp and o in bp: fav_legs[b][fx[e]["commence_time"][:10]].append((e, p[o] * bp[o]))
acca = {}
for b in UK:
    pool = [(d, L) for d, L in fav_legs[b].items() if len({e for e, _ in L}) >= 4]
    if not pool: continue
    res = {}
    for n in (1, 2, 3, 4):
        R = []
        for _ in range(4000):
            d, L = random.choice(pool)
            byev = defaultdict(list)
            for e, r in L: byev[e].append(r)
            evs = random.sample(list(byev), n)
            R.append(math.prod(random.choice(byev[e]) for e in evs))
        res[n] = (1 - st.mean(R)) * 100
    acca[b] = res
out["acca"] = {NM[b]: v for b, v in acca.items()}
cheap, mid, dear = A[0][0], A[len(A) // 2][0], A[-1][0]
with open(os.path.join(HERE, "gen", "fig_b_acca.dat"), "w") as f:
    f.write("n cheap mid dear\n")
    for n in (1, 2, 3, 4): f.write(f"{n} {acca[cheap][n]:.2f} {acca[mid][n]:.2f} {acca[dear][n]:.2f}\n")
out["acca_books"] = [NM[cheap], NM[mid], NM[dear]]

# season spread (model: outcomes drawn from the consensus; costs as measured): 38 x £10 favourites at the median book
favr = [r for d in fav_legs[mid].values() for _, r in d]
favp = []
for e, t, p in S:
    if h(t, e) <= 24:
        o = legs(e, t, p)[0]; bp = snap[(e, t)].get(mid)
        if bp and o in bp: favp.append((p[o], bp[o]))
fin = []
for _ in range(20000):
    pnl = 0
    for _ in range(38):
        pr, o = random.choice(favp)
        pnl += 10 * (o - 1) if random.random() < pr else -10
    fin.append(pnl)
fin.sort()
out["season_spread"] = dict(book=NM[mid], mean=st.mean(fin), p10=fin[2000], p50=fin[10000], p90=fin[18000],
                            ahead=sum(x > 0 for x in fin) / len(fin))
with open(os.path.join(HERE, "gen", "fig_b_season.dat"), "w") as f:
    f.write("x n\n")
    for lo in range(-300, 301, 20):
        f.write(f"{lo + 10} {sum(lo <= x < lo + 20 for x in fin) / len(fin) * 100:.3f}\n")

# ---------- B. value bettor: line shopping with k accounts, value opportunities
def best_cost(e, t, p, accts, with_x=False):
    cs = []
    for o in p:
        prices = [snap[(e, t)][b][o] for b in accts if b in snap[(e, t)] and o in snap[(e, t)][b]]
        if with_x: prices += [net(b, snap[(e, t)][b][o]) for b in UKX if b in snap[(e, t)] and o in snap[(e, t)][b]]
        if prices: cs.append(1 - p[o] * max(prices))
    return st.mean(cs) if cs else None
SS = random.sample(S, min(1500, len(S)))
def curve_cost(accts, with_x=False):
    v = [best_cost(e, t, p, accts, with_x) for e, t, p in SS]; v = [x for x in v if x is not None]
    return st.mean(v) * 100
greedy, chosen = [], []
for k in range(1, len(UK) + 1):
    b = min((x for x in UK if x not in chosen), key=lambda x: curve_cost(chosen + [x]))
    chosen.append(b); greedy.append((k, NM[b], curve_cost(chosen)))
rnd = []
for k in range(1, len(UK) + 1):
    rnd.append((k, st.mean(curve_cost(random.sample(UK, k)) for _ in range(12))))
out["greedy"] = greedy; out["random_k"] = rnd
out["all_plus_exch"] = curve_cost(UK, True)
with open(os.path.join(HERE, "gen", "fig_b_accts.dat"), "w") as f:
    f.write("k greedy random\n")
    for (k, _, g), (_, r) in zip(greedy, rnd): f.write(f"{k} {g:.3f} {r:.3f}\n")

# value opportunities per week by threshold, all UK accounts (+ exchanges), first sighting per (event, outcome)
days = len({t[:10] for _, t, _ in S}); weeks = days / 7
out["weeks"] = weeks
vo = []
for th in (0, 0.01, 0.02, 0.03, 0.05):
    for with_x in (False, True):
        seen, evs = set(), []
        for e, t, p in sorted(S, key=lambda x: x[1]):
            for o in p:
                if (e, o) in seen: continue
                best = 0
                for b in UK:
                    if b in snap[(e, t)] and o in snap[(e, t)][b]: best = max(best, snap[(e, t)][b][o])
                if with_x:
                    for b in UKX:
                        if b in snap[(e, t)] and o in snap[(e, t)][b]: best = max(best, net(b, snap[(e, t)][b][o]))
                ev = p[o] * best - 1
                if ev > th: seen.add((e, o)); evs.append(ev)
        vo.append([th * 100, with_x, len(evs) / weeks, st.mean(evs) * 100 if evs else 0])
out["value_opps"] = vo

# ---------- C. arbitrageur: what a UK bettor can reach (UK sportsbooks, then + UK exchanges after 2% commission)
ev_snaps = defaultdict(list)
for e, t, p in S: ev_snaps[e].append(t)
for e in ev_snaps: ev_snaps[e].sort()
def arb_at(e, t, pool):
    bk = snap[(e, t)]; oc = outcomes[e]; best = {}
    for o in oc:
        c = [(net(b, bk[b][o]), b) for b in pool if b in bk and o in bk[b]]
        if not c: return None
        best[o] = max(c)
    s_ = sum(1 / best[o][0] for o in oc)
    return (1 / s_ - 1, {o: best[o][1] for o in oc}) if s_ < 1 else None
def arb_study(pool):
    U = {}
    for e, T in ev_snaps.items():
        for i, t in enumerate(T):
            a = arb_at(e, t, pool)
            if not a: continue
            k = (e, tuple(sorted(a[1].items())))
            if k in U: continue
            nxt = arb_at(e, T[i + 1], pool) if i + 1 < len(T) else None
            U[k] = dict(edge=a[0], alive=nxt is not None, edge_next=nxt[0] if nxt else 0,
                        exch=sum(b in UKX for b in a[1].values()), books=sorted(set(a[1].values())))
    U = list(U.values()); al = [a for a in U if a["alive"]]
    bk = defaultdict(int)
    for a in U:
        for b in a["books"]: bk[b] += 1
    return dict(found=len(U), per_week=len(U) / weeks, alive=len(al),
                median_edge=st.median(a["edge"] for a in U) * 100 if U else 0,
                median_edge_alive=st.median(a["edge_next"] for a in al) * 100 if al else 0,
                profit_best=sum(1000 * a["edge"] for a in U), profit_real=sum(1000 * a["edge_next"] for a in al),
                with_exchange_leg=sum(a["exch"] > 0 for a in U), books=sorted(bk.items(), key=lambda x: -x[1])[:8])
out["arb_uk_books"] = arb_study(UK)
out["arb_uk_plus_exch"] = arb_study(UK + UKX)
# ---------- D. robust rules: does each rule hold in every slice? slices = calendar weeks
def week(t): return ts(t).isocalendar()[1]
R1 = defaultdict(lambda: [0, 0])     # best price of all accounts beats a single book: always by construction -> measure saving
fl = defaultdict(lambda: [[], []])   # fav vs longshot cost per week
cb = defaultdict(lambda: defaultdict(list))  # week -> book -> cost (any)
for e, t, p in S:
    w = week(t); oc = legs(e, t, p)
    for b in UK:
        bp = snap[(e, t)].get(b)
        if not bp or len(bp) != 3: continue
        fl[w][0].append(1 - p[oc[0]] * bp[oc[0]]); fl[w][1].append(1 - p[oc[2]] * bp[oc[2]])
        cb[w][b].append(st.mean(1 - p[o] * bp[o] for o in oc))
weeksl = sorted(fl)
fav_lt_long = sum(st.mean(fl[w][0]) < st.mean(fl[w][1]) for w in weeksl)
# cheapest 5 books overall: are they in the cheapest half every week?
overall = sorted(UK, key=lambda b: st.mean(x for w in cb for x in cb[w].get(b, [])) if any(cb[w].get(b) for w in cb) else 9)
top5 = overall[:5]; stable = 0
for w in weeksl:
    rk = sorted([b for b in UK if cb[w].get(b)], key=lambda b: st.mean(cb[w][b]))
    stable += all(b in rk[:len(rk) // 2] for b in top5 if b in rk)
# late vs early at the same book: price at first snapshot > 48 h vs last snapshot before kick-off
lv = defaultdict(list)
for e, T in ev_snaps.items():
    early = [t for t in T if h(t, e) > 48]; late = [t for t in T if h(t, e) <= 6]
    if not early or not late: continue
    t0, t1 = early[0], late[-1]
    for b in UK:
        a, c = snap[(e, t0)].get(b), snap[(e, t1)].get(b)
        if not a or not c: continue
        for o in a:
            if o in c: lv[week(t1)].append(a[o] / c[o] - 1)
late_wins = sum(st.mean(v) < 0 for v in lv.values())
out["robust"] = dict(weeks=len(weeksl), fav_cheaper_than_long=fav_lt_long, cheap5=[NM[b] for b in top5],
                     cheap5_stable=stable, late_weeks=len(lv), late_better=late_wins,
                     late_mean=st.mean(x for v in lv.values() for x in v) * 100)
# Kelly: stake fraction f = (p*o - 1)/(o - 1) at the backtest's mean edge and odds
e_, o_ = 0.028, 3.8
out["kelly"] = dict(full=e_ / (o_ - 1) * 100, edge_lo=-0.37, edge_hi=0.47)
json.dump(out, open(os.path.join(HERE, "results", "bettors.json"), "w"), indent=1)
for k, v in out.items():
    if k not in ("fun_by_book",): print(k, v if not isinstance(v, list) or len(v) < 20 else v[:3])
for r in A: print(NM[r[0]], [round(x, 2) for x in r[1:5]])
