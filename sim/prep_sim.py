#!/usr/bin/env python3
"""Inputs for the C++ book simulator: per match, early consensus p_e (first UK snapshot >= 24 h before kick-off)
and late consensus p_l (last UK snapshot before kick-off). Writes sim/matches.csv. Reuses analyse.py's loader."""
import os, statistics as st
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(HERE, "scripts", "analyse.py")).read()
__file__ = os.path.join(HERE, "scripts", "analyse.py"); exec(src[:src.index("# ---------- §1")])
UK = {"betvictor", "betano_uk", "livescorebet", "virginbet", "grosvenor", "casumo", "leovegas", "unibet_uk", "coral",
      "ladbrokes_uk", "williamhill", "sport888", "paddypower", "betfair_sb_uk", "skybet", "betfred_uk", "betway", "boylesports"}
def h(t, e): return (ts(fx[e]["commence_time"]) - ts(t)).total_seconds() / 3600
rows = []
for e, T in events.items():
    T = [t for t in T if t < fx[e]["commence_time"] and sum(b in UK for b in snap[(e, t)]) >= 10 and fair(e, t, CONS)]
    early = [t for t in T if h(t, e) >= 24]
    if not early or len(T) < 2: continue
    pe, pl = fair(e, early[0], CONS), fair(e, T[-1], CONS)
    oc = sorted(pe)
    if len(oc) != 3 or set(oc) != set(pl): continue
    rows.append([e] + [pe[o] for o in oc] + [pl[o] for o in oc] + [h(early[0], e), h(T[-1], e)])
with open(os.path.join(HERE, "sim", "matches.csv"), "w") as f:
    f.write("event,pe0,pe1,pe2,pl0,pl1,pl2,h_early,h_late\n")
    for r in rows: f.write(",".join([r[0]] + [f"{x:.6f}" for x in r[1:]]) + "\n")
mv = [max(abs(r[4 + i] - r[1 + i]) for i in range(3)) * 100 for r in rows]
rel = [max(r[4 + i] / r[1 + i] for i in range(3)) - 1 for r in rows]
print(len(rows), "matches; max move pp median", st.median(mv), "P90", sorted(mv)[int(.9 * len(mv))],
      "; share with a side moving > 6% relative", sum(x > .06 for x in rel) / len(rel),
      "; median early h", st.median(r[7] for r in rows), "late h", st.median(r[8] for r in rows))
