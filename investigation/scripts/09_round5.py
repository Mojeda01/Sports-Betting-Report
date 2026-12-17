"""Round 5 (H85-H98): fill the coverage matrix (S1 internal, S3 internal, S1xS4, S3xS4, S1xS2 MI and graph cells) and
retest rejected items under new transforms. Writes out/h_round5.json."""
import os, math, hashlib
SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "04_hypotheses.py")).read()
exec(SRC.split('rec("H01"')[0])
exec(SRC[SRC.index("# ------------------------------------------------------------------ lead-lag"):SRC.index('rec("H15"')])
exec(SRC[SRC.index("def per_book_coef"):SRC.index('rec("H17"')])
ROUND = 5; RNG.seed(8505)
from lib import mutual_info, ranks
hour = lambda t: int(t[11:13])

def perm_xy(pairs, stat=spearman, strata_fn=None):
    """pairs: list of (x, y, half, stratum). Permutation of y; holdout on half 1; confounder = shuffle within stratum."""
    def test(P):
        if len(P) < 8: return None, None, []
        x = [p[0] for p in P]; y = [p[1] for p in P]; o = stat(x, y); null = []
        for _ in range(NPERM): yy = y[:]; RNG.shuffle(yy); null.append(stat(x, yy))
        null = [v for v in null if v == v]
        return o, (sum(v >= o for v in null) + 1) / (len(null) + 1), null
    o, p, nl = test(pairs); d, _, _ = test([q for q in pairs if q[2] == 0]); c, cp, _ = test([q for q in pairs if q[2] == 1])
    st = {}; ge = 0
    S = sorted({q[3] for q in pairs})
    for s in S:
        sub = [q for q in pairs if q[3] == s]
        if len(sub) >= 8:
            so, _, sn = test(sub); st[str(s)] = (round(so - mean(sn), 4) if so == so else None, len(sub))
    for _ in range(NPERM):
        y2 = []
        x2 = []
        for s in S:
            sub = [q for q in pairs if q[3] == s]; yy = [q[1] for q in sub]; RNG.shuffle(yy); x2 += [q[0] for q in sub]; y2 += yy
        ge += stat(x2, y2) >= o
    return dict(effect=o, p=p, null=(mean(nl), statistics.pstdev(nl)), disc=d, conf=c, conf_p=cp, adj_p=(ge + 1) / (NPERM + 1), strata=st, strata_centred=True)

F = list(fx.values())
# S1 internal: discovery lead vs kick-off weekday (assoc) and MI between kick-off hour and lead
rec("H85", "Fixtures kicking off later in the week are discovered with a longer lead", "linear & rank association", "S1", "+",
    perm_xy([(__import__("datetime").datetime.strptime(f["commence_time"][:10], "%Y-%m-%d").weekday(), (ts(f["commence_time"]) - ts(f["seen_at"])) / 86400,
              half(f["event_id"]), f["sport"]) for f in F]), unit="Spearman")
rec("H86", "Kick-off hour and discovery lead are dependent (mutual information)", "mutual information", "S1", "+",
    perm_xy([(hour(f["commence_time"]), (ts(f["commence_time"]) - ts(f["seen_at"])) / 86400, half(f["event_id"]), f["sport"]) for f in F],
            stat=lambda x, y: mutual_info(x, y, bins=4)), unit="MI (nats)")
# S1 x S4
NAME = {"Brighton and Hove Albion": "Brighton", "Coventry City": "Coventry", "Hull City": "Hull", "Ipswich Town": "Ipswich",
        "Leeds United": "Leeds", "Manchester City": "Man City", "Manchester United": "Man United", "Newcastle United": "Newcastle",
        "Nottingham Forest": "Nott'm Forest", "Tottenham Hotspur": "Tottenham"}
E = e0()
def ekey(r): dd, mm, yy = r["Date"].split("/"); return (f"{yy}-{mm}-{dd}", r["HomeTeam"], r["AwayTeam"])
E0 = {ekey(r): r for r in E}
J = [(f, E0[k]) for f in F for k in [(f["commence_time"][:10], NAME.get(f["home"], f["home"]), NAME.get(f["away"], f["away"]))] if k in E0]
rec("H87", "Later kick-off hours produce more goals", "linear & rank association", "S1,S4", "+",
    perm_xy([(hour(f["commence_time"]), int(e["FTHG"]) + int(e["FTAG"]), half(f["event_id"]), f["commence_time"][5:7]) for f, e in J]), unit="Spearman")
rec("H88", "Matches discovered earlier end in more home wins", "conditional dependence", "S1,S4", "+",
    perm_xy([((ts(f["commence_time"]) - ts(f["seen_at"])) / 86400, e["FTR"] == "H", half(f["event_id"]), f["commence_time"][5:7]) for f, e in J]), unit="Spearman")
# S3 internal and S3 x S4
cr = [c for c in T["credits"]["data"] if c["remaining"] is not None]
days = sorted({c["day"] for c in cr})
ev = Counter(c["day"] for c in cr if c["endpoint"].startswith("events")); od = Counter(c["day"] for c in cr if c["endpoint"].startswith("odds"))
rec("H89", "Event-list calls one day are followed by more odds calls the next day", "lead-lag", "S3", "+",
    perm_xy([(ev[d], od[days[i + 1]], i % 2, d[5:7]) for i, d in enumerate(days[:-1])]), leak=True,
    leak_note="both call types are scheduled by the same collector loop; any dependence is the collector's design", unit="Spearman")
goals = Counter();
for r in E:
    dd, mm, yy = r["Date"].split("/"); goals[f"{yy}-{mm}-{dd}"] += int(r["FTHG"]) + int(r["FTAG"])
rec("H90", "Credit spending per day tracks the goals scored that day", "linear & rank association", "S3,S4", "+",
    perm_xy([(od[d], goals[d], i % 2, d[5:7]) for i, d in enumerate(days) if d in goals]), unit="Spearman")
# S1 x S2: MI between kick-off hour and margin; coverage-by-competition (co-occurrence / graph)
def h91():
    U = []
    by = defaultdict(list)
    for r in rows: by[(r["bm"], r["half"], r["sport"])].append(r)
    for (bm, h, s), R in by.items():
        if len(R) < 60: continue
        x = [hour(fx[r["eid"]]["commence_time"]) for r in R]; y = [r["ov"] for r in R]; o = mutual_info(x, y, bins=4); nn = []
        for _ in range(20): yy = y[:]; RNG.shuffle(yy); nn.append(mutual_info(x, yy, bins=4))
        U.append(dict(c=bm, v=o - mean(nn), h=h, sport=s))
    return sf(U)
rec("H91", "Kick-off hour and margin are dependent (mutual information)", "mutual information", "S1,S2", "+", h91(), unit="MI excess")
def h92():
    pres = defaultdict(set)
    for r in rows: pres[r["bm"]].add(r["eid"])
    epl = {e for e in fx if fx[e]["sport"] == "soccer_epl"}; ucl = set(fx) - epl
    def stat(sel):
        v = []
        for b, E_ in pres.items():
            e1 = len([e for e in E_ & epl if sel(e)]) / max(1, len([e for e in epl if sel(e)])); e2 = len([e for e in E_ & ucl if sel(e)]) / max(1, len([e for e in ucl if sel(e)]))
            v.append(abs(e1 - e2))
        return mean(v)
    def test(sel):
        o = stat(sel); null = []
        ids = [e for e in fx if sel(e)]; labs = [fx[e]["sport"] for e in ids]
        for _ in range(299):
            RNG.shuffle(labs); m = dict(zip(ids, labs)); epl2 = {e for e in ids if m[e] == "soccer_epl"}; ucl2 = set(ids) - epl2
            v = []
            for b, E_ in pres.items():
                v.append(abs(len(E_ & epl2) / max(1, len(epl2)) - len(E_ & ucl2) / max(1, len(ucl2))))
            null.append(mean(v))
        return o, (sum(x >= o for x in null) + 1) / 300, null
    o, p, nl = test(lambda e: True); c, cp, _ = test(lambda e: half(e) == 1); d, _, _ = test(lambda e: half(e) == 0)
    # confounder (calendar): keep only ISO weeks with both competitions; shuffle competition labels within each week
    import datetime as _dt
    wk = {e: _dt.date.fromisoformat(fx[e]["commence_time"][:10]).isocalendar()[:2] for e in fx}
    both = {w for w in set(wk.values()) if len({fx[e]["sport"] for e in fx if wk[e] == w}) == 2}
    ids = [e for e in fx if wk[e] in both]
    def stat_lab(m):
        epl2 = {e for e in ids if m[e] == "soccer_epl"}; ucl2 = set(ids) - epl2
        return mean([abs(len(E_ & epl2) / max(1, len(epl2)) - len(E_ & ucl2) / max(1, len(ucl2))) for E_ in pres.values()])
    oa = stat_lab({e: fx[e]["sport"] for e in ids}); ge = 0
    for _ in range(299):
        m = {}
        for w in both:
            g = [e for e in ids if wk[e] == w]; lab = [fx[e]["sport"] for e in g]; RNG.shuffle(lab); m.update(zip(g, lab))
        ge += stat_lab(m) >= oa
    return dict(effect=o, p=p, null=(mean(nl), statistics.pstdev(nl)), disc=d, conf=c, conf_p=cp, adj_p=(ge + 1) / 300,
                strata={}, weeks_with_both=len(both), events_in_those_weeks=len(ids))
rec("H92", "Which bookmakers quote a match depends on the competition", "co-occurrence / set overlap", "S1,S2", "+", h92(), unit="mean |coverage EPL − UCL|")
# transforms of rejected items
EM = [dict(e=r, h=int(hashlib.md5("|".join(ekey(r)).encode()).hexdigest(), 16) % 2, month=r["Date"][3:5]) for r in E]
def eta_gd(MM):
    by = defaultdict(list)
    for m in MM: by[m["e"]["Referee"]].append(int(m["e"]["FTHG"]) - int(m["e"]["FTAG"]))
    g = [v for v in by.values() if len(v) >= 3]; allv = [x for v in g for x in v]; mu = mean(allv); tot = sum((x - mu) ** 2 for x in allv)
    return sum(len(v) * (mean(v) - mu) ** 2 for v in g) / tot if tot else float("nan")
rec("H93", "Referees differ in home goal difference (H38 transformed to a continuous outcome)", "distributional", "S4", "+",
    perm_xy([(m["e"]["Referee"], m, m["h"], m["month"]) for m in EM],
            stat=lambda x, y: eta_gd([dict(e=dict(mm["e"], Referee=ref)) for ref, mm in zip(x, y)])), unit="η²")
d58 = PT["betclic_fr@eu|tipico_de@eu"]
rec("H94", "Betclic and Tipico share deviations in the last 24 h before kick-off (H58 at finer granularity)", "granularity", "S2", "+",
    dict(effect=d58["r_late"], p=None, null=(0, None), disc=None, conf=None, conf_p=None, adj_p=None, strata={}),
    note="the pair test has no separate permutation p for the late window; recorded as untestable at this granularity")
def h95():
    units = []
    for (eid, reg, L) in list(ser):
        if reg != "uk" or L not in EXCHANGES: continue
        for Fb in uk_books:
            if Fb in EXCHANGES or (eid, reg, Fb) not in ser: continue
            sl, sf_ = ser[(eid, reg, L)], ser[(eid, reg, Fb)]; tt = sorted(set(sl) & set(sf_))
            if len(tt) < 4: continue
            dl = [sl[tt[i + 1]] - sl[tt[i]] for i in range(len(tt) - 1)]; df = [sf_[tt[i + 1]] - sf_[tt[i]] for i in range(len(tt) - 1)]
            a = sum(dl[i] * df[i + 1] - df[i] * dl[i + 1] for i in range(len(dl) - 1) if abs(dl[i]) > 0.01 or abs(df[i]) > 0.01) * 1e4
            units.append(dict(c=eid, v=a, h=half(eid), sport=fx[eid]["sport"]))
    return sf(units)
rec("H95", "Exchanges lead bookmakers on big moves only (> 1 percentage point; H15 derived)", "lead-lag", "S2", "+", h95(), unit="asymmetry ×1e4")
def h96():
    key = defaultdict(dict)
    for r in rows:
        if r["region"] == "eu": key[(r["eid"], r["t"])][r["bm"]] = r
    G = OFFSHORE_US
    def rank_r(a, b, sel):
        x, y = [], []
        for (eid, t), B in key.items():
            if a in B and b in B and sel(eid): x.append(B[a]["z"][0]); y.append(B[b]["z"][0])
        return spearman(x, y) if len(x) > 20 else None
    books = sorted({b for B in key.values() for b in B})
    def stat(S, sel):
        ins = [rank_r(a, b, sel) for i, a in enumerate(S) for b in S[i + 1:]]; ins = [v for v in ins if v is not None]
        return mean(ins)
    o = stat(G, lambda e: True); null = [stat(RNG.sample(books, len(G)), lambda e: True) for _ in range(99)]
    c = stat(G, lambda e: half(e) == 1); cn = [stat(RNG.sample(books, len(G)), lambda e: half(e) == 1) for _ in range(99)]
    return dict(effect=o, p=(sum(v >= o for v in null) + 1) / 100, null=(mean(null), statistics.pstdev(null)), disc=stat(G, lambda e: half(e) == 0), conf=c,
                conf_p=(sum(v >= c for v in cn) + 1) / 100, adj_p=None, strata={})
rec("H96", "US-facing offshore books share deviations on ranks (H09 transformed)", "rank association", "S2", "+", h96(), unit="mean Spearman within group",
    note="99 random groups as null")
def auc(a, b):
    rk = ranks(a + b); return (sum(rk[:len(a)]) - len(a) * (len(a) + 1) / 2) / (len(a) * len(b)) - 0.5
def h97():
    by = defaultdict(lambda: ([], []))
    for r in rows:
        era = 0 if r["t"] < "2026-11-03" else 1 if r["t"] >= "2026-11-13" else None
        if era is not None: by[(r["bm"], r["half"], r["sport"])][era].append(r["ov"])
    return sf([dict(c=k[0], v=auc(b, a), h=k[1], sport=k[2]) for k, (a, b) in by.items() if len(a) >= 10 and len(b) >= 10])
rec("H97", "Margins shifted across the November gap (rank test; H25 transformed)", "regime (rank)", "S2", "two-sided", h97(), unit="AUC − 0.5")
def h98():
    by = defaultdict(lambda: ([], []))
    for r in rows: by[(r["bm"], r["half"], r["sport"])][0 if hour(r["t"]) < 7 else 1].append(math.log1p(abs(r["z"][0])))
    return sf([dict(c=k[0], v=mean(a) - mean(b), h=k[1], sport=k[2]) for k, (a, b) in by.items() if len(a) >= 10 and len(b) >= 10])
rec("H98", "Night quotes deviate more, on a log scale (H76 transformed)", "regime (log)", "S2", "+", h98(), unit="Δ log(1+|z|)")
save("h_round5.json", H)
