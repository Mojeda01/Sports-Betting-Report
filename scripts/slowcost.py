#!/usr/bin/env python3
"""The cost of being slow: a book that copies the UK consensus with a delay of L hours (6% or 3% proportional margin),
against a sharp bettor who knows the current consensus and backs any outcome with positive expected value, GBP 1,000 per
outcome per snapshot. Costs are expected values against the current consensus. Writes slowcost.json, fig_slow.dat."""
import os, json, bisect, statistics as st
from collections import defaultdict
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # report root (this file is in scripts/)
src = open(os.path.join(HERE, "scripts", "analyse.py")).read()
exec(src[:src.index("# ---------- §1")])
UK = {"betvictor", "betano_uk", "livescorebet", "virginbet", "grosvenor", "casumo", "leovegas", "unibet_uk", "coral",
      "ladbrokes_uk", "williamhill", "sport888", "paddypower", "betfair_sb_uk", "skybet", "betfred_uk", "betway", "boylesports"}
seq = defaultdict(list)
for (e, t), books in snap.items():
    if t >= fx[e]["commence_time"] or sum(b in UK for b in books) < 10: continue
    p = fair(e, t, CONS)
    if p and len(p) == 3: seq[e].append((ts(t).timestamp(), p))
for e in seq: seq[e].sort(key=lambda x: x[0])
weeks = len({datetime.fromtimestamp(x[0], timezone.utc).date() for v in seq.values() for x in v}) / 7
STAKE = 1000
out = {"weeks": weeks, "rows": []}
dat = []
for M in (0.06, 0.03):
    for L in (0, 1, 3, 6, 12, 24, 48):
        n = hit = 0; ev_sharp = 0; ev_book_margin = 0
        for e, v in seq.items():
            times = [x[0] for x in v]
            for t, p in v:
                j = bisect.bisect_right(times, t - L * 3600) - 1
                if j < 0: continue
                ps = v[j][1]                                  # the stale consensus the book is still showing
                n += 1
                for o in p:
                    od = 1 / (ps[o] * (1 + M))
                    ev = p[o] * od - 1
                    if ev > 0: hit += 1; ev_sharp += STAKE * ev
        row = dict(margin=M, lag=L, snapshots=n, exploitable_pct=hit / (3 * n) * 100 if n else 0,
                   sharp_per_week=ev_sharp / weeks, sharp_per_100=ev_sharp / n * 100 if n else 0)
        out["rows"].append(row); print(row)
with open(os.path.join(HERE, "gen", "fig_slow.dat"), "w") as f:
    f.write("lag m6 m3 x6 x3\n")
    r6 = {r["lag"]: r for r in out["rows"] if r["margin"] == 0.06}; r3 = {r["lag"]: r for r in out["rows"] if r["margin"] == 0.03}
    for L in sorted(x for x in r6 if x != 1):
        f.write(f"{L} {r6[L]['sharp_per_week']:.2f} {r3[L]['sharp_per_week']:.2f} {r6[L]['exploitable_pct']:.3f} {r3[L]['exploitable_pct']:.3f}\n")
json.dump(out, open(os.path.join(HERE, "results", "slowcost.json"), "w"), indent=1)
print("weeks", weeks)
