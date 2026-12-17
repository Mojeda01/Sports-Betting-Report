"""Phase 1: inventory of every field in every source, plus tested join keys. Writes out/inventory.json."""
import math, statistics, re
from collections import Counter, defaultdict
from lib import raw, e0, ts, save

def describe(vals):
    n = len(vals); miss = sum(v is None or v == "" for v in vals); vv = [v for v in vals if not (v is None or v == "")]
    card = len(set(map(str, vv)))
    nums = []
    for v in vv:
        try: nums.append(float(v))
        except (TypeError, ValueError): pass
    kind = "numeric" if vv and len(nums) == len(vv) else "text"
    if vv and kind == "text" and all(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", str(v)) for v in vv): kind = "timestamp"
    if vv and kind == "text" and all(re.fullmatch(r"\d\d/\d\d/\d{4}", str(v)) for v in vv): kind = "date dd/mm/yyyy"
    d = {"rows": n, "missing": miss, "missing_pct": round(100 * miss / n, 2) if n else 0, "cardinality": card, "type": kind}
    if kind == "numeric" and nums:
        s = sorted(nums); m = statistics.fmean(s); sd = statistics.pstdev(s)
        sk = (sum((x - m) ** 3 for x in s) / len(s)) / sd ** 3 if sd > 0 else 0
        d.update(min=s[0], q25=s[len(s) // 4], median=s[len(s) // 2], q75=s[3 * len(s) // 4], max=s[-1], mean=round(m, 4),
                 sd=round(sd, 4), skew=round(sk, 3),
                 shape="constant" if sd == 0 else "right-skewed" if sk > 1 else "left-skewed" if sk < -1 else "roughly symmetric",
                 integer_share=round(sum(x == int(x) for x in s) / len(s), 3))
    elif kind == "timestamp" and vv:
        d.update(min=min(vv), max=max(vv))
    else:
        d["top"] = Counter(map(str, vv)).most_common(5)
    return d

d = raw(); inv = {}
# S1 fixtures
fx = d["fixtures"]
inv["S1 fixtures"] = {k: describe([f.get(k) for f in fx]) for k in sorted({k for f in fx for k in f})}
# S2 odds rows
rows = [r for v in d["odds"].values() for r in v]
inv["S2 odds"] = {k: describe([r.get(k) for r in rows]) for k in sorted({k for r in rows for k in r})}
inv["S2 odds"]["(event key)"] = {"rows": len(d["odds"]), "note": "dict key = event_id"}
# S3 credits
cr = d["credits"]["data"]
inv["S3 credits"] = {k: describe([c.get(k) for c in cr]) for k in sorted({k for c in cr for k in c})}
inv["S3 credits"]["(meta)"] = {"count": d["credits"]["count"], "meta_keys": sorted(d["credits"]["meta"])}
# S4 E0.csv
E = e0()
inv["S4 E0"] = {k: describe([r.get(k) for r in E]) for k in E[0]}

# ------------------------------------------------------------------ join keys, with measured overlap
J = {}
ids_f = {f["event_id"] for f in fx}; ids_o = set(d["odds"])
J["S1.event_id = S2 key"] = {"S1": len(ids_f), "S2": len(ids_o), "both": len(ids_f & ids_o)}
# S1 <-> S4: normalised team names + date (E0 date is UK local; commence_time is UTC)
NAME = {"Brighton and Hove Albion": "Brighton", "Coventry City": "Coventry", "Hull City": "Hull", "Ipswich Town": "Ipswich",
        "Leeds United": "Leeds", "Manchester City": "Man City", "Manchester United": "Man United", "Newcastle United": "Newcastle",
        "Nottingham Forest": "Nott'm Forest", "Tottenham Hotspur": "Tottenham"}
def e0key(r): dd, mm, yy = r["Date"].split("/"); return (f"{yy}-{mm}-{dd}", r["HomeTeam"], r["AwayTeam"])
ek = {e0key(r) for r in E}
epl = [f for f in fx if f["sport"] == "soccer_epl"]
hits = [f for f in epl if (f["commence_time"][:10], NAME.get(f["home"], f["home"]), NAME.get(f["away"], f["away"])) in ek]
teams_e0 = {r["HomeTeam"] for r in E} | {r["AwayTeam"] for r in E}
teams_s1 = {NAME.get(f[s], f[s]) for f in epl for s in ("home", "away")}
J["S1 (EPL, date+teams) = S4 (Date+HomeTeam+AwayTeam)"] = {
    "S1 EPL fixtures": len(epl), "matched": len(hits), "team names S1 mapped not in S4": sorted(teams_s1 - teams_e0),
    "note": "name map typed from inspection, 10 renames; every S1 EPL team name maps onto an S4 name"}
past = [f for f in epl if f["commence_time"] < "2026-12-07"]
J["S1 (EPL, date+teams) = S4 (Date+HomeTeam+AwayTeam)"]["S1 EPL fixtures before E0 end (2026-12-06)"] = len(past)
J["S1 (EPL, date+teams) = S4 (Date+HomeTeam+AwayTeam)"]["matched among those"] = sum(1 for f in hits if f in past)
# S2 snapshot time <-> S3 credit timestamp
tk = Counter(r["taken_at"] for r in rows); cts = [c["ts"] for c in cr if c["endpoint"].startswith("odds:")]
exact = sum(1 for t in tk if t in set(cts))
near = sum(1 for t in tk if any(abs(ts(t) - ts(c)) <= 120 for c in cts))
J["S2.taken_at = S3.ts (odds endpoints)"] = {"distinct taken_at": len(tk), "odds credit rows": len(cts), "exact": exact, "within 120 s": near}
# S2 bookmaker <-> S4 odds column prefixes (football-data's bookmaker codes)
J["S2.bookmaker ~ S4 column prefix"] = {"B365": "bet365 (not in S2)", "BFD": "betfred_uk", "BV": "betvictor",
    "BW": "bwin? (unverified; not in S2)", "PP": "paddypower", "SKB": "skybet", "BFE": "betfair_ex_uk", "Max/Avg": "market max / average",
    "note": "prefix meanings are football-data.co.uk conventions; only checked by price agreement in H32"}
J["S2.last_update vs S2.taken_at"] = {"last_update <= taken_at share": round(sum(r["last_update"] <= r["taken_at"] for r in rows) / len(rows), 5)}
inv["_joins"] = J
save("inventory.json", inv)
print({k: len(v) for k, v in inv.items()}); print(J)
