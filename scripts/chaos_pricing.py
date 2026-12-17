#!/usr/bin/env python3
"""Pricing blowouts, measured from the archive: how often each UK book offers a price above the consensus fair price
(EV > threshold), how long such episodes last, and how often several independent UK engines are off at once.
Also exact worst-case matchday losses (hard ceilings) for the chaos simulator's stake patterns. Writes chaos_pricing.json."""
import os, json, math, statistics as st
from collections import defaultdict
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # report root (this file is in scripts/)
src = open(os.path.join(HERE, "scripts", "analyse.py")).read()
exec(src[:src.index("# ---------- §1")])
UK = ["betvictor", "betano_uk", "livescorebet", "virginbet", "grosvenor", "casumo", "leovegas", "unibet_uk", "coral",
      "ladbrokes_uk", "williamhill", "sport888", "paddypower", "betfair_sb_uk", "skybet", "betfred_uk", "betway", "boylesports"]
NM = {"betvictor": "BetVictor", "betano_uk": "Betano", "livescorebet": "LiveScore Bet", "virginbet": "Virgin Bet",
      "grosvenor": "Grosvenor", "casumo": "Casumo", "leovegas": "LeoVegas", "unibet_uk": "Unibet UK", "coral": "Coral",
      "ladbrokes_uk": "Ladbrokes", "williamhill": "William Hill", "sport888": "888sport", "paddypower": "Paddy Power",
      "betfair_sb_uk": "Betfair SB", "skybet": "Sky Bet", "betfred_uk": "Betfred", "betway": "Betway", "boylesports": "BoyleSports"}
ENGINE = {b: b for b in UK}; ENGINE["betano_uk"] = "betvictor"; ENGINE["virginbet"] = "livescorebet"
S_ = []
for (e, t), books in snap.items():
    if t >= fx[e]["commence_time"] or sum(b in books for b in UK) < 10: continue
    p = fair(e, t, CONS)
    if p: S_.append((e, t, p))
S_.sort(key=lambda x: (x[0], x[1]))
weeks = len({t[:10] for _, t, _ in S_}) / 7
snaps_by_event = defaultdict(list)
for e, t, p in S_: snaps_by_event[e].append((t, p))
out = {"snapshots": len(S_), "weeks": weeks}
for th in (0.02, 0.05):
    per = {}
    multi = 0; multi_max = 0; cnt_snap_out = 0
    for b in UK:
        n = off = 0; eps = []; leak = 0
        for e, L in snaps_by_event.items():
            run = defaultdict(int)
            for t, p in L:
                bp = snap[(e, t)].get(b)
                if not bp: continue
                for o in p:
                    if o not in bp: continue
                    n += 1
                    ev = p[o] * bp[o] - 1
                    if ev > th:
                        off += 1
                        if run[o] == 0: leak += 1000 * ev          # a sharp bettor hits the first sighting with GBP 1,000
                        run[o] += 1
                    elif run[o]: eps.append(run[o]); run[o] = 0
            eps += [v for v in run.values() if v]
        per[NM[b]] = dict(share=off / n * 100 if n else 0, episodes=len(eps), mean_len=st.mean(eps) if eps else 0,
                          longest=max(eps) if eps else 0, leak_week=leak / weeks)
    for e, t, p in S_:
        for o in p:
            engs = {ENGINE[b] for b in UK if b in snap[(e, t)] and o in snap[(e, t)][b] and p[o] * snap[(e, t)][b][o] - 1 > th}
            if len(engs) >= 3: multi += 1
            multi_max = max(multi_max, len(engs))
    out[f"th{int(th*100)}"] = dict(books=per, multi3=multi, multi3_share=multi / (len(S_) * 3) * 100, max_engines=multi_max)
# hard ceilings: worst possible matchday loss for each stake pattern (all matches go against the book)
md = defaultdict(list)
for l in open(os.path.join(HERE, "sim", "matchdays.csv")).read().split("\n")[1:]:
    if l: d, *p = l.split(","); md[d].append([float(x) for x in p])
def worst(lam):
    w = 0
    for d, ms in md.items():
        tot = 0
        for p in ms:
            res = []
            for i in range(3):
                wt = 1 / 3 if lam < 0 else (1 - lam) * p[i] + lam * (i == 0)
                res.append(900 - 900 * wt / (p[i] * 1.06))
            tot += min(res)
        w = max(w, -tot)
    return w
out["ceiling"] = {"equal": worst(-1), "fan0.5": worst(0.5), "fan1": worst(1.0)}
json.dump(out, open(os.path.join(HERE, "results", "chaos_pricing.json"), "w"), indent=1)
print("weeks", round(weeks, 2), "ceilings", {k: round(v) for k, v in out["ceiling"].items()})
for th in ("th2", "th5"):
    o = out[th]; print(th, "multi>=3 engines:", o["multi3"], round(o["multi3_share"], 3), "% max engines", o["max_engines"])
    for b, v in sorted(o["books"].items(), key=lambda x: -x[1]["share"]):
        print(f'  {b:14s} share {v["share"]:.2f}% eps {v["episodes"]} meanlen {v["mean_len"]:.2f} longest {v["longest"]} leak/wk £{v["leak_week"]:.0f}')
