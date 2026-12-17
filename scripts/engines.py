#!/usr/bin/env python3
"""Shared pricing engines: steps (1)-(6). Reads odds_all.json, writes engines.json + figure data.
Stdlib only."""
import json, math, os, itertools, statistics as st
from collections import defaultdict, Counter
from datetime import datetime

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # report root (this file is in scripts/)
D = json.load(open(os.path.join(HERE, "data", "odds_all.json")))
fx = {f["event_id"]: f for f in D["fixtures"]}
def ts(s): return datetime.fromisoformat(s.replace("Z", "+00:00"))

# Public ownership as known to the author; "?" = not established. Used only to label, never to compute.
OWNER = {"coral": "Entain", "ladbrokes_uk": "Entain", "paddypower": "Flutter", "betfair_sb_uk": "Flutter",
         "skybet": "Flutter", "betfair_ex_uk": "Flutter", "betfair_ex_eu": "Flutter", "williamhill": "evoke",
         "sport888": "evoke", "virginbet": "LiveScore", "livescorebet": "LiveScore", "betsson": "Betsson",
         "nordicbet": "Betsson", "unibet_uk": "Kindred", "unibet_nl": "Kindred", "unibet_se": "Kindred",
         "unibet_fr": "Kindred", "leovegas": "LeoVegas", "leovegas_se": "LeoVegas", "winamax_fr": "Winamax",
         "winamax_de": "Winamax", "grosvenor": "Rank", "betfred_uk": "Betfred", "boylesports": "BoyleSports",
         "betvictor": "BetVictor", "betway": "Super Group", "betano_uk": "Kaizen", "casumo": "Casumo",
         "smarkets": "Smarkets", "matchbook": "Matchbook", "pinnacle": "Pinnacle", "onexbet": "1xBet",
         "marathonbet": "Marathon", "tipico_de": "Tipico", "codere_it": "Codere", "pmu_fr": "PMU",
         "betclic_fr": "Betclic", "coolbet": "Coolbet", "mybookieag": "MyBookie", "betonlineag": "BetOnline",
         "betanysports": "BetAnySports", "gtbets": "GTbets", "everygame": "Everygame"}

# ---------- price cube, pre-kickoff only
px = defaultdict(dict)                  # (e, t, outcome) -> book -> price
book_px = defaultdict(dict)             # (e, t, book) -> outcome -> price
lupd = {}
for e, rows in D["odds"].items():
    ko = fx[e]["commence_time"]
    for r in rows:
        if r["taken_at"] >= ko or r.get("market", "h2h") != "h2h": continue
        p = float(r["price"])
        px[(e, r["taken_at"], r["outcome"])][r["bookmaker"]] = p
        book_px[(e, r["taken_at"], r["bookmaker"])][r["outcome"]] = p
        lupd[(e, r["taken_at"], r["bookmaker"])] = r.get("last_update")
snaps = defaultdict(list)
for (e, t, o) in px: snaps[e].append(t)
for e in snaps: snaps[e] = sorted(set(snaps[e]))
quotes = Counter(b for v in px.values() for b in v)
BOOKS = sorted(b for b, n in quotes.items() if n >= 2000)
EXCH = {"betfair_ex_uk", "betfair_ex_eu", "smarkets", "matchbook"}
SB = [b for b in BOOKS if b not in EXCH]           # engines question is about sportsbooks
def fair(e, t, b):
    bp = book_px.get((e, t, b))
    if not bp or len(bp) != 3: return None
    s = sum(1 / x for x in bp.values()); return {o: (1 / x) / s for o, x in bp.items()}
def over(e, t, b):
    bp = book_px.get((e, t, b))
    return sum(1 / x for x in bp.values()) - 1 if bp and len(bp) == 3 else None

out = {"books": SB, "owner": {b: OWNER.get(b, "?") for b in SB}}

# ---------- (1) exact identity, and "within one ladder step"
pair = {}
for a, b in itertools.combinations(SB, 2):
    n = same = near = 0
    for v in px.values():
        if a in v and b in v:
            n += 1; same += v[a] == v[b]; near += abs(math.log(v[a] / v[b])) <= 0.025
    if n >= 300: pair[(a, b)] = dict(n=n, ident=same / n, near=near / n)
# chance baseline: identity rate between books of different owners
cross = [p["ident"] for (a, b), p in pair.items() if OWNER.get(a) != OWNER.get(b)]
out["s1"] = dict(baseline_median=st.median(cross), baseline_p90=sorted(cross)[int(.9 * len(cross))],
                 top=sorted(([a, b, p["n"], p["ident"], p["near"]] for (a, b), p in pair.items()), key=lambda r: -r[3])[:14])

# ---------- (2) after removing margins: fair-prob distance; price ratio k
for (a, b), p in pair.items():
    dif, lr, dor = [], [], []
    for (e, t, o), v in px.items():
        if a in v and b in v: lr.append(math.log(v[a] / v[b]))
    seen = set()
    for (e, t, o) in px:
        if (e, t) in seen: continue
        seen.add((e, t))
        fa, fb = fair(e, t, a), fair(e, t, b)
        if fa and fb and fa.keys() == fb.keys():
            dif.append(max(abs(fa[k] - fb[k]) for k in fa)); dor.append(over(e, t, a) - over(e, t, b))
    lr.sort()
    p.update(fair_mad=st.mean(dif) * 100 if dif else None,
             fair_same=sum(x < 0.0025 for x in dif) / len(dif) if dif else None,   # within 0.25pp
             k=math.exp(st.median(lr)), lr_iqr=(lr[int(.75 * len(lr))] - lr[int(.25 * len(lr))]) * 100,
             dor=st.mean(dor) * 100 if dor else None)
out["s2"] = sorted(([a, b, p["ident"], p["fair_same"], p["fair_mad"], p["k"], p["lr_iqr"], p["dor"]]
                    for (a, b), p in pair.items() if p["fair_same"] is not None), key=lambda r: -r[3])[:14]

# ---------- (3) moving together; and who moves to whom
def changes(b):
    ch = {}
    for e, T in snaps.items():
        for t0, t1 in zip(T, T[1:]):
            for o in ("H", "D", "A"):
                pass
    return ch
mov = {}
for (a, b), p in pair.items():
    both = either = dirsame = 0; a_to_b = b_to_a = both_to = 0
    for e, T in snaps.items():
        outs = {o for (e2, t, o) in [(e, T[0], None)]}  # placeholder
        for t0, t1 in zip(T, T[1:]):
            for o in set(book_px.get((e, t0, a), {})) & set(book_px.get((e, t1, a), {})):
                try:
                    a0, a1 = book_px[(e, t0, a)][o], book_px[(e, t1, a)][o]
                    b0, b1 = book_px[(e, t0, b)][o], book_px[(e, t1, b)][o]
                except KeyError: continue
                ca, cb = a0 != a1, b0 != b1
                if ca or cb:
                    either += 1
                    if ca and cb:
                        both += 1; dirsame += (a1 - a0) * (b1 - b0) > 0
                if a0 != b0 and a1 == b1:          # disagreed, then converged: who moved?
                    if ca and not cb: a_to_b += 1
                    elif cb and not ca: b_to_a += 1
                    else: both_to += 1
    p.update(co=both / either if either else None, co_n=either, co_dir=dirsame / both if both else None,
             a_to_b=a_to_b, b_to_a=b_to_a, both_to=both_to)
out["s3"] = sorted(([a, b, p["co"], p["co_n"], p["co_dir"], p["a_to_b"], p["b_to_a"], p["both_to"]]
                    for (a, b), p in pair.items() if p["co"] is not None and p["co_n"] >= 200), key=lambda r: -r[2])[:14]
# same last_update stamp? (would mean the aggregator reads one feed)
for (a, b), p in pair.items():
    n = s = 0
    for (e, t, bk), u in lupd.items():
        if bk == a and (e, t, b) in lupd and u and lupd[(e, t, b)]:
            n += 1; s += u == lupd[(e, t, b)]
    p["stamp_same"] = s / n if n else None

# ---------- (4) anatomy of disagreement for the closest pairs
TOP = [(r[0], r[1]) for r in out["s1"]["top"][:5]]
anat = {}
for a, b in TOP:
    role = Counter(); role_n = Counter(); hrs = defaultdict(lambda: [0, 0]); longer = Counter(); size = []
    persist = [0, 0]; boost = Counter()
    for e, T in snaps.items():
        ko = ts(fx[e]["commence_time"])
        for i, t in enumerate(T):
            pa, pb = book_px.get((e, t, a)), book_px.get((e, t, b))
            if not (pa and pb and len(pa) == 3 and len(pb) == 3): continue
            fav = min(pa, key=pa.get); dog = max(pa, key=pa.get)
            h = (ko - ts(t)).total_seconds() / 3600
            hb = "<6h" if h < 6 else "6-24h" if h < 24 else "24-72h" if h < 72 else ">72h"
            for o in pa:
                if o not in pb: continue
                r_ = "draw" if o == "Draw" else "favourite" if o == fav else "underdog" if o == dog else "other"
                role_n[r_] += 1; hrs[hb][1] += 1
                if pa[o] != pb[o]:
                    role[r_] += 1; hrs[hb][0] += 1; size.append(abs(math.log(pa[o] / pb[o])) * 100)
                    longer[a if pa[o] > pb[o] else b] += 1
                    # how many outcomes differ in this market: 1 = single-price tweak, 3 = whole market
                    if i + 1 < len(T):
                        na, nb = book_px.get((e, T[i + 1], a), {}), book_px.get((e, T[i + 1], b), {})
                        if o in na and o in nb: persist[1] += 1; persist[0] += na[o] != nb[o]
            k = sum(pa[o] != pb.get(o) for o in pa)
            if k: boost[k] += 1
    anat[f"{a}|{b}"] = dict(
        by_role={r: [role[r], role_n[r], role[r] / role_n[r] if role_n[r] else None] for r in ("favourite", "draw", "underdog")},
        by_hours={h: [v[0], v[1], v[0] / v[1] if v[1] else None] for h, v in hrs.items()},
        longer=dict(longer), size_med=st.median(size) if size else None, size_p90=sorted(size)[int(.9 * len(size))] if size else None,
        persist=persist[0] / persist[1] if persist[1] else None, persist_n=persist[1], outcomes_differing=dict(boost))
out["s4"] = anat

# ---------- (5) clustering: average linkage on distance 1 - identity (sportsbooks with full UK-region overlap)
regc = defaultdict(Counter)
for e, rows in D["odds"].items():
    for r in rows: regc[r["bookmaker"]][r.get("region")] += 1
REG = {b: c.most_common(1)[0][0] for b, c in regc.items()}
def dist(a, b):
    p = pair.get((a, b)) or pair.get((b, a)); return 1 - p["ident"] if p else None
def complete_set(bs):
    bs = list(bs)
    while True:
        bad = max(bs, key=lambda x: sum(dist(x, y) is None for y in bs if y != x))
        if sum(dist(bad, y) is None for y in bs if y != bad) == 0: return bs
        bs.remove(bad)
UKc = complete_set(b for b in SB if REG[b] == "uk")
EUc = complete_set(b for b in SB if REG[b] == "eu")
def cdist(x, y): return st.mean(dist(a, b) for a in x for b in y)
def link(bs):
    clusters = {i: [b] for i, b in enumerate(bs)}; merges = []; nid = len(bs)
    while len(clusters) > 1:
        (i, j) = min(itertools.combinations(clusters, 2), key=lambda p: cdist(clusters[p[0]], clusters[p[1]]))
        merges.append([i, j, cdist(clusters[i], clusters[j]), nid])
        clusters[nid] = clusters[i] + clusters[j]; del clusters[i], clusters[j]; nid += 1
    return clusters[nid - 1], merges
order, merges = link(UKc)
eorder, emerges = link(EUc)
out["s5"] = dict(books=UKc, order=order, merges=merges, eu_books=EUc, eu_order=eorder, eu_merges=emerges)
with open(os.path.join(HERE, "gen", "fig_heat_eu.dat"), "w") as f:
    for i, a in enumerate(eorder):
        for j, b in enumerate(eorder):
            v = 100.0 if a == b else (1 - dist(a, b)) * 100
            f.write(f"{j} {i} {v:.1f}\n")
        f.write("\n")
with open(os.path.join(HERE, "gen", "fig_heat.dat"), "w") as f:
    for i, a in enumerate(order):
        for j, b in enumerate(order):
            v = 100.0 if a == b else (1 - dist(a, b)) * 100
            f.write(f"{j} {i} {v:.1f}\n")
        f.write("\n")
# engines at a cut of distance 0.5 (i.e. >50% identical on average)
def cut(th, UKc=UKc):
    grp = {b: {b} for b in UKc}
    for i, j, d, n in merges:
        pass
    groups = [{b} for b in UKc]
    changed = True
    while changed:
        changed = False
        for g1, g2 in itertools.combinations(groups, 2):
            if cdist(list(g1), list(g2)) <= th:
                groups.remove(g1); groups.remove(g2); groups.append(g1 | g2); changed = True; break
    return [sorted(g) for g in groups]
out["s5"]["engines_50"] = cut(0.5)
out["s5"]["engines_60"] = cut(0.6)
out["s5"]["eu_engines_50"] = cut(0.5, EUc)
# effective number of independent opinions per UK snapshot: one vote per engine (cut 0.5)
eng_of = {b: i for i, g in enumerate(out["s5"]["engines_50"]) for b in g}
nb, ne = [], []
seen = set()
for (e, t, o) in px:
    if (e, t) in seen: continue
    seen.add((e, t))
    bs = [b for b in UKc if (e, t, b) in book_px]
    if len(bs) >= 5: nb.append(len(bs)); ne.append(len({eng_of[b] for b in bs}))
out["s5"]["brands_vs_engines"] = [st.mean(nb), st.mean(ne)] if nb else None

# ---------- (6) fingerprints: price ladder and margin shape
FRACS = set()
for d in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 20, 25, 30, 40, 50, 100):
    for n in range(1, 2001):
        if n / d <= 60: FRACS.add(round(1 + n / d, 2))
FRACS |= {round(x - 0.01, 2) for x in FRACS} | {round(x + 0.01, 2) for x in FRACS}  # rounding of thirds etc.
fp = {}
for b in BOOKS:
    ps = [v[b] for v in px.values() if b in v]
    on = sum(round(p, 2) in FRACS for p in ps) / len(ps)
    mid = [p for p in ps if 2.0 <= p <= 4.0]
    grid = Counter(round(p, 2) for p in mid)
    # margin shape: favourite vs underdog mark-up ratio
    fav_m, dog_m = [], []
    for (e, t, bk), bp in book_px.items():
        if bk != b or len(bp) != 3: continue
        s = sum(1 / x for x in bp.values()); f = min(bp, key=bp.get); g = max(bp, key=bp.get)
        # mark-up relative to proportional share
        fav_m.append(1 / bp[f]); dog_m.append(1 / bp[g])
    dec2 = sum(1 for p in ps if abs(p * 100 - round(p * 100)) < 1e-6 and round(p * 100) % 5 != 0) / len(ps)
    fp[b] = dict(n=len(ps), on_fraction_ladder=on, distinct_2_4=len(grid), fine_grid=dec2,
                 owner=OWNER.get(b, "?"), set24=sorted(grid))
# ladder similarity between books (Jaccard of price values used in 2.0-4.0)
lad = {}
for a, b in itertools.combinations(BOOKS, 2):
    A, B = set(fp[a]["set24"]), set(fp[b]["set24"])
    lad[(a, b)] = len(A & B) / len(A | B)
# candidate shared suppliers: high fair-prob agreement OR high identity, but different owners
cand = []
for (a, b), p in pair.items():
    if OWNER.get(a) == OWNER.get(b): continue
    cand.append([a, b, OWNER.get(a), OWNER.get(b), p["ident"], p.get("fair_same"), p.get("co"), lad.get((a, b)) or lad.get((b, a)), p.get("stamp_same")])
cand.sort(key=lambda r: -(r[5] or 0))
same_owner = [[a, b, OWNER.get(a), p["ident"], p.get("fair_same"), p.get("co"), p.get("stamp_same")]
              for (a, b), p in pair.items() if OWNER.get(a) == OWNER.get(b)]
out["s6"] = dict(fingerprint={b: {k: v for k, v in d.items() if k != "set24"} for b, d in fp.items()},
                 candidates=cand[:10], same_owner=sorted(same_owner, key=lambda r: -r[3]))
for (a, b), p in pair.items(): p["ladder"] = lad.get((a, b), lad.get((b, a)))
out["ladder_uk"] = {f"{a}|{b}": lad.get((a, b), lad.get((b, a))) for a, b in itertools.combinations(UKc, 2)}
out["pairs"] = {f"{a}|{b}": p for (a, b), p in pair.items()}
json.dump(out, open(os.path.join(HERE, "results", "engines.json"), "w"), indent=1, default=str)
print("UK",UKc,"EU",EUc); print("ok", len(SB), "sportsbooks", len(pair), "pairs; UK cluster set", len(UKc))
