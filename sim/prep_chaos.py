#!/usr/bin/env python3
"""Inputs for chaos.cpp: real matchdays (UTC kick-off date) with each match's late consensus, ordered favourite, draw, underdog.
Writes sim/matchdays.csv (day,p_fav,p_draw,p_dog) and prints calendar facts."""
import os, statistics as st
from collections import defaultdict
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(HERE, "scripts", "analyse.py")).read()
__file__ = os.path.join(HERE, "scripts", "analyse.py"); exec(src[:src.index("# ---------- §1")])
UK = {"betvictor", "betano_uk", "livescorebet", "virginbet", "grosvenor", "casumo", "leovegas", "unibet_uk", "coral",
      "ladbrokes_uk", "williamhill", "sport888", "paddypower", "betfair_sb_uk", "skybet", "betfred_uk", "betway", "boylesports"}
rows = []
for e, T in events.items():
    T = [t for t in T if t < fx[e]["commence_time"] and sum(b in UK for b in snap[(e, t)]) >= 10 and fair(e, t, CONS)]
    if not T: continue
    p = fair(e, T[-1], CONS)
    if "Draw" not in p or len(p) != 3: continue
    teams = sorted((o for o in p if o != "Draw"), key=lambda o: -p[o])
    rows.append((fx[e]["commence_time"][:10], p[teams[0]], p["Draw"], p[teams[1]]))
rows.sort()
with open(os.path.join(HERE, "sim", "matchdays.csv"), "w") as f:
    f.write("day,p_fav,p_draw,p_dog\n")
    for r in rows: f.write(f"{r[0]},{r[1]:.6f},{r[2]:.6f},{r[3]:.6f}\n")
days = defaultdict(int)
for r in rows: days[r[0]] += 1
first, last_ = min(days), max(days)
from datetime import date
span = (date.fromisoformat(last_) - date.fromisoformat(first)).days + 1
print(len(rows), "matches on", len(days), "matchdays over", span, "days; matches per matchday median", st.median(days.values()),
      "max", max(days.values()), "; matchdays per year", round(len(days) / span * 365, 1))
