"""Round 3 (H61-H74): lenses not yet used (missingness co-location, mutual information, partial correlation for bridges,
coarser lags, S3->S2 lag, regime stability) and further transforms of rejected items. Writes out/h_round3.json."""
import os, math
SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "04_hypotheses.py")).read()
exec(SRC.split('rec("H01"')[0])
exec(SRC[SRC.index("# ------------------------------------------------------------------ lead-lag"):SRC.index('rec("H15"')])
exec(SRC[SRC.index("def per_book_coef"):SRC.index('rec("H17"')])
ROUND = 3; RNG.seed(6103)
from lib import mutual_info, ranks
W = PW["within"]

# H61 mutual information: margin vs size of the deviation (non-linear dependence), per book against its own shuffle null
def h61():
    U = []
    by = defaultdict(list)
    for r in rows: by[(r["bm"], r["half"], r["sport"])].append(r)
    for (bm, h, s), R in by.items():
        if len(R) < 60: continue
        x = [r["ov"] for r in R]; y = [abs(r["res"][0]) for r in R]; o = mutual_info(x, y)
        nn = []
        for _ in range(20): yy = y[:]; RNG.shuffle(yy); nn.append(mutual_info(x, yy))
        U.append(dict(c=bm, v=o - mean(nn), h=h, sport=s))
    return sf(U)
rec("H61", "A book's margin and the size of its deviation from the market are dependent (mutual information)", "mutual information", "S2", "+", h61(), unit="MI excess (nats)")

# H62 S3 -> S2: remaining credits before a snapshot vs the number of books it returned
def h62():
    cr = sorted((ts(c["ts"]), c["remaining"], c["endpoint"]) for c in T["credits"]["data"] if c["endpoint"].startswith("odds:") and c["remaining"] is not None)
    snap = Counter((r["eid"], r["t"], r["region"]) for r in rows)
    pts = defaultdict(list)
    for (eid, t, reg), nb in snap.items():
        tt = ts(t); prev = [c for c in cr if 0 <= tt - c[0] <= 120 and c[2].endswith(reg)]
        if prev: pts[(reg, fx[eid]["sport"])].append((prev[-1][1], nb, half(eid)))
    U = []
    for (reg, s), v in pts.items():
        for h in (0, 1):
            sub = [x for x in v if x[2] == h]
            if len(sub) >= 30: U.append(dict(c=(reg, s), v=spearman([x[0] for x in sub], [x[1] for x in sub]), h=h, sport=s, region=reg))
    return sf(U, strata=("region", "sport"), adj="region")
rec("H62", "Fewer remaining API credits go with fewer bookmakers per snapshot", "lagged (S3->S2)", "S2,S3", "+", h62(), unit="mean Spearman")

# partial correlation: is a link direct, or carried by a third book?
key = defaultdict(dict)
for r in rows: key[(r["eid"], r["t"], r["region"])][r["bm"]] = r
def partial(a, b, c, region, field="z"):
    obs = []
    for (eid, t, reg), B in key.items():
        if reg == region and a in B and b in B and c in B:
            for j in (0, 1): obs.append((eid, B[a]["half"], B[a]["sport"], B[a][field][j], B[b][field][j], B[c][field][j], B[a]["ttk"] < 24))
    def resid(obs):
        def res_on(i):
            x = [o[5] for o in obs]; y = [o[i] for o in obs]; n = len(x); mx = sum(x) / n; my = sum(y) / n
            bb = sum((p - mx) * (q - my) for p, q in zip(x, y)) / (sum((p - mx) ** 2 for p in x) or 1)
            return [q - my - bb * (p - mx) for p, q in zip(x, y)]
        return res_on(3), res_on(4)
    def test(O):
        if len(O) < 40: return None, None
        ra, rb = resid(O); r = pearson(ra, rb); ev = defaultdict(float)
        for o, x, y in zip(O, ra, rb): ev[o[0]] += x * y
        s = list(ev.values()); T0 = sum(s); ge = sum(1 for _ in range(NPERM) if sum(v if RNG.random() < .5 else -v for v in s) >= T0)
        return r, (ge + 1) / (NPERM + 1)
    r, p = test(obs); r0, _ = test([o for o in obs if o[1] == 0]); r1, p1 = test([o for o in obs if o[1] == 1])
    st = {"EPL": (test([o for o in obs if o[2] == "soccer_epl"])[0], None), "UCL": (test([o for o in obs if o[2] != "soccer_epl"])[0], None),
          "ttk<24h": (test([o for o in obs if o[6]])[0], None), "ttk>=24h": (test([o for o in obs if not o[6]])[0], None)}
    return r, p, r0, r1, p1, st, obs
def partial_rec(a, b, c, region):
    r, p, r0, r1, p1, st, obs = partial(a, b, c, region)
    ra, pa, *_ = partial(a, b, c, region, field="za")
    return dict(effect=r, p=p, null=(0.0, None), disc=r0, conf=r1, conf_p=p1, adj_p=pa, strata=st)
rec("H63", "Marathonbet is linked to William Hill directly, not only through 1xBet", "conditional dependence (bridge)", "S2", "+",
    partial_rec("marathonbet", "williamhill", "onexbet", "eu"), unit="partial r")
rec("H64", "PMU shares deviations with LeoVegas Sweden beyond what Unibet Sweden explains", "conditional dependence (bridge)", "S2", "+",
    partial_rec("pmu_fr", "leovegas_se", "unibet_se", "eu"), unit="partial r")
rec("H65", "Codere and MyBookie are linked beyond Pinnacle (common copying of the sharp book)", "conditional dependence", "S2", "+",
    partial_rec("codere_it", "mybookieag", "pinnacle", "eu"), unit="partial r")

# H66 missingness co-location: do linked books drop out of the same snapshots?
def h66():
    snaps = defaultdict(set)
    for r in rows: snaps[(r["eid"], r["t"], r["region"])].add(r["bm"])
    def phis(sel):
        out = {}
        for reg in ("uk", "eu"):
            S = [v for k, v in snaps.items() if k[2] == reg and sel(k)]
            B = sorted({b for s in S for b in s}); n = len(S)
            for i, a in enumerate(B):
                for b in B[i + 1:]:
                    x = [a in s for s in S]; y = [b in s for s in S]
                    pa, pb = sum(x) / n, sum(y) / n; pab = sum(u and v for u, v in zip(x, y)) / n
                    d = math.sqrt(pa * (1 - pa) * pb * (1 - pb))
                    if d > 0: out[(a, b, reg)] = (pab - pa * pb) / d
        return out
    def stat(ph, mp):
        A = [v for (a, b, reg), v in ph.items() if linked(mp.get(a, a), reg, mp.get(b, b), reg)]
        B = [v for (a, b, reg), v in ph.items() if not linked(mp.get(a, a), reg, mp.get(b, b), reg)]
        return mean(A) - mean(B)
    res = {}
    for nm, sel in (("all", lambda k: True), ("h0", lambda k: half(k[0]) == 0), ("h1", lambda k: half(k[0]) == 1),
                    ("EPL", lambda k: fx[k[0]]["sport"] == "soccer_epl"), ("UCL", lambda k: fx[k[0]]["sport"] != "soccer_epl")):
        ph = phis(sel); books = sorted({x for k in ph for x in k[:2]}); o = stat(ph, {}); null = []
        for _ in range(NPERM if nm in ("all", "h1") else 0):
            sh = books[:]; RNG.shuffle(sh); null.append(stat(ph, dict(zip(books, sh))))
        res[nm] = (o, (sum(v >= o for v in null) + 1) / (len(null) + 1) if null else None, null)
    # confounder: coverage. Null permutes book labels only within coverage terciles (books with similar presence rates)
    cov = Counter(r["bm"] for r in rows); bks = sorted(cov, key=lambda b: cov[b]); terc = {b: i * 3 // len(bks) for i, b in enumerate(bks)}
    ph = phis(lambda k: True); o = res["all"][0]; ge = 0
    for _ in range(NPERM):
        mp = {}
        for tq in range(3):
            grp = [b for b in bks if terc[b] == tq]; sh = grp[:]; RNG.shuffle(sh); mp.update(zip(grp, sh))
        ge += stat(ph, mp) >= o
    return dict(effect=res["all"][0], p=res["all"][1], null=(mean(res["all"][2]), statistics.pstdev(res["all"][2])), disc=res["h0"][0],
                conf=res["h1"][0], conf_p=res["h1"][1], adj_p=(ge + 1) / (NPERM + 1),
                strata={"EPL": (res["EPL"][0], None), "UCL": (res["UCL"][0], None)})
rec("H66", "Publicly linked books go missing from the same snapshots", "missingness co-location", "S2", "+", h66(), unit="Δ phi")

rec("H67", "Exchanges lead bookmakers at a two-snapshot lag (H15 at coarser granularity)", "lead-lag", "S2", "+",
    (lambda: (lambda U: sf(U))([dict(c=eid, v=v, h=half(eid), sport=fx[eid]["sport"]) for eid, v in (
        lambda: [(eid, sum(dl[i] * df[i + 2] - df[i] * dl[i + 2] for i in range(len(dl) - 2)) * 1e4)
                 for (eid, reg, L) in list(ser) if reg == "uk" and L in EXCHANGES
                 for F in uk_books if F not in EXCHANGES and (eid, reg, F) in ser
                 for tt in [sorted(set(ser[(eid, reg, L)]) & set(ser[(eid, reg, F)]))] if len(tt) >= 5
                 for dl in [[ser[(eid, reg, L)][tt[i + 1]] - ser[(eid, reg, L)][tt[i]] for i in range(len(tt) - 1)]]
                 for df in [[ser[(eid, reg, F)][tt[i + 1]] - ser[(eid, reg, F)][tt[i]] for i in range(len(tt) - 1)]]])()]))(), unit="asymmetry ×1e4")
rec("H68", "evoke's EU books lead 1xBet and Marathonbet", "lead-lag", "S2", "+", leadlag({"williamhill", "sport888"}, ["onexbet", "marathonbet"], "eu"), unit="asymmetry ×1e4")

# H69 regime stability of the Kambi cluster: before 3 Nov vs after 13 Nov (two-sided)
def h69():
    members = {"grosvenor", "livescorebet", "virginbet", "casumo", "leovegas", "unibet_uk"}
    U = []
    for (eid, t, reg), B in key.items():
        if reg != "uk": continue
        era = 0 if t < "2026-11-03" else 1 if t >= "2026-11-13" else None
        if era is None: continue
        m = [b for b in B if b in members]
        for i, a in enumerate(m):
            for b in m[i + 1:]:
                U.append((eid, era, B[a]["z"][0] * B[b]["z"][0], B[a]["sport"]))
    by = defaultdict(lambda: ([], []))
    for eid, era, v, s in U: by[(eid, s)][era].append(v)
    # event-level: events span one era mostly; use difference of era means at event level where both exist, else era-labelled means
    E0_ = [mean(v[0]) for v in by.values() if v[0]]; E1_ = [mean(v[1]) for v in by.values() if v[1]]
    o = mean(E1_) - mean(E0_); allv = [(x, 0) for x in E0_] + [(x, 1) for x in E1_]; null = []
    for _ in range(NPERM):
        lab = [l for _, l in allv]; RNG.shuffle(lab); null.append(mean([x for (x, _), l in zip(allv, lab) if l]) - mean([x for (x, _), l in zip(allv, lab) if not l]))
    p = (sum(v >= o for v in null) + 1) / (NPERM + 1)
    return dict(effect=o, p=p, null=(mean(null), statistics.pstdev(null)), disc=None, conf=None, conf_p=None, adj_p=None, strata={})
rec("H69", "The Kambi cluster's coupling changed across the November data gap", "regime change", "S2", "two-sided", h69(), unit="Δ mean product")

# H70 transform of H24: weekend margins on ranks (per book Mann-Whitney-type AUC - 0.5)
def auc(a, b):
    rk = ranks(a + b); ra = sum(rk[:len(a)]); return (ra - len(a) * (len(a) + 1) / 2) / (len(a) * len(b)) - 0.5
def h70():
    by = defaultdict(lambda: ([], []))
    for r in rows:
        if r["sport"] == "soccer_epl": by[(r["bm"], r["half"], r["region"])][0 if r["dow"] >= 5 else 1].append(r["ov"])
    return sf([dict(c=k[0], v=auc(a, b), h=k[1], region=k[2], sport="EPL") for k, (a, b) in by.items() if len(a) >= 10 and len(b) >= 10],
              strata=("region",), adj="region")
rec("H70", "Weekend margins differ from weekday margins (rank test; H24 transformed)", "distributional (rank)", "S1,S2", "two-sided", h70(), unit="AUC − 0.5")
# H71 transform of H17: staleness on a log scale vs absolute deviation, EU books only (where polling is sparse)
rec("H71", "Stale quotes deviate more, on a log scale (H17 transformed)", "conditional (log)", "S2", "+",
    sf(per_book_coef(lambda R: spearman([math.log1p(max(r["stale"], 0)) for r in R], [abs(r["z"][0]) for r in R]))), unit="mean Spearman")
# H72 inverted: Pinnacle's deviations are shared by UK recreational books (expected not)
def h72():
    sub = [d for d in PL if (d["b"] == "pinnacle" and d["ra"] == "uk" and d["a"] not in EXCHANGES)]
    U = [dict(c=d["a"], v=d["r"], h=0, sport="-") for d in sub]
    out = sf(U, strata=(), adj=None)
    U1 = [dict(c=d["a"], v=d["r_h1"], h=1, sport="-") for d in sub if d["r_h1"] is not None]
    t1 = sf(U1, strata=(), adj=None); out["conf"], out["conf_p"] = t1["effect"], t1["p"]
    Ua = [dict(c=d["a"], v=d["r_adj"], h=0, sport="-") for d in sub if d["r_adj"] is not None]
    out["adj_p"] = sf(Ua, strata=(), adj=None)["p"]
    out["strata"] = {"EPL": (mean([d["r_epl"] for d in sub]), None), "UCL": (mean([d["r_uef"] for d in sub]), None)}
    return out
rec("H72", "UK bookmakers share Pinnacle's deviations (inversion: sharp vs soft)", "inversion", "S2", "+", h72(), unit="mean r")
# H73 identical-price pairs also share fetch timestamps (artifact consistency across pairs)
def h73():
    items = [(v["region"], v["all"]["same"], v["all"]["samelu"], v.get("0"), v.get("1")) for v in W.values()]
    def test(I):
        x = [i[0] for i in I]; y = [i[1] for i in I]; o = spearman(x, y); null = []
        for _ in range(NPERM): yy = y[:]; RNG.shuffle(yy); null.append(spearman(x, yy))
        return o, (sum(v >= o for v in null) + 1) / (NPERM + 1), null
    o, p, nl = test([(i[1], i[2]) for i in items])
    c, cp, _ = test([(i[4]["same"], i[4]["samelu"]) for i in items if i[4]])
    d, _, _ = test([(i[3]["same"], i[3]["samelu"]) for i in items if i[3]])
    st = {reg: (test([(i[1], i[2]) for i in items if i[0] == reg])[0], None) for reg in ("uk", "eu")}
    a, ap, _ = test([(i[1], i[2]) for i in items if i[0] == "uk"])
    return dict(effect=o, p=p, null=(mean(nl), statistics.pstdev(nl)), disc=d, conf=c, conf_p=cp, adj_p=ap, strata=st)
rec("H73", "Pairs with identical prices also share last_update stamps", "shared artifacts", "S2", "+", h73(), unit="Spearman across pairs")
# H74 granularity: does the Marathonbet-1xBet link hold on the draw price alone?
def h74():
    obs = []
    for (eid, t, reg), B in key.items():
        if reg == "eu" and "marathonbet" in B and "onexbet" in B:
            obs.append((eid, B["marathonbet"]["half"], B["marathonbet"]["sport"], B["marathonbet"]["z"][1], B["onexbet"]["z"][1], B["marathonbet"]["za"][1], B["onexbet"]["za"][1]))
    def t(O, i=3):
        r = pearson([o[i] for o in O], [o[i + 1] for o in O]); ev = defaultdict(float)
        for o in O: ev[o[0]] += o[i] * o[i + 1]
        s = list(ev.values()); T0 = sum(s); ge = sum(1 for _ in range(NPERM) if sum(v if RNG.random() < .5 else -v for v in s) >= T0)
        return r, (ge + 1) / (NPERM + 1)
    r, p = t(obs); r1, p1 = t([o for o in obs if o[1] == 1]); r0, _ = t([o for o in obs if o[1] == 0]); _, pa = t(obs, 5)
    return dict(effect=r, p=p, null=(0.0, None), disc=r0, conf=r1, conf_p=p1, adj_p=pa,
                strata={"EPL": (t([o for o in obs if o[2] == "soccer_epl"])[0], None), "UCL": (t([o for o in obs if o[2] != "soccer_epl"])[0], None)})
rec("H74", "The Marathonbet-1xBet link holds on the draw price alone (granularity)", "granularity", "S2", "+", h74(), unit="r (draw)",
    note="a refinement of H44, not a new connection")
save("h_round3.json", H)
