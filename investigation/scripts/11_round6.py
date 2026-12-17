"""Round 6 (H99-H106): the last empty coverage cells (MI on S2xS4, conditional within S4, lead-lag within S1) and
retests of rejected items under new transforms or granularity. Writes out/h_round6.json."""
import os, math, hashlib
D_ = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(D_, "04_hypotheses.py")).read(); S8 = open(os.path.join(D_, "08_round4.py")).read(); S9 = open(os.path.join(D_, "09_round5.py")).read()
exec(SRC.split('rec("H01"')[0])
exec(SRC[SRC.index("# ------------------------------------------------------------------ lead-lag"):SRC.index('rec("H15"')])
exec(S9[S9.index("def perm_xy"):S9.index("F = list(fx.values())")])
exec(S8[S8.index("# results file"):S8.index('rec("H78"')])
exec(S8[S8.index("EM = [dict"):S8.index("def between")])
ROUND = 6; RNG.seed(9606)
from lib import mutual_info, ranks

rec("H99", "The late consensus and the goal difference are dependent beyond a straight line (mutual information)", "mutual information", "S2,S4", "+",
    perm_m(lambda MM: mutual_info([m["late"][0] - m["late"][2] for m in MM], [int(m["e"]["FTHG"]) - int(m["e"]["FTAG"]) for m in MM], bins=3)), unit="MI (nats)")
def h100():
    # referee strictness beyond fouls: cards per foul, between-referee share, referee labels shuffled
    def eta(MM):
        by = defaultdict(list)
        for m in MM:
            f = float(m["e"]["HF"]) + float(m["e"]["AF"])
            if f > 0: by[m["e"]["Referee"]].append((float(m["e"]["HY"]) + float(m["e"]["AY"])) / f)
        g = [v for v in by.values() if len(v) >= 3]; allv = [x for v in g for x in v]; mu = mean(allv); tot = sum((x - mu) ** 2 for x in allv)
        return sum(len(v) * (mean(v) - mu) ** 2 for v in g) / tot if tot else float("nan")
    return perm_s4(eta, "Referee")
rec("H100", "Referees differ in cards per foul (strictness beyond the number of fouls)", "conditional dependence", "S4", "+", h100(), unit="η²")
F = sorted(fx.values(), key=lambda f: f["commence_time"])
rec("H101", "Discovery lead time drifts through the season", "lead-lag / trend", "S1", "two-sided",
    perm_xy([(ts(f["commence_time"]), (ts(f["commence_time"]) - ts(f["seen_at"])) / 86400, half(f["event_id"]), f["sport"]) for f in F]), unit="Spearman")
def h102():
    MAP = {"paddypower": "PPC", "skybet": "SKBC", "betfred_uk": "BFDC", "betvictor": "BVC"}
    last = {}
    for m in M:
        R = [r for r in rows if r["eid"] == m["eid"] and r["region"] == "uk"]; t1 = max(r["t"] for r in R)
        last[m["eid"]] = {r["bm"]: r["vec"] for r in R if r["t"] == t1}
    def stat(mp, MM):
        v = []
        for m in MM:
            for bm, col in mp.items():
                if bm in last[m["eid"]] and m["e"].get(col + "H"):
                    a = last[m["eid"]][bm]; b = [float(m["e"][col + x]) for x in "HDA"]
                    v.append(mean([abs(x - y) / y for x, y in zip(a, b)]))
        return -mean(v)
    import itertools
    def test(MM):
        o = stat(MAP, MM); null = [stat(dict(zip(MAP, p_)), MM) for p_ in itertools.permutations(MAP.values()) if list(p_) != list(MAP.values())]
        return o, (sum(v >= o for v in null) + 1) / (len(null) + 1), null
    o, p, nl = test(M); c, cp, _ = test([m for m in M if m["h"] == 1]); d, _, _ = test([m for m in M if m["h"] == 0])
    return dict(effect=o, p=p, null=(mean(nl), statistics.pstdev(nl)), disc=d, conf=c, conf_p=cp, adj_p=None, strata={},
                note2="smallest attainable p with 23 mislabellings is 1/24 = 0.042")
rec("H102", "football-data's closing columns match the same book's last quote within a tolerance (H32 transformed)", "duplicates / join check", "S2,S4", "+",
    h102(), unit="−mean relative price gap")
rec("H103", "Late price moves predict the result beyond the early price, on ranks (H35 transformed)", "conditional (rank)", "S2,S4", "+",
    perm_m(lambda MM: spearman([m["late"][0] - m["early"][0] for m in MM], [(m["e"]["FTR"] == "H") - m["early"][0] for m in MM])), unit="Spearman")
rec("H104", "Pinnacle leads Everygame at a two-snapshot lag (H50 at coarser granularity)", "lead-lag", "S2", "+",
    sf([dict(c=eid, v=v, h=half(eid), sport=fx[eid]["sport"]) for eid, v in [
        (eid, sum(dl[i] * df[i + 2] - df[i] * dl[i + 2] for i in range(len(dl) - 2)) * 1e4)
        for (eid, reg, L) in list(ser) if reg == "eu" and L == "pinnacle" and (eid, reg, "everygame") in ser
        for tt in [sorted(set(ser[(eid, reg, L)]) & set(ser[(eid, reg, "everygame")]))] if len(tt) >= 5
        for dl in [[ser[(eid, reg, L)][tt[i + 1]] - ser[(eid, reg, L)][tt[i]] for i in range(len(tt) - 1)]]
        for df in [[ser[(eid, reg, "everygame")][tt[i + 1]] - ser[(eid, reg, "everygame")][tt[i]] for i in range(len(tt) - 1)]]]]), unit="asymmetry ×1e4")
rec("H105", "Total shots line up with the closing odds (H36 with a different field family)", "rank association", "S4", "+",
    perm_s4(lambda MM: spearman([1 / float(m["e"]["AvgCH"]) - 1 / float(m["e"]["AvgCA"]) for m in MM], [float(m["e"]["HS"]) - float(m["e"]["AS"]) for m in MM]), "HS"),
    unit="Spearman")
BIG6 = {"Arsenal", "Chelsea", "Liverpool", "Manchester City", "Manchester United", "Tottenham Hotspur"}
def h106():
    ref = {(r["eid"], r["t"]): r["p"] for r in rows if r["bm"] == "betfair_ex_uk"}
    by = defaultdict(lambda: ([], []))
    for r in rows:
        if r["sport"] != "soccer_epl" or r["bm"] in EXCHANGES or r["ttk"] >= 24 or (r["eid"], r["t"]) not in ref: continue
        f = fx[r["eid"]]; x = ref[(r["eid"], r["t"])]
        for i, side in ((0, "home"), (2, "away")): by[(r["bm"], r["half"], side)][0 if f[side] in BIG6 else 1].append(r["p"][i] - x[i])
    return sf([dict(c=k[0], v=mean(a) - mean(b), h=k[1], sport="EPL", side=k[2]) for k, (a, b) in by.items() if len(a) >= 5 and len(b) >= 5],
              strata=("side",), adj="side")
rec("H106", "Big-six shading in the last 24 h before kick-off (H42 at finer granularity)", "conditional / subgroup", "S1,S2", "+", h106(), unit="Δ probability")
save("h_round6.json", H)
