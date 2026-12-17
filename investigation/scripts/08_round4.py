"""Round 4 (H75-H84): anomalies by event, time of day, regional home pricing, results/xG lags, referee and corner
fields, community structure, clone divergence, kick-off hour, non-linear lean. Writes out/h_round4.json."""
import os, math, hashlib
SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "04_hypotheses.py")).read()
exec(SRC.split('rec("H01"')[0])
exec(SRC[SRC.index("def per_book_coef"):SRC.index('rec("H17"')])
ROUND = 4; RNG.seed(7504)
from lib import mutual_info, ranks
from datetime import datetime, timezone

def h75():
    R = [(r["eid"], r["bm"], r["lu"] > r["t"], r["region"]) for r in rows]
    def chi(R):
        tot = Counter(e for e, *_ in R); bad = Counter(e for e, b, f, g in R if f); nb = sum(bad.values()); n = len(R)
        return sum((bad[e] - tot[e] * nb / n) ** 2 / (tot[e] * nb / n) for e in tot) if nb else 0
    def test(R, within_book=False):
        o = chi(R); null = []
        for _ in range(199):
            if within_book:
                by = defaultdict(list)
                for i, x in enumerate(R): by[x[1]].append(i)
                fl = [x[2] for x in R]
                for idx in by.values():
                    v = [fl[i] for i in idx]; RNG.shuffle(v)
                    for i, f in zip(idx, v): fl[i] = f
            else:
                fl = [x[2] for x in R]; RNG.shuffle(fl)
            null.append(chi([(e, b, f, g) for (e, b, _, g), f in zip(R, fl)]))
        return o, (sum(v >= o for v in null) + 1) / 200, null
    o, p, nl = test(R); _, p1, _ = test([x for x in R if half(x[0])]); _, pa, _ = test(R, True)
    return dict(effect=o, p=p, null=(mean(nl), statistics.pstdev(nl)), disc=chi([x for x in R if not half(x[0])]), conf=chi([x for x in R if half(x[0])]),
                conf_p=p1, adj_p=pa, strata={"uk": (chi([x for x in R if x[3] == "uk"]), None), "eu": (chi([x for x in R if x[3] == "eu"]), None)})
rec("H75", "Future timestamps cluster in particular events", "anomalies that co-locate", "S2", "+", h75(), unit="chi-square")
hour = lambda t: int(t[11:13])
def h76():
    by = defaultdict(lambda: ([], []))
    for r in rows: by[(r["bm"], r["half"], r["sport"])][0 if hour(r["t"]) < 7 else 1].append(abs(r["z"][0]))
    return sf([dict(c=k[0], v=mean(a) - mean(b), h=k[1], sport=k[2]) for k, (a, b) in by.items() if len(a) >= 10 and len(b) >= 10])
rec("H76", "Quotes taken at night (00-07 UTC) deviate more from the market", "regime (time of day)", "S2", "+", h76(), unit="Δ |z|")
def h77():
    uk, eu = defaultdict(list), defaultdict(list)
    for r in rows: (uk if r["region"] == "uk" else eu)[(r["eid"], r["t"])].append(r["p"][0])
    ukt = defaultdict(list)
    for (eid, t) in uk: ukt[eid].append((ts(t), t))
    U = []
    for (eid, t), v in eu.items():
        prior = [x for x in ukt[eid] if 0 <= ts(t) - x[0] <= 6 * 3600]
        if prior: U.append(dict(c=eid, v=statistics.median(uk[(eid, max(prior)[1])]) - statistics.median(v), h=half(eid), sport=fx[eid]["sport"]))
    return sf(U)
rec("H77", "UK books price the home side shorter than EU books on the same match", "distributional shift", "S2", "+", h77(), unit="Δ home probability")
# results file
NAME = {"Brighton and Hove Albion": "Brighton", "Coventry City": "Coventry", "Hull City": "Hull", "Ipswich Town": "Ipswich",
        "Leeds United": "Leeds", "Manchester City": "Man City", "Manchester United": "Man United", "Newcastle United": "Newcastle",
        "Nottingham Forest": "Nott'm Forest", "Tottenham Hotspur": "Tottenham"}
E = e0()
def ekey(r): dd, mm, yy = r["Date"].split("/"); return (f"{yy}-{mm}-{dd}", r["HomeTeam"], r["AwayTeam"])
E0 = {ekey(r): r for r in E}
M = []
for f in fx.values():
    k = (f["commence_time"][:10], NAME.get(f["home"], f["home"]), NAME.get(f["away"], f["away"]))
    if k not in E0: continue
    R = sorted([r for r in rows if r["eid"] == f["event_id"] and r["region"] == "uk"], key=lambda r: r["t"])
    cons = lambda t: [statistics.median(r["p"][i] for r in R if r["t"] == t) for i in range(3)]
    M.append(dict(eid=f["event_id"], e=E0[k], early=cons(R[0]["t"]), late=cons(R[-1]["t"]), h=half(f["event_id"])))
def perm_m(stat):
    def shuf(MM):
        v = [m["e"] for m in MM]; RNG.shuffle(v); return [dict(m, e=e) for m, e in zip(MM, v)]
    def test(MM):
        o = stat(MM); null = [stat(shuf(MM)) for _ in range(NPERM)]
        return o, (sum(v >= o for v in null) + 1) / (NPERM + 1), null
    o, p, nl = test(M); d = test([m for m in M if m["h"] == 0]); c = test([m for m in M if m["h"] == 1])
    srt = sorted(M, key=lambda m: max(m["early"])); terc = {m["eid"]: min(2, i * 3 // len(srt)) for i, m in enumerate(srt)}; ge = 0
    for _ in range(NPERM):
        MM = []
        for tq in range(3): MM += shuf([m for m in M if terc[m["eid"]] == tq])
        ge += stat(MM) >= o
    def centred(sub):
        o_ = stat(sub); nn = [stat(shuf(sub)) for _ in range(200)]; return round(o_ - mean(nn), 4)
    return dict(effect=o, p=p, null=(mean(nl), statistics.pstdev(nl)), disc=d[0], conf=c[0], conf_p=c[1], adj_p=(ge + 1) / (NPERM + 1),
                strata={f"strength tercile {tq}": (centred([m for m in M if terc[m["eid"]] == tq]), 20) for tq in range(3)}, strata_centred=True)
rec("H78", "Late price moves line up with expected goals beyond the early price", "lagged / conditional", "S2,S4", "+",
    perm_m(lambda MM: pearson([m["late"][0] - m["early"][0] for m in MM], [float(m["e"]["HxG"]) - float(m["e"]["AxG"]) - 0 for m in MM])), unit="Pearson")
EM = [dict(e=r, h=int(hashlib.md5("|".join(ekey(r)).encode()).hexdigest(), 16) % 2, month=r["Date"][3:5]) for r in E]
def perm_s4(stat, field):
    def shuf(MM):
        v = [m["e"][field] for m in MM]; RNG.shuffle(v); return [dict(m, e=dict(m["e"], **{field: x})) for m, x in zip(MM, v)]
    def test(MM):
        o = stat(MM); null = [stat(shuf(MM)) for _ in range(NPERM)]; null = [v for v in null if v == v]
        return o, (sum(v >= o for v in null) + 1) / (len(null) + 1), null
    o, p, nl = test(EM); d = test([m for m in EM if m["h"] == 0]); c = test([m for m in EM if m["h"] == 1])
    months = sorted({m["month"] for m in EM}); ge = 0
    for _ in range(NPERM):
        MM = []
        for mo in months: MM += shuf([m for m in EM if m["month"] == mo])
        ge += stat(MM) >= o
    def centred(sub):
        o_ = stat(sub); nn = [stat(shuf(sub)) for _ in range(200)]; nn = [v for v in nn if v == v]
        return round(o_ - mean(nn), 4) if o_ == o_ and nn else None
    return dict(effect=o, p=p, null=(mean(nl), statistics.pstdev(nl)), disc=d[0], conf=c[0], conf_p=c[1], adj_p=(ge + 1) / (NPERM + 1),
                strata={"month " + mo: (centred([m for m in EM if m["month"] == mo]), sum(m["month"] == mo for m in EM)) for mo in months}, strata_centred=True)
def between(MM, val, minn=3):
    by = defaultdict(list)
    for m in MM: by[m["e"]["Referee"]].append(val(m["e"]))
    g = [v for v in by.values() if len(v) >= minn]; allv = [x for v in g for x in v]
    if len(g) < 2: return float("nan")
    mu = mean(allv); tot = sum((x - mu) ** 2 for x in allv)
    return sum(len(v) * (mean(v) - mu) ** 2 for v in g) / tot if tot else float("nan")
rec("H79", "Referees differ in fouls given", "distributional / group", "S4", "+", perm_s4(lambda MM: between(MM, lambda e: float(e["HF"]) + float(e["AF"])), "Referee"), unit="η²")
imp = lambda e, c: 1 / float(e[c])
rec("H80", "Corner counts line up with the closing odds", "rank association", "S4", "+",
    perm_s4(lambda MM: spearman([imp(m["e"], "AvgCH") - imp(m["e"], "AvgCA") for m in MM], [float(m["e"]["HC"]) - float(m["e"]["AC"]) for m in MM]), "HC"), unit="Spearman")
# H81 community structure of strong links vs public groups (label propagation; agreement = share of within-community pairs publicly linked)
def h81():
    def comm(key):
        G = defaultdict(set)
        for d in PL:
            if d[key] is not None and d[key] >= 0.5: G[(d["a"], d["ra"])].add((d["b"], d["rb"])); G[(d["b"], d["rb"])].add((d["a"], d["ra"]))
        lab = {n: n for n in G}; nodes = sorted(G)
        for _ in range(20):
            for n in nodes:
                c = Counter(lab[m] for m in G[n]); lab[n] = max(sorted(c), key=lambda x: c[x]) if c else lab[n]
        return lab
    def agree(lab, mp):
        pairs = [(a, b) for a in lab for b in lab if a < b and lab[a] == lab[b]]
        return mean([linked(mp.get(a[0], a[0]), a[1], mp.get(b[0], b[0]), b[1]) for a, b in pairs]) if pairs else float("nan")
    out = {}
    for key in ("r", "r_h0", "r_h1", "r_adj"):
        lab = comm(key); o = agree(lab, {}); books = sorted({n[0] for n in lab}); null = []
        for _ in range(NPERM if key in ("r", "r_h1", "r_adj") else 0):
            sh = books[:]; RNG.shuffle(sh); null.append(agree(lab, dict(zip(books, sh))))
        out[key] = (o, (sum(v >= o for v in null) + 1) / (len(null) + 1) if null else None, null)
    return dict(effect=out["r"][0], p=out["r"][1], null=(mean(out["r"][2]), statistics.pstdev(out["r"][2])), disc=out["r_h0"][0], conf=out["r_h1"][0],
                conf_p=out["r_h1"][1], adj_p=out["r_adj"][1], strata={})
rec("H81", "Communities in the strong-link graph coincide with public groups", "graph communities", "S2", "+", h81(), unit="share of within-community pairs publicly linked",
    note="restates H01 at community level: a refinement, not a new connection")
def h82():
    CL = [("betano_uk", "betvictor", "uk"), ("livescorebet", "virginbet", "uk"), ("unibet_nl", "unibet_se", "eu"), ("coral", "ladbrokes_uk", "uk")]
    key = defaultdict(dict)
    for r in rows: key[(r["eid"], r["t"], r["region"])][r["bm"]] = r
    U = []
    for a, b, reg in CL:
        for (eid, t, rg), B in key.items():
            if rg == reg and a in B and b in B:
                U.append(dict(c=(a, b, eid), v=(B[a]["vec"] != B[b]["vec"]) * (1 if B[a]["ttk"] >= 24 else -1), h=half(eid), sport=B[a]["sport"], far=B[a]["ttk"] >= 24))
    by = defaultdict(lambda: ([], []))
    for u in U: by[(u["c"][0], u["c"][1], u["h"], u["sport"])][0 if u["far"] else 1].append(abs(u["v"]))
    return sf([dict(c=k[:2], v=mean(a) - mean(b), h=k[2], sport=k[3]) for k, (a, b) in by.items() if a and b])
rec("H82", "Clone books differ more far from kick-off than close to it", "granularity (time)", "S2", "+", h82(), unit="Δ share of differing quotes")
rec("H83", "Evening kick-offs carry lower margins", "rank association", "S1,S2", "+",
    sf(per_book_coef(lambda R: -spearman([hour(fx[r["eid"]]["commence_time"]) for r in R], [r["ov"] for r in R]))), unit="−mean Spearman(hour, overround)")
def h84():
    U = []; by = defaultdict(list)
    for r in rows: by[(r["bm"], r["half"], r["sport"])].append(r)
    for (bm, h, s), R in by.items():
        if len(R) < 60: continue
        x = [r["loo"][0] for r in R]; y = [r["z"][0] for r in R]; o = mutual_info(x, y); nn = []
        for _ in range(20): yy = y[:]; RNG.shuffle(yy); nn.append(mutual_info(x, yy))
        U.append(dict(c=bm, v=o - mean(nn), h=h, sport=s))
    return sf(U)
rec("H84", "Books lean on favourites non-linearly (mutual information beyond the linear lean)", "mutual information", "S2", "+", h84(), unit="MI excess (nats)")
save("h_round4.json", H)
