"""Round 7 (H107-H113): rejected items retested under a new granularity or transform (no reversed directions: a
direction chosen after seeing both halves could not be held out). Writes out/h_round7.json."""
import os, math
D_ = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(D_, "04_hypotheses.py")).read()
exec(SRC.split('rec("H01"')[0])
exec(SRC[SRC.index("def per_book_coef"):SRC.index('rec("H17"')])
ROUND = 7; RNG.seed(10707)
from lib import ranks

def group_key(member, region, main):
    """group_test with a different main granularity: the effect, null and holdout are all read from one window."""
    allp = [d for d in PL if d["ra"] == region and d["rb"] == region]
    nodes = lambda d: ((d["a"], d["ra"]), (d["b"], d["rb"]))
    N = sorted({x for d in allp for x in nodes(d)}); S = {x for x in N if member(*x)}
    def stat(S_, key):
        ins = [d[key] for d in allp if nodes(d)[0] in S_ and nodes(d)[1] in S_ and d[key] is not None]
        out = [d[key] for d in allp if not (nodes(d)[0] in S_ and nodes(d)[1] in S_) and d[key] is not None]
        return mean(ins) - mean(out)
    def test(key):
        o = stat(S, key); null = [stat(set(RNG.sample(N, len(S))), key) for _ in range(NPERM)]; null = [v for v in null if v == v]
        return o, (sum(v >= o for v in null) + 1) / (len(null) + 1), null
    o, p, nl = test(main)
    # holdout for a window: confirmation = the other window's half-1 correlation is not stored per window, so use r_h1 as the
    # confirmation set and require the window effect to hold in it too
    c, cp, _ = test("r_h1"); a, ap, _ = test("r_adj")
    return dict(effect=o, p=p, null=(mean(nl), statistics.pstdev(nl)), disc=stat(S, "r_h0"), conf=c, conf_p=cp, adj_p=ap,
                strata={"sport=EPL": (stat(S, "r_epl"), None), "sport=UCL": (stat(S, "r_uef"), None)})
rec("H107", "Flutter sportsbooks cluster in the last 24 h before kick-off (H06 at finer granularity)", "graph", "S2", "+",
    group_key(lambda b, r: b in ("paddypower", "betfair_sb_uk", "skybet"), "uk", "r_late"), unit="Δ mean r (late window)")
rec("H108", "US-facing offshore books cluster in the last 24 h (H09 at finer granularity)", "graph", "S2", "+",
    group_key(lambda b, r: b in OFFSHORE_US, "eu", "r_late"), unit="Δ mean r (late window)")
key = defaultdict(dict)
for r in rows: key[(r["eid"], r["t"], r["region"])][r["bm"]] = r
def pair_draw(a, b, region):
    obs = [(eid, B[a]["half"], B[a]["sport"], B[a]["z"][1], B[b]["z"][1], B[a]["za"][1], B[b]["za"][1]) for (eid, t, reg), B in key.items()
           if reg == region and a in B and b in B]
    def t(O, i=3):
        r = pearson([o[i] for o in O], [o[i + 1] for o in O]); ev = defaultdict(float)
        for o in O: ev[o[0]] += o[i] * o[i + 1]
        s = list(ev.values()); T0 = sum(s); ge = sum(1 for _ in range(NPERM) if sum(v if RNG.random() < .5 else -v for v in s) >= T0)
        return r, (ge + 1) / (NPERM + 1)
    r, p = t(obs); r1, p1 = t([o for o in obs if o[1] == 1]); r0, _ = t([o for o in obs if o[1] == 0]); _, pa = t(obs, 5)
    return dict(effect=r, p=p, null=(0.0, None), disc=r0, conf=r1, conf_p=p1, adj_p=pa,
                strata={"EPL": (t([o for o in obs if o[2] == "soccer_epl"])[0], None), "UCL": (t([o for o in obs if o[2] != "soccer_epl"])[0], None)})
rec("H109", "Betclic and Tipico share deviations on the draw price (H58 at finer granularity)", "granularity", "S2", "+", pair_draw("betclic_fr", "tipico_de", "eu"), unit="r (draw)")
def auc(a, b):
    rk = ranks(a + b); return (sum(rk[:len(a)]) - len(a) * (len(a) + 1) / 2) / (len(a) * len(b)) - 0.5
def h110():
    by = defaultdict(lambda: ([], []))
    for r in rows: by[(r["bm"], r["half"], r["region"])][0 if r["sport"] != "soccer_epl" else 1].append(r["ov"])
    return sf([dict(c=k[0], v=auc(a, b), h=k[1], region=k[2], sport="-") for k, (a, b) in by.items() if len(a) >= 10 and len(b) >= 10],
              strata=("region",), adj="region")
rec("H110", "Champions League margins are higher, on ranks (H20 transformed)", "distributional (rank)", "S1,S2", "+", h110(), unit="AUC − 0.5")
lay = {}
for (eid, t, bm, m), q in Q.items():
    if m == "h2h_lay": lay[(eid, t, bm)] = q
def h111():
    by = defaultdict(lambda: ([], []))
    for (eid, t, bm, m), q in Q.items():
        if m == "h2h" and (eid, t, bm) in lay:
            s = (lay[(eid, t, bm)]["home"] - q["home"]) / q["home"]
            by[(bm, half(eid), "x")][0 if fx[eid]["sport"] != "soccer_epl" else 1].append(s)
    return sf([dict(c=(k[0], k[1]), v=auc(a, b), h=k[1], ex=k[0], sport="-") for k, (a, b) in by.items() if len(a) >= 10 and len(b) >= 10],
              strata=("ex",), adj="h")
rec("H111", "Exchange spreads are wider on Champions League matches, on ranks (H27 transformed)", "distributional (rank)", "S1,S2", "+", h111(), unit="AUC − 0.5")
rec("H112", "Quotes staler than the book's median sit further from the market (H17 with a derived binary feature)", "conditional (derived)", "S2", "+",
    sf([u for u in per_book_coef(lambda R: (lambda m: mean([abs(r["z"][0]) for r in R if r["stale"] > m]) - mean([abs(r["z"][0]) for r in R if r["stale"] <= m]))(
        statistics.median(r["stale"] for r in R))) if u["v"] == u["v"]]), unit="Δ |z|",
    note="staleness never exceeds 15 min (last_update is the provider's fetch time), so the split is at each book's median")
def h113():
    by = defaultdict(list)
    for r in rows: by[(r["bm"], r["half"], r["sport"])].append(r)
    U = []
    for (bm, h, s), R in by.items():
        if len(R) < 30: continue
        lo = lambda p: math.log(p / (1 - p))
        U.append(dict(c=bm, v=spearman([abs(lo(r["p"][0]) - lo(r["p"][2])) for r in R], [r["ov"] for r in R]), h=h, sport=s))
    return sf([u for u in U if u["v"] == u["v"]])
rec("H113", "Margins are higher on lopsided matches, on the log-odds gap (H21 transformed)", "rank association (log-odds)", "S2", "+", h113(), unit="mean Spearman")
save("h_round7.json", H)
