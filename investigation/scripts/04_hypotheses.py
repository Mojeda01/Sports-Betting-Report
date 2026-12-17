"""Round-1 hypotheses H01-H42. Every hypothesis returns the same record:
  effect (observed statistic), null (mean, sd of the permutation null), p (one-sided in the stated direction unless
  noted), disc/conf (effect on the discovery / confirmation half of events, conf_p = permutation p on the confirmation
  half), strata (effect per stratum: Simpson check), adj_p (permutation p with the null restricted within confounder
  strata), leak (True if one side is derived from the other or the result is fixed by design).
Verdicts and BH-FDR are applied in 06_verdicts.py over all rounds together. Writes out/h_round1.json."""
import math, os, pickle, random, statistics, hashlib
from collections import defaultdict, Counter
from lib import OUT, save, load, tables, probs, ts, half, spearman, pearson, e0
from groups import linked, OWNER, KAMBI, EXCHANGES, OFFSHORE_US

RNG = random.Random(42)
ROUND = 1
NPERM = 999
rows = pickle.load(open(os.path.join(OUT, "quotes_z.pkl"), "rb"))
T = tables(); Q = T["Q"]; fx = T["fx"]
PT = load("pairtests.json"); PW = load("pairs.json")
H = []

def mean(v): v = [x for x in v if x is not None and x == x]; return sum(v) / len(v) if v else float("nan")

# ------------------------------------------------------------------ generic tests
def sf(units, sign=1, strata=("sport",), adj="sport", n=NPERM):
    """Sign-flip test on cluster means. units: dict(c, v, h, **strata). H0: cluster means symmetric around 0."""
    def agg(U):
        by = defaultdict(list)
        for u in U: by[u["c"]].append(u["v"])
        return [sign * mean(v) for v in by.values() if v]
    def test(U):
        s = agg(U)
        if len(s) < 3: return None, None, (None, None)
        T0 = sum(s) / len(s); null = []
        for _ in range(n): null.append(sum(x if RNG.random() < .5 else -x for x in s) / len(s))
        return T0, (sum(v >= T0 for v in null) + 1) / (n + 1), (mean(null), statistics.pstdev(null))
    e, p, nl = test(units)
    d0 = test([u for u in units if u["h"] == 0]); d1 = test([u for u in units if u["h"] == 1])
    st = {}
    for k in strata:
        for val in sorted({str(u[k]) for u in units}):
            sub = [u for u in units if str(u[k]) == val]; st[f"{k}={val}"] = (round(mean(agg(sub)), 5) if sub else None, len(sub))
    # confounder: cluster defined within stratum (cluster x stratum), stratum-balanced mean
    ap = None
    if adj:
        by = defaultdict(list)
        for u in units: by[(u["c"], u[adj])].append(u["v"])
        cm = defaultdict(list)
        for (c, s), v in by.items(): cm[s].append(sign * mean(v))
        if all(len(v) >= 2 for v in cm.values()) and len(cm) >= 1:
            stat = lambda M: mean([mean(v) for v in M.values()])
            T0 = stat(cm); ge = 0
            for _ in range(n):
                ge += stat({s: [x if RNG.random() < .5 else -x for x in v] for s, v in cm.items()}) >= T0
            ap = (ge + 1) / (n + 1)
    return dict(effect=e, p=p, null=nl, disc=d0[0], conf=d1[0], conf_p=d1[1], strata=st, adj_p=ap)

def rec(hid, title, lens, sources, direction, res, leak=False, leak_note="", note="", unit=""):
    r = dict(id=hid, round=ROUND, title=title, lens=lens, sources=sources, direction=direction, unit=unit, leak=leak,
             leak_note=leak_note, note=note, **res)
    H.append(r); print(hid, title[:60], "effect=%s p=%s conf=%s conf_p=%s adj=%s" % (
        r["effect"] if r["effect"] is None else round(r["effect"], 4), r["p"], r["conf"] if r["conf"] is None else round(r["conf"], 4), r["conf_p"], r["adj_p"]))

# ------------------------------------------------------------------ pair-based hypotheses
PL = list(PT.values())
def pairres(key):
    d = PT[key]
    return dict(effect=d["r"], p=d["p"], null=(0.0, None), disc=d["r_h0"], conf=d["r_h1"], conf_p=d["p_h1"],
                strata={"sport=EPL": (d["r_epl"], None), "sport=UCL": (d["r_uef"], None), "ttk<24h": (d["r_late"], None),
                        "ttk>=24h": (d["r_early"], None)}, adj_p=d["p_adj"], r_adj=d["r_adj"])

def group_test(member, region=None, n=NPERM):
    """Mean partial-residual correlation within a set of pairs minus all other pairs of the same regions;
    null: random sets of the same number of books from the same region(s)."""
    def nodes(d): return (d["a"], d["ra"]), (d["b"], d["rb"])
    allp = [d for d in PL if (region is None or (d["ra"] == region and d["rb"] == region))]
    N = sorted({x for d in allp for x in nodes(d)})
    def stat(S, key="r"):
        ins = [d[key] for d in allp if nodes(d)[0] in S and nodes(d)[1] in S and d[key] is not None]
        out = [d[key] for d in allp if not (nodes(d)[0] in S and nodes(d)[1] in S) and d[key] is not None]
        return mean(ins) - mean(out) if ins and out else float("nan")
    S = {x for x in N if member(*x)}
    k = len(S)
    res = {}
    for key in ("r", "r_h0", "r_h1", "r_epl", "r_uef", "r_late", "r_early", "r_adj"):
        o = stat(S, key)
        null = [stat(set(RNG.sample(N, k)), key) for _ in range(n if key in ("r", "r_h1", "r_adj") else 0)]
        null = [v for v in null if v == v]
        res[key] = (o, (sum(v >= o for v in null) + 1) / (len(null) + 1) if null else None, null)
    return dict(effect=res["r"][0], p=res["r"][1], null=(mean(res["r"][2]), statistics.pstdev(res["r"][2])),
                disc=res["r_h0"][0], conf=res["r_h1"][0], conf_p=res["r_h1"][1],
                strata={"sport=EPL": (res["r_epl"][0], None), "sport=UCL": (res["r_uef"][0], None),
                        "ttk<24h": (res["r_late"][0], None), "ttk>=24h": (res["r_early"][0], None)},
                adj_p=res["r_adj"][1], size=k)

# H01 public links explain shared deviations (label permutation over all nodes)
def h01():
    nodes = sorted({(d["a"], d["ra"]) for d in PL} | {(d["b"], d["rb"]) for d in PL})
    names = [n[0] for n in nodes]
    def stat(names_map, key="r"):
        a, b = [], []
        for d in PL:
            if d[key] is None: continue
            x, y = names_map[(d["a"], d["ra"])], names_map[(d["b"], d["rb"])]
            (a if linked(x, d["ra"], y, d["rb"]) else b).append(d[key])
        return mean(a) - mean(b)
    ident = {n: n[0] for n in nodes}
    out = {}
    for key in ("r", "r_h0", "r_h1", "r_epl", "r_uef", "r_late", "r_early", "r_adj"):
        o = stat(ident, key); null = []
        for _ in range(NPERM if key in ("r", "r_h1", "r_adj") else 0):
            sh = names[:]; RNG.shuffle(sh); null.append(stat(dict(zip(nodes, sh)), key))
        out[key] = (o, (sum(v >= o for v in null) + 1) / (len(null) + 1) if null else None, null)
    return dict(effect=out["r"][0], p=out["r"][1], null=(mean(out["r"][2]), statistics.pstdev(out["r"][2])), disc=out["r_h0"][0],
                conf=out["r_h1"][0], conf_p=out["r_h1"][1], strata={k: (out[k][0], None) for k in ("r_epl", "r_uef", "r_late", "r_early")},
                adj_p=out["r_adj"][1])
rec("H01", "Public ownership/platform links explain shared price deviations", "graph / co-occurrence", "S2", "+", h01(), unit="Δ mean r")
rec("H02", "Coral and Ladbrokes deviate together (Entain)", "co-occurrence", "S2", "+", pairres("coral@uk|ladbrokes_uk@uk"), unit="r")
rec("H03", "LiveScore Bet and Virgin Bet deviate together", "co-occurrence", "S2", "+", pairres("livescorebet@uk|virginbet@uk"), unit="r")
rec("H04", "Betano and BetVictor deviate together (white label)", "co-occurrence", "S2", "+", pairres("betano_uk@uk|betvictor@uk"), unit="r")
rec("H05", "Kambi-platform books form a cluster", "graph", "S2", "+", group_test(lambda b, r: r == "uk" and b in KAMBI, "uk"), unit="Δ mean r")
rec("H06", "Flutter sportsbooks form a cluster", "graph", "S2", "+", group_test(lambda b, r: r == "uk" and b in ("paddypower", "betfair_sb_uk", "skybet"), "uk"), unit="Δ mean r")
rec("H07", "evoke books (William Hill, 888) form a cluster", "graph", "S2", "+", group_test(lambda b, r: r == "uk" and b in OWNER["evoke"], "uk"), unit="Δ mean r")
def h08():
    cross = [d for d in PL if d["ra"] != d["rb"]]
    same = [d for d in cross if d["a"] == d["b"]]
    def stat(S, key="r"): return mean([d[key] for d in S]) - mean([d[key] for d in cross if d not in S])
    res = {}
    for key in ("r", "r_h0", "r_h1", "r_epl", "r_uef", "r_late", "r_early", "r_adj"):
        o = stat(same, key); null = [stat(RNG.sample(cross, len(same)), key) for _ in range(NPERM if key in ("r", "r_h1", "r_adj") else 0)]
        res[key] = (o, (sum(v >= o for v in null) + 1) / (len(null) + 1) if null else None, null)
    return dict(effect=res["r"][0], p=res["r"][1], null=(mean(res["r"][2]), statistics.pstdev(res["r"][2])), disc=res["r_h0"][0],
                conf=res["r_h1"][0], conf_p=res["r_h1"][1], strata={k: (res[k][0], None) for k in ("r_epl", "r_uef", "r_late", "r_early")},
                adj_p=res["r_adj"][1])
rec("H08", "The same brand in the UK and EU feeds deviates together", "co-occurrence", "S2", "+", h08(), unit="Δ mean r")
rec("H09", "US-facing offshore books share a feed", "graph", "S2", "+", group_test(lambda b, r: r == "eu" and b in OFFSHORE_US, "eu"), unit="Δ mean r")
rec("H10", "Betsson and NordicBet deviate together", "co-occurrence", "S2", "+", pairres("betsson@eu|nordicbet@eu"), unit="r")
rec("H11", "Exchanges form a cluster", "graph", "S2", "+", group_test(lambda b, r: r == "uk" and b in EXCHANGES, "uk"), unit="Δ mean r")

# H12-H14: generation artifacts shared by linked pairs (label permutation on within-region pairs)
W = PW["within"]
def artifact(metric, sign=1):
    items = [(k.split("|")[0], k.split("|")[1], v["region"], v) for k, v in W.items()]
    books = sorted({x for a, b, r, v in items for x in (a, b)})
    def stat(mp, key="all"):
        A, B = [], []
        for a, b, r, v in items:
            if key not in v or metric(v[key]) is None: continue
            (A if linked(mp[a], r, mp[b], r) else B).append(metric(v[key]))
        return sign * (mean(A) - mean(B))
    ident = {b: b for b in books}; out = {}
    for key in ("all", "0", "1", "soccer_epl", "soccer_uefa_champs_league"):
        o = stat(ident, key); null = []
        for _ in range(NPERM if key in ("all", "1") else 0):
            sh = books[:]; RNG.shuffle(sh); null.append(stat(dict(zip(books, sh)), key))
        out[key] = (o, (sum(v >= o for v in null) + 1) / (len(null) + 1) if null else None, null)
    return dict(effect=out["all"][0], p=out["all"][1], null=(mean(out["all"][2]), statistics.pstdev(out["all"][2])), disc=out["0"][0],
                conf=out["1"][0], conf_p=out["1"][1], strata={"EPL": (out["soccer_epl"][0], None), "UCL": (out["soccer_uefa_champs_league"][0], None)},
                adj_p=out["all"][1])
rec("H12", "Linked pairs share last_update timestamps more often", "duplicates / shared artifacts", "S2", "+", artifact(lambda v: v["samelu"]), unit="Δ share")
# ladder: Jaccard of the distinct prices each book uses, per pair (computed here)
SUBSET = {"all": lambda r: True, "0": lambda r: r["half"] == 0, "1": lambda r: r["half"] == 1,
          "soccer_epl": lambda r: r["sport"] == "soccer_epl", "soccer_uefa_champs_league": lambda r: r["sport"] != "soccer_epl"}
for h, sel in SUBSET.items():
    lad = defaultdict(set); ovs = defaultdict(list)
    for r in rows:
        if sel(r): lad[r["bm"]].update(r["vec"]); ovs[r["bm"]].append(r["ov"])
    for k, v in W.items():
        a, b = k.split("|")
        if h in v and lad[a] and lad[b]:
            v[h]["jac"] = len(lad[a] & lad[b]) / len(lad[a] | lad[b])
            v[h]["dov"] = abs(statistics.median(ovs[a]) - statistics.median(ovs[b]))
rec("H13", "Linked pairs use the same price ladder (rounding grid)", "duplicates / shared artifacts", "S2", "+", artifact(lambda v: v.get("jac")), unit="Δ Jaccard")
rec("H14", "Linked pairs charge the same margin", "distributional", "S2", "+", artifact(lambda v: v.get("dov"), sign=-1), unit="−Δ |overround gap|")

# ------------------------------------------------------------------ lead-lag
ser = defaultdict(dict)
for r in rows: ser[(r["eid"], r["region"], r["bm"])][r["t"]] = r["p"][0]
def leadlag(leaders, followers, region):
    units = []
    for (eid, reg, L) in list(ser):
        if reg != region or L not in leaders: continue
        for F in followers:
            if F == L or (eid, reg, F) not in ser: continue
            sl, sf_ = ser[(eid, reg, L)], ser[(eid, reg, F)]
            tt = sorted(set(sl) & set(sf_))
            if len(tt) < 4: continue
            dl = [sl[tt[i + 1]] - sl[tt[i]] for i in range(len(tt) - 1)]; df = [sf_[tt[i + 1]] - sf_[tt[i]] for i in range(len(tt) - 1)]
            a = sum(dl[i] * df[i + 1] - df[i] * dl[i + 1] for i in range(len(dl) - 1)) * 1e4
            units.append(dict(c=eid, v=a, h=half(eid), sport=fx[eid]["sport"]))
    return sf(units)
uk_books = sorted({r["bm"] for r in rows if r["region"] == "uk"}); eu_books = sorted({r["bm"] for r in rows if r["region"] == "eu"})
rec("H15", "Exchanges lead bookmakers' price moves", "lead-lag", "S2", "+", leadlag(set(EXCHANGES), [b for b in uk_books if b not in EXCHANGES], "uk"), unit="asymmetry ×1e4")
rec("H16", "Pinnacle leads the EU books", "lead-lag", "S2", "+", leadlag({"pinnacle"}, [b for b in eu_books if b != "pinnacle"], "eu"), unit="asymmetry ×1e4")

# ------------------------------------------------------------------ quote-level distributional hypotheses
def per_book_coef(fn, keyfn=lambda r: (r["bm"], r["half"], r["sport"])):
    by = defaultdict(list)
    for r in rows: by[keyfn(r)].append(r)
    U = []
    for (bm, h, s), R in by.items():
        if len(R) < 30: continue
        v = fn(R)
        if v == v: U.append(dict(c=bm, v=v, h=h, sport=s))
    return U
rec("H17", "Stale quotes sit further from the market", "conditional dependence", "S2", "+",
    sf(per_book_coef(lambda R: spearman([r["stale"] for r in R], [abs(r["res"][0]) for r in R]))), unit="mean within-book Spearman")
# H18 last_update after taken_at concentrates in some books
def h18():
    allr = [(r["bm"], r["eid"], r["region"], r["lu"] > r["t"]) for r in rows]
    def chi(R):
        tot = Counter(b for b, *_ in R); bad = Counter(b for b, e, g, f in R if f); nb = sum(bad.values()); n = len(R)
        return sum((bad[b] - tot[b] * nb / n) ** 2 / (tot[b] * nb / n) for b in tot if nb) if nb else 0
    def test(R):
        o = chi(R); flags = [x[3] for x in R]; null = []
        for _ in range(299):
            RNG.shuffle(flags); null.append(chi([(a, b, c, f) for (a, b, c, _), f in zip(R, flags)]))
        return o, (sum(v >= o for v in null) + 1) / (len(null) + 1), null
    o, p, nl = test(allr); _, p1, _ = test([x for x in allr if half(x[1]) == 1])
    bad = Counter(x[0] for x in allr if x[3])
    return dict(effect=o, p=p, null=(mean(nl), statistics.pstdev(nl)), disc=chi([x for x in allr if half(x[1]) == 0]),
                conf=chi([x for x in allr if half(x[1]) == 1]), conf_p=p1,
                strata={"uk": (chi([x for x in allr if x[2] == "uk"]), None), "eu": (chi([x for x in allr if x[2] == "eu"]), None)},
                adj_p=p, top=bad.most_common(6))
rec("H18", "Timestamps from the future (last_update > taken_at) cluster in some books", "anomalies that co-locate", "S2", "+", h18(), unit="chi-square")
def within_series(fn, sign=1):
    by = defaultdict(list)
    for r in rows: by[(r["bm"], r["eid"])].append(r)
    U = []
    for (bm, eid), R in by.items():
        if len(R) < 6: continue
        v = fn(R)
        if v == v: U.append(dict(c=(bm, eid), v=v, h=half(eid), sport=fx[eid]["sport"], region=R[0]["region"]))
    return sf(U, sign=sign)
rec("H19", "Margins fall as kick-off approaches", "lagged / time", "S1,S2", "+", within_series(lambda R: spearman([r["ttk"] for r in R], [r["ov"] for r in R])), unit="mean Spearman(ttk, overround)")
def two_group(sel_a, sel_b, value, cluster="bm", strat="region"):
    by = defaultdict(lambda: ([], []))
    for r in rows:
        k = (r[cluster], r["half"], r[strat])
        if sel_a(r): by[k][0].append(value(r))
        elif sel_b(r): by[k][1].append(value(r))
    U = [dict({"sport": "-", strat: k[2]}, c=k[0], v=mean(a) - mean(b), h=k[1]) for k, (a, b) in by.items() if len(a) >= 10 and len(b) >= 10]
    return sf(U, strata=(strat,), adj=strat)
rec("H20", "Margins are higher on Champions League than Premier League matches (same book)", "distributional shift", "S1,S2", "+",
    two_group(lambda r: r["sport"] != "soccer_epl", lambda r: r["sport"] == "soccer_epl", lambda r: r["ov"]), unit="Δ overround")
rec("H21", "Margins are higher on lopsided matches", "rank association", "S2", "+",
    sf(per_book_coef(lambda R: spearman([max(r["p"][0], r["p"][2]) for r in R], [r["ov"] for r in R]))), unit="mean within-book Spearman")
# Margin share against a fair reference (Betfair Exchange normalised probability at the same snapshot). The first
# version measured the share against the book's own normalised probability, which is proportional by construction
# (identically zero): logged in the ledger as a corrected tautology.
BFX = {(r["eid"], r["t"]): r["p"] for r in rows if r["bm"] == "betfair_ex_uk"}
def excess(r):
    f = BFX.get((r["eid"], r["t"]))
    if f is None or r["ov"] <= 0.005 or r["bm"] in EXCHANGES: return float("nan")
    d = 0 if f[0] < f[2] else 2; raw = 1 / r["vec"][d]
    return (raw - f[d]) / r["ov"] - f[d]
rec("H22", "Longshots carry more than their proportional share of the margin (vs exchange prices)", "distributional", "S2", "+",
    sf([u for u in per_book_coef(lambda R: mean([excess(r) for r in R])) if u["v"] == u["v"]]), unit="excess margin share on the underdog")
def h23():
    uk, eu = defaultdict(list), defaultdict(list)
    for r in rows: (uk if r["region"] == "uk" else eu)[(r["eid"], r["t"])].append(r["p"][1])
    ukt = defaultdict(list)
    for (eid, t) in uk: ukt[eid].append(ts(t))
    U = []
    for (eid, t), v in eu.items():
        prior = [x for x in ukt[eid] if 0 <= ts(t) - x <= 6 * 3600]
        if not prior: continue
        tu = max(prior); tk = [k for k in uk if k[0] == eid and ts(k[1]) == tu][0]
        U.append(dict(c=eid, v=statistics.median(uk[tk]) - statistics.median(v), h=half(eid), sport=fx[eid]["sport"]))
    return sf(U)
rec("H23", "UK books price the draw shorter than EU books on the same match", "distributional shift", "S2", "+", h23(), unit="Δ draw probability")
dow = lambda r: r["dow"] >= 5
rec("H24", "Weekend Premier League matches carry a different margin than weekday ones", "distributional shift", "S1,S2", "two-sided",
    two_group(lambda r: r["sport"] == "soccer_epl" and dow(r), lambda r: r["sport"] == "soccer_epl" and not dow(r), lambda r: r["ov"]), unit="Δ overround")
rec("H25", "Margins shifted after the 3-13 November data gap (regime change)", "regime change", "S2", "two-sided",
    two_group(lambda r: r["t"] >= "2026-11-13", lambda r: r["t"] < "2026-11-03", lambda r: r["ov"], strat="sport"), unit="Δ overround")
# exchanges: back-lay spread
lay = {}
for (eid, t, bm, m), q in Q.items():
    if m == "h2h_lay": lay[(eid, t, bm)] = q
spr = []
for (eid, t, bm, m), q in Q.items():
    if m == "h2h" and (eid, t, bm) in lay:
        L = lay[(eid, t, bm)]; spr.append(dict(eid=eid, bm=bm, t=t, sport=fx[eid]["sport"], s=(L["home"] - q["home"]) / q["home"],
                                                ttk=(ts(fx[eid]["commence_time"]) - ts(t)) / 3600))
def h26():
    by = defaultdict(list)
    for s in spr: by[(s["bm"], s["eid"])].append(s)
    U = [dict(c=k, v=spearman([s["ttk"] for s in v], [s["s"] for s in v]), h=half(k[1]), sport=fx[k[1]]["sport"]) for k, v in by.items() if len(v) >= 6]
    return sf([u for u in U if u["v"] == u["v"]])
rec("H26", "Exchange back-lay spreads narrow towards kick-off", "lagged / time", "S2", "+", h26(), unit="mean Spearman(ttk, spread)")
def h27():
    by = defaultdict(lambda: ([], []))
    for s in spr: by[(s["bm"], half(s["eid"]), "x")][0 if s["sport"] != "soccer_epl" else 1].append(s["s"])
    U = [dict(c=(k[0], k[1]), v=mean(a) - mean(b), h=k[1], ex=k[0], sport="-") for k, (a, b) in by.items() if a and b]
    return sf(U, strata=("ex",), adj="h")
rec("H27", "Exchange spreads are wider on Champions League matches", "distributional shift", "S2", "+", h27(), unit="Δ relative spread")

# ------------------------------------------------------------------ fixtures and credits (S1, S3)
def h28():
    lead = [(f["event_id"], (ts(f["commence_time"]) - ts(f["seen_at"])) / 86400, f["sport"], f["commence_time"][:7]) for f in fx.values()]
    def stat(L): a = [x[1] for x in L if x[2] == "soccer_epl"]; b = [x[1] for x in L if x[2] != "soccer_epl"]; return mean(a) - mean(b)
    def test(L):
        o = stat(L); labs = [x[2] for x in L]; null = []
        for _ in range(NPERM):
            RNG.shuffle(labs); null.append(stat([(e, v, s, m) for (e, v, _, m), s in zip(L, labs)]))
        return o, (sum(v >= o for v in null) + 1) / (NPERM + 1), null
    o, p, nl = test(lead); c, cp, _ = test([x for x in lead if half(x[0])])
    # within month (confounder: season calendar)
    ge = 0; o2 = mean([stat([x for x in lead if x[3] == m]) for m in sorted({x[3] for x in lead})])
    months = sorted({x[3] for x in lead})
    for _ in range(NPERM):
        L2 = []
        for m in months:
            sub = [x for x in lead if x[3] == m]; labs = [x[2] for x in sub]; RNG.shuffle(labs)
            L2 += [(e, v, s, mm) for (e, v, _, mm), s in zip(sub, labs)]
        ge += mean([stat([x for x in L2 if x[3] == m]) for m in months]) >= o2
    st = {m: (stat([x for x in lead if x[3] == m]), sum(1 for x in lead if x[3] == m)) for m in months}
    return dict(effect=o, p=p, null=(mean(nl), statistics.pstdev(nl)), disc=stat([x for x in lead if not half(x[0])]), conf=c, conf_p=cp,
                strata=st, adj_p=(ge + 1) / (NPERM + 1))
rec("H28", "Premier League fixtures are discovered earlier than Champions League ones", "distributional", "S1", "+", h28(), unit="Δ days")
cr = T["credits"]["data"]
costs = Counter((c["endpoint"].split(":")[0], c["cost"]) for c in cr)
rec("H29", "Credit cost depends on the endpoint", "co-occurrence", "S3", "+",
    dict(effect=len(costs), p=None, null=(None, None), disc=None, conf=None, conf_p=None, strata={str(k): (v, None) for k, v in costs.items()}, adj_p=None),
    leak=True, leak_note="cost is set by the API's price list per call type: fixed by design, not a data relationship")
def h30():
    spend = Counter(c["day"] for c in cr if c["endpoint"].startswith("odds:"))
    kick = Counter(f["commence_time"][:10] for f in fx.values())
    days = sorted(spend)
    def near(d): return sum(v for k, v in kick.items() if 0 <= (ts(k + "T00:00:00Z") - ts(d + "T00:00:00Z")) / 86400 <= 3)
    x = [near(d) for d in days]; y = [spend[d] for d in days]; o = spearman(x, y)
    null = []
    for _ in range(NPERM): yy = y[:]; RNG.shuffle(yy); null.append(spearman(x, yy))
    return dict(effect=o, p=(sum(v >= o for v in null) + 1) / (NPERM + 1), null=(mean(null), statistics.pstdev(null)), disc=None, conf=None, conf_p=None, strata={}, adj_p=None)
rec("H30", "Credit spending follows the fixture calendar", "lagged", "S1,S3", "+", h30(), leak=True,
    leak_note="the collector's own rule spends credits before kick-offs (pre-kick-off windows): the relationship is the design")
def h31():
    by = defaultdict(list)
    for (eid, t, reg), books in Counter((r["eid"], r["t"], r["region"]) for r in rows).items(): by[(eid, reg)].append(((ts(fx[eid]["commence_time"]) - ts(t)) / 3600, books))
    U = [dict(c=k, v=spearman([a for a, b in v], [b for a, b in v]), h=half(k[0]), sport=fx[k[0]]["sport"]) for k, v in by.items() if len(v) >= 6]
    return sf([u for u in U if u["v"] == u["v"]], sign=-1)
rec("H31", "More bookmakers quote as kick-off approaches", "lagged / missingness", "S2", "+", h31(), unit="−mean Spearman(ttk, books)")

# ------------------------------------------------------------------ results file (S4) joined to S1/S2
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
    if not R: continue
    t0, t1 = R[0]["t"], R[-1]["t"]
    cons = lambda t: [statistics.median(r["p"][i] for r in R if r["t"] == t) for i in range(3)]
    M.append(dict(eid=f["event_id"], e=E0[k], early=cons(t0), late=cons(t1), last={r["bm"]: r["vec"] for r in R if r["t"] == t1}, h=half(f["event_id"])))
res = lambda m: {"H": 0, "D": 1, "A": 2}[m["e"]["FTR"]]
def perm_matches(stat, sign=1, n=NPERM, shuffle_key="result"):
    def test(MM):
        o = sign * stat(MM); null = []
        for _ in range(n):
            outs = [m["e"] for m in MM]; RNG.shuffle(outs)
            null.append(sign * stat([dict(m, e=e) for m, e in zip(MM, outs)]))
        return o, (sum(v >= o for v in null) + 1) / (n + 1), null
    o, p, nl = test(M); d = test([m for m in M if m["h"] == 0]); c = test([m for m in M if m["h"] == 1])
    # confounder: match strength (tercile of the early favourite's probability); shuffle results within tercile
    srt = sorted(M, key=lambda m: max(m["early"])); terc = {m["eid"]: min(2, i * 3 // len(srt)) for i, m in enumerate(srt)}
    ge = 0
    for _ in range(n):
        MM = []
        for tq in range(3):
            sub = [m for m in M if terc[m["eid"]] == tq]; outs = [m["e"] for m in sub]; RNG.shuffle(outs)
            MM += [dict(m, e=e) for m, e in zip(sub, outs)]
        ge += sign * stat(MM) >= o
    def centred(sub):                                     # stratum effect relative to its own shuffle null
        o_ = sign * stat(sub); nn = []
        for _ in range(200):
            outs = [m["e"] for m in sub]; RNG.shuffle(outs); nn.append(sign * stat([dict(m, e=e) for m, e in zip(sub, outs)]))
        return round(o_ - mean(nn), 4)
    st = {f"strength tercile {tq}": (centred([m for m in M if terc[m["eid"]] == tq]), sum(terc[m["eid"]] == tq for m in M)) for tq in range(3)}
    return dict(effect=o, p=p, null=(mean(nl), statistics.pstdev(nl)), disc=d[0], conf=c[0], conf_p=c[1], strata=st, adj_p=(ge + 1) / (n + 1),
                strata_centred=True)
def h32():
    MAP = {"paddypower": "PPC", "skybet": "SKBC", "betfred_uk": "BFDC", "betvictor": "BVC"}
    def stat(mp):
        hit = n = 0
        for m in M:
            for bm, col in mp.items():
                if bm not in m["last"] or not m["e"].get(col + "H"): continue
                v = m["last"][bm]; s = (float(m["e"][col + "H"]), float(m["e"][col + "D"]), float(m["e"][col + "A"]))
                n += 1; hit += all(abs(a - b) <= 0.011 for a, b in zip(v, s))
        return hit / n if n else float("nan")
    o = stat(MAP); null = []
    ks = list(MAP); vs = list(MAP.values())
    import itertools
    for perm in itertools.permutations(vs):
        if list(perm) != vs: null.append(stat(dict(zip(ks, perm))))
    return dict(effect=o, p=(sum(v >= o for v in null) + 1) / (len(null) + 1), null=(mean(null), statistics.pstdev(null)), disc=None, conf=None, conf_p=None, strata={}, adj_p=None)
rec("H32", "football-data's closing columns PP/SKB/BFD/BV are the same books as ours", "join-key verification", "S2,S4", "+", h32(),
    note="identity share of our last pre-kick-off quote vs the file's closing quote; null = all mislabellings of the 4 columns (23)")
brier = lambda MM, key: mean([sum((m[key][i] - (res(m) == i)) ** 2 for i in range(3)) for m in MM])
rec("H33", "The late consensus predicts results better than chance", "association", "S2,S4", "+", perm_matches(lambda MM: brier(MM, "late"), sign=-1), unit="−Brier")
rec("H34", "Expected goals (xG) line up with the pre-match consensus", "rank association", "S2,S4", "+",
    perm_matches(lambda MM: spearman([m["late"][0] - m["late"][2] for m in MM], [float(m["e"]["HxG"]) - float(m["e"]["AxG"]) for m in MM])), unit="Spearman")
rec("H35", "Late price moves predict the result beyond the early price", "conditional dependence", "S2,S4", "+",
    perm_matches(lambda MM: pearson([m["late"][0] - m["early"][0] for m in MM], [(res(m) == 0) - m["early"][0] for m in MM])), unit="Pearson")
# S4 internal (140 matches), holdout = md5 parity of the match key
EM = [dict(e=r, h=int(hashlib.md5("|".join(ekey(r)).encode()).hexdigest(), 16) % 2, month=r["Date"][3:5]) for r in E]
def perm_e(stat, shuf, sign=1):
    def test(MM):
        o = sign * stat(MM); null = []
        for _ in range(NPERM): null.append(sign * stat(shuf(MM)))
        return o, (sum(v >= o for v in null) + 1) / (NPERM + 1), null
    o, p, nl = test(EM); d = test([m for m in EM if m["h"] == 0]); c = test([m for m in EM if m["h"] == 1])
    def centred(sub):
        o_ = sign * stat(sub); nn = [sign * stat(shuf(sub)) for _ in range(200)]; nn = [v for v in nn if v == v]
        return round(o_ - mean(nn), 4) if o_ == o_ else None
    st = {"month " + mo: (centred([m for m in EM if m["month"] == mo]), sum(m["month"] == mo for m in EM)) for mo in sorted({m["month"] for m in EM})}
    # confounder: calendar month; shuffle within month
    months = sorted({m["month"] for m in EM}); ge = 0
    for _ in range(NPERM):
        MM = []
        for mo in months: MM += shuf([m for m in EM if m["month"] == mo])
        ge += sign * stat(MM) >= o
    return dict(effect=o, p=p, null=(mean(nl), statistics.pstdev(nl)), disc=d[0], conf=c[0], conf_p=c[1], strata=st, adj_p=(ge + 1) / (NPERM + 1),
                strata_centred=True)
def shuf_field(f):
    def s(MM):
        v = [m["e"][f] for m in MM]; RNG.shuffle(v); return [dict(m, e=dict(m["e"], **{f: x})) for m, x in zip(MM, v)]
    return s
imp = lambda e, c: 1 / float(e[c])
rec("H36", "Shots on target line up with the closing odds", "rank association", "S4", "+",
    perm_e(lambda MM: spearman([imp(m["e"], "AvgCH") - imp(m["e"], "AvgCA") for m in MM], [float(m["e"]["HST"]) - float(m["e"]["AST"]) for m in MM]), shuf_field("HST")), unit="Spearman")
def between(MM, val, minn=3):
    by = defaultdict(list)
    for m in MM: by[m["e"]["Referee"]].append(val(m["e"]))
    g = [v for v in by.values() if len(v) >= minn]; allv = [x for v in g for x in v]
    if len(g) < 2: return float("nan")
    mu = mean(allv); tot = sum((x - mu) ** 2 for x in allv)
    return sum(len(v) * (mean(v) - mu) ** 2 for v in g) / tot if tot else float("nan")
cards = lambda e: float(e["HY"]) + float(e["AY"]) + 2 * (float(e["HR"]) + float(e["AR"]))
rec("H37", "Referees differ in how many cards they show", "distributional / group", "S4", "+", perm_e(lambda MM: between(MM, cards), shuf_field("Referee")), unit="η² (between-referee share)")
rec("H38", "Referees differ in home-win rates", "distributional / group", "S4", "+", perm_e(lambda MM: between(MM, lambda e: e["FTR"] == "H"), shuf_field("Referee")), unit="η²")
rec("H39", "The half-time leader wins", "association", "S4", "+",
    perm_e(lambda MM: mean([m["e"]["FTR"] == m["e"]["HTR"] for m in MM if m["e"]["HTR"] != "D"]), shuf_field("FTR")),
    leak=True, leak_note="full-time goals include the half-time goals: the result is partly the half-time score itself")
def h40():
    cols = ["B365C", "BFDC", "BVC", "BWC", "PPC", "SKBC"]
    def ident(a, b, MM): return mean([all(m["e"][a + x] == m["e"][b + x] for x in "HDA") for m in MM])
    pairs = [(a, b) for i, a in enumerate(cols) for b in cols[i + 1:]]
    o = ident("PPC", "SKBC", EM); others = [ident(a, b, EM) for a, b in pairs if (a, b) != ("PPC", "SKBC")]
    p = (sum(v >= o for v in others) + 1) / (len(others) + 1)
    c = ident("PPC", "SKBC", [m for m in EM if m["h"]]); co = [ident(a, b, [m for m in EM if m["h"]]) for a, b in pairs if (a, b) != ("PPC", "SKBC")]
    return dict(effect=o, p=p, null=(mean(others), statistics.pstdev(others)), disc=ident("PPC", "SKBC", [m for m in EM if not m["h"]]), conf=c,
                conf_p=(sum(v >= c for v in co) + 1) / (len(co) + 1), strata={}, adj_p=None, all_pairs={f"{a}|{b}": ident(a, b, EM) for a, b in pairs})
rec("H40", "Paddy Power and Sky Bet (both Flutter) post identical closing odds in football-data's file", "duplicates", "S4", "+", h40(),
    note="null = identity share of the other 14 book pairs in the file (rank test; smallest possible p = 1/15)")
rec("H41", "Our late consensus equals football-data's closing average", "association", "S2,S4", "+",
    perm_matches(lambda MM: spearman([m["late"][0] for m in MM], [imp(m["e"], "AvgCH") / (imp(m["e"], "AvgCH") + imp(m["e"], "AvgCD") + imp(m["e"], "AvgCA")) for m in MM])),
    leak=True, leak_note="both are the same market's price for the same match, minutes apart: a measurement of one quantity twice")
BIG6 = {"Arsenal", "Chelsea", "Liverpool", "Manchester City", "Manchester United", "Tottenham Hotspur"}
def h42():
    ref = {(r["eid"], r["t"]): r["p"] for r in rows if r["bm"] == "betfair_ex_uk"}
    U = []
    for r in rows:
        if r["sport"] != "soccer_epl" or r["bm"] in EXCHANGES or (r["eid"], r["t"]) not in ref: continue
        f = fx[r["eid"]]; x = ref[(r["eid"], r["t"])]
        for i, side in ((0, "home"), (2, "away")):
            U.append((r["bm"], r["half"], f[side] in BIG6, r["p"][i] - x[i], r["region"], side))
    by = defaultdict(lambda: ([], []))
    for bm, h, big, v, reg, side in U: by[(bm, h, side)][0 if big else 1].append(v)
    return sf([dict(c=k[0], v=mean(a) - mean(b), h=k[1], sport="EPL", side=k[2]) for k, (a, b) in by.items() if len(a) >= 10 and len(b) >= 10],
              strata=("side",), adj="side")
rec("H42", "Bookmakers shade popular (big-six) teams relative to the exchange", "conditional / subgroup", "S1,S2", "+", h42(), unit="Δ probability vs Betfair Exchange")
save("h_round1.json", H)
