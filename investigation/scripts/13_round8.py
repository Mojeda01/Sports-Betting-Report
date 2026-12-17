"""Round 8 (H114-H120): remaining rejected items retested under new granularity, rank transforms or derived features.
Writes out/h_round8.json."""
import os, math
D_ = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(D_, "04_hypotheses.py")).read(); S8 = open(os.path.join(D_, "08_round4.py")).read(); S9 = open(os.path.join(D_, "09_round5.py")).read()
S7 = open(os.path.join(D_, "07_round3.py")).read()
exec(SRC.split('rec("H01"')[0])
exec(SRC[SRC.index("def per_book_coef"):SRC.index('rec("H17"')])
exec(S9[S9.index("def perm_xy"):S9.index("F = list(fx.values())")])
exec(S8[S8.index("# results file"):S8.index('rec("H78"')])
exec(S8[S8.index("EM = [dict"):S8.index("def between")])
ROUND = 8; RNG.seed(11808)
from lib import ranks
exec(S7[S7.index("key = defaultdict(dict)"):S7.index('rec("H63"')])          # partial-correlation helpers

def h114():
    uk, eu = defaultdict(list), defaultdict(list)
    for r in rows:
        if r["ttk"] < 24: (uk if r["region"] == "uk" else eu)[(r["eid"], r["t"])].append(r["p"][0])
    ukt = defaultdict(list)
    for (eid, t) in uk: ukt[eid].append((ts(t), t))
    U = []
    for (eid, t), v in eu.items():
        prior = [x for x in ukt[eid] if 0 <= ts(t) - x[0] <= 6 * 3600]
        if prior: U.append(dict(c=eid, v=statistics.median(uk[(eid, max(prior)[1])]) - statistics.median(v), h=half(eid), sport=fx[eid]["sport"]))
    return sf(U)
rec("H114", "UK books price the home side shorter than EU books in the last 24 h (H77 at finer granularity)", "distributional shift", "S2", "+", h114(), unit="Δ home probability")
hour = lambda t: int(t[11:13])
def h115():
    by = defaultdict(lambda: ([], []))
    for r in rows: by[(r["bm"], r["half"], r["sport"])][0 if hour(fx[r["eid"]]["commence_time"]) >= 18 else 1].append(r["ov"])
    return sf([dict(c=k[0], v=mean(b) - mean(a), h=k[1], sport=k[2]) for k, (a, b) in by.items() if len(a) >= 10 and len(b) >= 10])
rec("H115", "Evening kick-offs (18:00 UTC or later) carry lower margins (H83 with a derived binary)", "distributional (derived)", "S1,S2", "+", h115(), unit="Δ overround (day − evening)",
    note="if confirmed, a refinement of H91 (same relationship), not a new connection")
def kruskal(MM, val, minn=3):
    by = defaultdict(list)
    for m in MM: by[m["e"]["Referee"]].append(val(m["e"]))
    g = [v for v in by.values() if len(v) >= minn]; allv = [x for v in g for x in v]
    if len(g) < 2: return float("nan")
    rk = ranks(allv); i = 0; Hs = 0; N = len(allv)
    for v in g:
        rr = rk[i:i + len(v)]; i += len(v); Hs += len(v) * (mean(rr) - (N + 1) / 2) ** 2
    return 12 / (N * (N + 1)) * Hs
rec("H116", "Referees differ in fouls given, on ranks (H79 transformed)", "distributional (rank)", "S4", "+",
    perm_s4(lambda MM: kruskal(MM, lambda e: float(e["HF"]) + float(e["AF"])), "Referee"), unit="Kruskal H")
F = sorted(fx.values(), key=lambda f: f["commence_time"])
def h117():
    U = []
    for s in ("soccer_epl", "soccer_uefa_champs_league"):
        for h in (0, 1):
            sub = [f for f in F if f["sport"] == s and half(f["event_id"]) == h]
            U.append(dict(c=(s, h), v=spearman([ts(f["commence_time"]) for f in sub], [(ts(f["commence_time"]) - ts(f["seen_at"])) / 86400 for f in sub]), h=h, sport=s))
    return sf(U, adj=None)
r117 = h117()
rec("H117", "Discovery lead time drifts through the season within each competition (H101 stratified)", "lead-lag / trend", "S1", "two-sided", r117, unit="mean Spearman",
    note="only 4 clusters (competition x half): the sign-flip null has 16 states, so p cannot fall below 1/16")
def h118():
    cols = ["B365C", "BFDC", "BVC", "BWC", "PPC", "SKBC"]
    def close(a, b, MM):
        MM = [m for m in MM if all(m["e"][c + x] for c in (a, b) for x in "HDA")]       # rows with blanks are skipped
        return mean([all(abs(float(m["e"][a + x]) - float(m["e"][b + x])) / float(m["e"][b + x]) <= 0.03 for x in "HDA") for m in MM])
    pairs = [(a, b) for i, a in enumerate(cols) for b in cols[i + 1:]]
    o = close("PPC", "SKBC", EM); others = [close(a, b, EM) for a, b in pairs if (a, b) != ("PPC", "SKBC")]
    sub = [m for m in EM if m["h"]]; c = close("PPC", "SKBC", sub); co = [close(a, b, sub) for a, b in pairs if (a, b) != ("PPC", "SKBC")]
    return dict(effect=o, p=(sum(v >= o for v in others) + 1) / (len(others) + 1), null=(mean(others), statistics.pstdev(others)),
                disc=close("PPC", "SKBC", [m for m in EM if not m["h"]]), conf=c, conf_p=(sum(v >= c for v in co) + 1) / (len(co) + 1), adj_p=None, strata={})
rec("H118", "Paddy Power and Sky Bet closing odds agree within 3% (H40 with a tolerance)", "duplicates (tolerance)", "S4", "+", h118(), unit="share within 3%")
def partial_rec(a, b, c, region):
    r, p, r0, r1, p1, st, obs = partial(a, b, c, region); ra, pa, *_ = partial(a, b, c, region, field="za")
    return dict(effect=r, p=p, null=(0.0, None), disc=r0, conf=r1, conf_p=p1, adj_p=pa, strata=st)
rec("H119", "1xBet is linked to William Hill beyond what Marathonbet explains (bridge test, H63 restated)", "conditional dependence (bridge)", "S2", "+",
    partial_rec("onexbet", "williamhill", "marathonbet", "eu"), unit="partial r", note="if confirmed, a refinement of H45, not a new connection")
def h120():
    cr = sorted((ts(c["ts"]), c["remaining"], c["endpoint"]) for c in T["credits"]["data"] if c["endpoint"].startswith("odds:") and c["remaining"] is not None)
    snap = Counter((r["eid"], r["t"], r["region"]) for r in rows)
    order = defaultdict(list)
    for (eid, t, reg), nb in snap.items(): order[(eid, reg)].append((t, nb))
    pts = defaultdict(list)
    for (eid, reg), v in order.items():
        v.sort()
        for (t0, n0), (t1, n1) in zip(v, v[1:]):
            prev = [c for c in cr if 0 <= ts(t0) - c[0] <= 120 and c[2].endswith(reg)]
            if prev: pts[(reg, fx[eid]["sport"])].append((prev[-1][1], n1 - n0, half(eid)))
    U = []
    for (reg, s), v in pts.items():
        for h in (0, 1):
            sub = [x for x in v if x[2] == h]
            if len(sub) >= 30: U.append(dict(c=(reg, s), v=spearman([x[0] for x in sub], [x[1] for x in sub]), h=h, sport=s, region=reg))
    return sf([u for u in U if u["v"] == u["v"]], strata=("region", "sport"), adj="region")
rec("H120", "Remaining credits predict the change in bookmakers at the next snapshot (H62 lagged)", "lagged (S3->S2)", "S2,S3", "+", h120(), unit="mean Spearman")
save("h_round8.json", H)
