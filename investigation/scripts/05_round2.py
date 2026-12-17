"""Round 2 (H43-H60): (a) links found by the pair search, selected on the DISCOVERY half only (half 0: r >= 0.5,
p < 0.05, not publicly linked) and grouped into hypotheses; (b) rejected round-1 items retested under a new transform
or granularity; (c) inverted questions (what should correlate but might not). Same record format and gates.
Writes out/h_round2.json and out/round2_selection.json."""
import os
SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "04_hypotheses.py")).read()
exec(SRC.split('rec("H01"')[0])                                          # data, helpers, pair and group tests
seg = SRC[SRC.index("# ------------------------------------------------------------------ lead-lag"):SRC.index('rec("H15"')]
exec(seg)                                                                  # ser, leadlag, uk_books, eu_books
ROUND = 2; RNG.seed(4302)

# ------------------------------------------------------------------ (a) selection on the discovery half only
sel = sorted([d for d in PL if d["r_h0"] is not None and d["r_h0"] >= 0.5 and d["p_h0"] is not None and d["p_h0"] < 0.05
              and not linked(d["a"], d["ra"], d["b"], d["rb"])], key=lambda d: -d["r_h0"])
save("round2_selection.json", [dict(a=d["a"], ra=d["ra"], b=d["b"], rb=d["rb"], r_h0=d["r_h0"]) for d in sel])
print(len(sel), "candidate links from the discovery half")

def substitution(focus, partners, n=NPERM):
    """Mean r between the focus node(s) and partner nodes, minus the focus node's mean r with every other node.
    Null: the same statistic with the focus replaced by random nodes of the same region (excluding partners)."""
    def r_of(x, y, key):
        for d in PL:
            if {(d["a"], d["ra"]), (d["b"], d["rb"])} == {x, y}: return d[key]
        return None
    nodes = sorted({(d["a"], d["ra"]) for d in PL} | {(d["b"], d["rb"]) for d in PL})
    def stat(F, key):
        ins = [r_of(f, p, key) for f in F for p in partners if f != p]; ins = [v for v in ins if v is not None]
        out = [r_of(f, o, key) for f in F for o in nodes if o not in partners and o not in F]; out = [v for v in out if v is not None]
        return mean(ins) - mean(out) if ins and out else float("nan")
    regions = {f[1] for f in focus}
    pool = [x for x in nodes if x[1] in regions and x not in partners and x not in focus]
    res = {}
    for key in ("r", "r_h0", "r_h1", "r_adj", "r_epl", "r_uef", "r_late", "r_early"):
        o = stat(focus, key); null = []
        if key in ("r", "r_h1", "r_adj"):
            for _ in range(n // 3):
                v = stat(RNG.sample(pool, len(focus)), key)
                if v == v: null.append(v)
        res[key] = (o, (sum(v >= o for v in null) + 1) / (len(null) + 1) if null else None, null)
    return dict(effect=res["r"][0], p=res["r"][1], null=(mean(res["r"][2]), statistics.pstdev(res["r"][2])), disc=res["r_h0"][0],
                conf=res["r_h1"][0], conf_p=res["r_h1"][1], adj_p=res["r_adj"][1],
                strata={"sport=EPL": (res["r_epl"][0], None), "sport=UCL": (res["r_uef"][0], None),
                        "ttk<24h": (res["r_late"][0], None), "ttk>=24h": (res["r_early"][0], None)})
KAMBI_CLUSTER = [("grosvenor", "uk"), ("livescorebet", "uk"), ("virginbet", "uk"), ("unibet_nl", "eu"), ("unibet_se", "eu"), ("leovegas_se", "eu")]
rec("H43", "PMU (France) prices with the Kambi cluster", "graph / bridge", "S2", "+", substitution([("pmu_fr", "eu")], KAMBI_CLUSTER), unit="Δ mean r")
rec("H44", "Marathonbet and 1xBet share a price source", "co-occurrence", "S2", "+", pairres("marathonbet@eu|onexbet@eu"), unit="r")
EVOKE = [("williamhill", "uk"), ("sport888", "uk"), ("williamhill", "eu"), ("sport888", "eu")]
rec("H45", "Marathonbet and 1xBet track evoke's (William Hill, 888) deviations", "graph / bridge", "S2", "+",
    substitution([("onexbet", "eu"), ("marathonbet", "eu")], EVOKE), unit="Δ mean r")
rec("H46", "Codere (Italy) and MyBookie share a price source", "co-occurrence", "S2", "+", pairres("codere_it@eu|mybookieag@eu"), unit="r")
rec("H47", "Everygame copies Pinnacle", "co-occurrence", "S2", "+", pairres("everygame@eu|pinnacle@eu"), unit="r")
rec("H48", "BetAnySports and BetOnline share a feed", "co-occurrence", "S2", "+", pairres("betanysports@eu|betonlineag@eu"), unit="r")
rec("H49", "Unibet (NL, SE) and LeoVegas Sweden belong to the UK Kambi cluster", "graph (cross-region)", "S2", "+",
    substitution([("unibet_nl", "eu"), ("unibet_se", "eu"), ("leovegas_se", "eu")], [("grosvenor", "uk"), ("livescorebet", "uk"), ("virginbet", "uk")]),
    unit="Δ mean r")
rec("H50", "Pinnacle's moves lead Everygame's", "lead-lag", "S2", "+", leadlag({"pinnacle"}, ["everygame"], "eu"), unit="asymmetry ×1e4")

# ------------------------------------------------------------------ (b) transforms of rejected round-1 items
def leadlag_sign(leaders, followers, region):                     # rank transform: direction of each move only
    units = []
    sg = lambda x: (x > 0) - (x < 0)
    for (eid, reg, L) in list(ser):
        if reg != region or L not in leaders: continue
        for F in followers:
            if F == L or (eid, reg, F) not in ser: continue
            sl, sf_ = ser[(eid, reg, L)], ser[(eid, reg, F)]; tt = sorted(set(sl) & set(sf_))
            if len(tt) < 4: continue
            dl = [sg(sl[tt[i + 1]] - sl[tt[i]]) for i in range(len(tt) - 1)]; df = [sg(sf_[tt[i + 1]] - sf_[tt[i]]) for i in range(len(tt) - 1)]
            units.append(dict(c=eid, v=sum(dl[i] * df[i + 1] - df[i] * dl[i + 1] for i in range(len(dl) - 1)), h=half(eid), sport=fx[eid]["sport"]))
    return sf(units)
rec("H51", "Exchanges lead bookmakers (direction of moves only; H15 transformed)", "lead-lag (rank)", "S2", "+",
    leadlag_sign(set(EXCHANGES), [b for b in uk_books if b not in EXCHANGES], "uk"), unit="sign asymmetry")
W = PW["within"]
def identity_group(members, region, n=NPERM):           # duplicates lens instead of residual correlation
    items = [(k.split("|")[0], k.split("|")[1], v) for k, v in W.items() if v["region"] == region]
    books = sorted({x for a, b, v in items for x in (a, b)})
    def stat(S, key):
        A = [v[key]["same"] for a, b, v in items if a in S and b in S and key in v]; B = [v[key]["same"] for a, b, v in items if not (a in S and b in S) and key in v]
        return mean(A) - mean(B)
    res = {}
    for key in ("all", "0", "1", "soccer_epl", "soccer_uefa_champs_league"):
        o = stat(set(members), key); null = [stat(set(RNG.sample(books, len(members))), key) for _ in range(n if key in ("all", "1") else 0)]
        res[key] = (o, (sum(v >= o for v in null) + 1) / (len(null) + 1) if null else None, null)
    # confounder (competition): sport-balanced statistic, same random sets in both sports
    bal = lambda S: mean([stat(S, "soccer_epl"), stat(S, "soccer_uefa_champs_league")])
    ob = bal(set(members)); nb = [bal(set(RNG.sample(books, len(members)))) for _ in range(n)]
    return dict(effect=res["all"][0], p=res["all"][1], null=(mean(res["all"][2]), statistics.pstdev(res["all"][2])), disc=res["0"][0], conf=res["1"][0],
                conf_p=res["1"][1], adj_p=(sum(v >= ob for v in nb) + 1) / (n + 1), strata={"EPL": (res["soccer_epl"][0], None), "UCL": (res["soccer_uefa_champs_league"][0], None)})
r52 = identity_group(["paddypower", "betfair_sb_uk", "skybet"], "uk")
rec("H52", "Flutter sportsbooks post identical prices (H06 retested on exact duplicates)", "duplicates", "S2", "+", r52, unit="Δ identical share")
rec("H53", "evoke's books cluster across both regions (H07 at finer granularity)", "graph (cross-region)", "S2", "+",
    group_test(lambda b, r: b in OWNER["evoke"]), unit="Δ mean r")
rec("H54", "US-facing offshore books cluster around Pinnacle (H09 revisited)", "graph", "S2", "+",
    group_test(lambda b, r: r == "eu" and (b in OFFSHORE_US or b == "pinnacle"), "eu"), unit="Δ mean r")
E = e0()
import hashlib
EM = [dict(e=r, h=int(hashlib.md5((r["Date"] + r["HomeTeam"] + r["AwayTeam"]).encode()).hexdigest(), 16) % 2, month=r["Date"][3:5]) for r in E]
def kruskal(MM, val, minn=3):
    by = defaultdict(list)
    for m in MM: by[m["e"]["Referee"]].append(val(m["e"]))
    g = [v for v in by.values() if len(v) >= minn]; allv = [x for v in g for x in v]
    if len(g) < 2: return float("nan")
    rk = ranks(allv); i = 0; Hs = 0; N = len(allv)
    for v in g:
        rr = rk[i:i + len(v)]; i += len(v); Hs += len(v) * (mean(rr) - (N + 1) / 2) ** 2
    return 12 / (N * (N + 1)) * Hs
from lib import ranks
def perm_e2(stat):
    def shuf(MM):
        v = [m["e"]["Referee"] for m in MM]; RNG.shuffle(v); return [dict(m, e=dict(m["e"], Referee=x)) for m, x in zip(MM, v)]
    def test(MM):
        o = stat(MM); null = [stat(shuf(MM)) for _ in range(NPERM)]; null = [v for v in null if v == v]
        return o, (sum(v >= o for v in null) + 1) / (len(null) + 1), null
    o, p, nl = test(EM); d = test([m for m in EM if m["h"] == 0]); c = test([m for m in EM if m["h"] == 1])
    months = sorted({m["month"] for m in EM}); ge = 0
    for _ in range(NPERM):
        MM = []
        for mo in months: MM += shuf([m for m in EM if m["month"] == mo])
        ge += stat(MM) >= o
    return dict(effect=o, p=p, null=(mean(nl), statistics.pstdev(nl)), disc=d[0], conf=c[0], conf_p=c[1], adj_p=(ge + 1) / (NPERM + 1), strata={})
cards = lambda e: float(e["HY"]) + float(e["AY"]) + 2 * (float(e["HR"]) + float(e["AR"]))
rec("H55", "Referees differ in cards shown (rank test; H37 transformed)", "distributional (rank)", "S4", "+", perm_e2(lambda MM: kruskal(MM, cards)), unit="Kruskal H")
BIG6 = {"Arsenal", "Chelsea", "Liverpool", "Manchester City", "Manchester United", "Tottenham Hotspur"}
def h56():
    ex = defaultdict(list)
    for r in rows:
        if r["bm"] in ("betfair_ex_uk", "smarkets", "matchbook"): ex[(r["eid"], r["t"])].append(r["p"])
    ref = {k: [statistics.median(p[i] for p in v) for i in range(3)] for k, v in ex.items() if len(v) >= 2}
    by = defaultdict(lambda: ([], []))
    for r in rows:
        if r["sport"] != "soccer_epl" or r["bm"] in EXCHANGES or (r["eid"], r["t"]) not in ref: continue
        f = fx[r["eid"]]; x = ref[(r["eid"], r["t"])]
        for i, side in ((0, "home"), (2, "away")): by[(r["bm"], r["half"], side)][0 if f[side] in BIG6 else 1].append(r["p"][i] - x[i])
    return sf([dict(c=k[0], v=mean(a) - mean(b), h=k[1], sport="EPL", side=k[2]) for k, (a, b) in by.items() if len(a) >= 10 and len(b) >= 10],
              strata=("side",), adj="side")
rec("H56", "Bookmakers shade big-six teams relative to the exchanges' median (H42 revisited)", "conditional / subgroup", "S1,S2", "+", h56(), unit="Δ probability")

# ------------------------------------------------------------------ (c) inverted questions
rec("H57", "Flutter's exchange and Flutter's sportsbook share deviations (same owner)", "inversion", "S2", "+", pairres("betfair_ex_uk@uk|betfair_sb_uk@uk"), unit="r")
rec("H58", "Betclic and Tipico (both Banijay since 2026) share deviations", "inversion", "S2", "+", pairres("betclic_fr@eu|tipico_de@eu"), unit="r")
rec("H59", "Winamax's German and French books share deviations", "inversion", "S2", "+", pairres("winamax_de@eu|winamax_fr@eu"), unit="r")
def h60():
    U = []
    for d in PL:
        if linked(d["a"], d["ra"], d["b"], d["rb"]) and d["r_late"] is not None and d["r_early"] is not None:
            U.append(dict(c=(d["a"], d["b"]), v=d["r_late"] - d["r_early"], h=0, sport="-"))
    out = sf(U, strata=(), adj=None)
    out["conf"], out["conf_p"] = None, None
    return out
rec("H60", "Linked books move closer together near kick-off", "granularity (time)", "S2", "+", h60(), unit="Δ r (late − early)",
    note="pair-level effects have no event split; holdout not available")
save("h_round2.json", H)
