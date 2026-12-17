#!/usr/bin/env python3
"""Step 2: public records vs the price data, for the 18 UK sportsbooks.
Reads odds_all.json; writes records.json and fig_records_heat.tex. Stdlib only.
The RECORDS table is transcribed from public sources (see sec_records.tex for citations)."""
import json, math, os, itertools, statistics as st
from collections import defaultdict

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # report root (this file is in scripts/)
D = json.load(open(os.path.join(HERE, "data", "odds_all.json")))
fx = {f["event_id"]: f for f in D["fixtures"]}

# book: (group, UKGC licensee [account], platform family, platform detail, evidence)
RECORDS = {
 "betvictor":    ("BVGroup", "BV Gaming Ltd [39576]", "BVGroup", "own platform", "register"),
 "betano_uk":    ("Kaizen Gaming", "BV Gaming Ltd [39576], white label", "BVGroup", "BVGroup tech + support (2024)", "register"),
 "livescorebet": ("LiveScore Group", "LiveScore B\\&G (Gib.) Ltd [56859]", "Kambi", "Kambi turnkey (2023)", "register"),
 "virginbet":    ("LiveScore Group", "Virgin Bet Ltd [54310], white label", "Kambi", "Kambi (migrated Jul 2024)", "register"),
 "grosvenor":    ("Rank Group", "Rank (not checked)", "Kambi", "Kambi since 2016, renewed 2023", "press"),
 "casumo":       ("Casumo", "Recro Ltd [61549]", "Kambi", "Kambi (2018 deal; current status unconfirmed)", "register+press"),
 "leovegas":     ("MGM / LeoVegas", "not checked", "Kambi", "Kambi to 2027; own `Tiger' book from 2026", "press"),
 "unibet_uk":    ("FDJ United (Kindred)", "not checked", "Kindred", "in-house since 2022; Kambi odds feed (2025)", "press"),
 "coral":        ("Entain", "not checked", "Entain", "Entain proprietary, central risk", "press"),
 "ladbrokes_uk": ("Entain", "not checked", "Entain", "Entain proprietary, central risk", "press"),
 "williamhill":  ("evoke", "not checked", "evoke", "group platform (details not public)", "press"),
 "sport888":     ("evoke", "not checked", "evoke", "group platform (details not public)", "press"),
 "paddypower":   ("Flutter", "not checked", "Flutter", "Flutter UKI platform", "press"),
 "betfair_sb_uk":("Flutter", "not checked", "Flutter", "Flutter UKI platform", "press"),
 "skybet":       ("Flutter", "not checked", "Flutter", "moved onto Flutter UKI platform (2026)", "press"),
 "betfred_uk":   ("Betfred", "not checked", "Betfred", "in-house (Betfred Technology, 2024)", "press"),
 "betway":       ("Super Group", "Betway Ltd [39372]", "Super Group", "bought its Apricot platform (2024)", "register+press"),
 "boylesports":  ("BoyleSports", "not checked", "BoyleSports", "core supplier not public", "press"),
}
BOOKS = list(RECORDS)

px = defaultdict(dict); book_px = defaultdict(dict)
for e, rows in D["odds"].items():
    ko = fx[e]["commence_time"]
    for r in rows:
        if r["taken_at"] >= ko or r.get("market", "h2h") != "h2h" or r["bookmaker"] not in RECORDS: continue
        p = float(r["price"]); px[(e, r["taken_at"], r["outcome"])][r["bookmaker"]] = p
        book_px[(e, r["taken_at"], r["bookmaker"])][r["outcome"]] = p
snaps = sorted({(e, t) for (e, t, o) in px})
def fair(e, t, b):
    bp = book_px.get((e, t, b))
    if not bp or len(bp) != 3: return None
    s = sum(1 / x for x in bp.values()); return {o: (1 / x) / s for o, x in bp.items()}
F = {(e, t, b): fair(e, t, b) for (e, t) in snaps for b in BOOKS}

M = {}
for a, b in itertools.combinations(BOOKS, 2):
    n = same = 0
    for v in px.values():
        if a in v and b in v: n += 1; same += v[a] == v[b]
    gaps = []
    for (e, t) in snaps:
        fa, fb = F[(e, t, a)], F[(e, t, b)]
        if fa and fb and fa.keys() == fb.keys(): gaps.append(max(abs(fa[k] - fb[k]) for k in fa) * 100)
    if n < 300 or not gaps: continue
    M[(a, b)] = M[(b, a)] = dict(n=n, ident=same / n, gap=st.median(gaps), same=sum(g < .25 for g in gaps) / len(gaps))

fam = {b: RECORDS[b][2] for b in BOOKS}
grp = {b: RECORDS[b][0] for b in BOOKS}
def summ(pred):
    v = [M[(a, b)] for a, b in itertools.combinations(BOOKS, 2) if (a, b) in M and pred(a, b)]
    return dict(pairs=len(v), ident=st.mean(x["ident"] for x in v), gap=st.median(x["gap"] for x in v),
                same=st.mean(x["same"] for x in v)) if v else None
out = {
  "same_group_same_platform": summ(lambda a, b: grp[a] == grp[b] and fam[a] == fam[b]),
  "diff_group_same_platform": summ(lambda a, b: grp[a] != grp[b] and fam[a] == fam[b]),
  "kambi_cross_group": summ(lambda a, b: fam[a] == fam[b] == "Kambi" and grp[a] != grp[b]),
  "different_platform": summ(lambda a, b: fam[a] != fam[b]),
  "pairs": {f"{a}|{b}": M[(a, b)] for a, b in itertools.combinations(BOOKS, 2) if (a, b) in M},
}
# Kambi block in detail
K = [b for b in BOOKS if fam[b] == "Kambi"] + ["unibet_uk"]
out["kambi_block"] = {f"{a}|{b}": M.get((a, b)) for a, b in itertools.combinations(K, 2)}
json.dump(out, open(os.path.join(HERE, "results", "records.json"), "w"), indent=1)
for k in ("same_group_same_platform", "diff_group_same_platform", "kambi_cross_group", "different_platform"):
    print(k, out[k])
for k, v in out["kambi_block"].items(): print(k, v and {x: round(y, 3) for x, y in v.items()})

# heat map ordered by platform family: median fair-probability gap (pp)
ORDER = ["betvictor", "betano_uk", "livescorebet", "virginbet", "grosvenor", "casumo", "leovegas", "unibet_uk",
         "coral", "ladbrokes_uk", "williamhill", "sport888", "paddypower", "betfair_sb_uk", "skybet",
         "betfred_uk", "betway", "boylesports"]
NM = {"betvictor": "BetVictor", "betano_uk": "Betano", "livescorebet": "LiveScore Bet", "virginbet": "Virgin Bet",
      "grosvenor": "Grosvenor", "casumo": "Casumo", "leovegas": "LeoVegas", "unibet_uk": "Unibet UK",
      "coral": "Coral", "ladbrokes_uk": "Ladbrokes", "williamhill": "William Hill", "sport888": "888sport",
      "paddypower": "Paddy Power", "betfair_sb_uk": "Betfair SB", "skybet": "Sky Bet", "betfred_uk": "Betfred",
      "betway": "Betway", "boylesports": "BoyleSports"}
N = len(ORDER)
L = [r"\begin{tikzpicture}[x=0.62cm,y=0.62cm]"]
for i, a in enumerate(ORDER):
    for j, b in enumerate(ORDER):
        y = N - 1 - i
        if a == b: L.append(rf"\fill[black!80] ({j},{y}) rectangle ++(1,1);"); continue
        m = M.get((a, b))
        if not m: L.append(rf"\fill[black!5] ({j},{y}) rectangle ++(1,1);"); continue
        s = round(m["same"] * 100)          # share of snapshots with the same fair prices (within 0.25pp)
        L.append(rf"\fill[art!{min(100, round(1.3 * s))}!white] ({j},{y}) rectangle ++(1,1);")
        if s >= 10: L.append(rf"\node[font=\tiny,text={'white' if s > 30 else 'black'}] at ({j+.5},{y+.5}) {{{s}}};")
    L.append(rf"\node[anchor=east,font=\scriptsize] at (-0.1,{N-1-i+.5}) {{{NM[a]}}};")
    L.append(rf"\node[anchor=west,rotate=60,font=\scriptsize] at ({i+.3},{N+.1}) {{{NM[a]}}};")
# platform blocks
blocks, start = [], 0
for i in range(1, N + 1):
    if i == N or fam[ORDER[i]] != fam[ORDER[start]]: blocks.append((start, i, fam[ORDER[start]])); start = i
for s0, s1, f in blocks:
    L.append(rf"\draw[ink, line width=1.2pt] ({s0},{N-s1}) rectangle ({s1},{N-s0});")
    L.append(rf"\node[anchor=west,font=\scriptsize\itshape,text=mute] at ({N+.2},{N-(s0+s1)/2}) {{{f}}};")
L.append(r"\end{tikzpicture}")
open(os.path.join(HERE, "gen", "fig_records_heat.tex"), "w").write("\n".join(L) + "\n")

# ranking of all pairs by fair-price agreement, flagged by whether public records link them
def link(a, b):
    if grp[a] == grp[b]: return "group"
    if fam[a] == fam[b]: return "platform"
    return ""
rank = sorted(((M[(a, b)]["same"], a, b, link(a, b)) for a, b in itertools.combinations(BOOKS, 2) if (a, b) in M), reverse=True)
with open(os.path.join(HERE, "gen", "fig_records_rank.dat"), "w") as f:
    f.write("i,linked,unlinked,label\n")
    for i, (s, a, b, l) in enumerate(rank[:20]):
        f.write(f'{i},{s*100 if l else "nan"},{"nan" if l else s*100},{NM[a]} / {NM[b]}\n')
nl = sum(1 for r in rank if r[3])
print("pairs", len(rank), "linked", nl, "linked in top", nl, ":", sum(1 for r in rank[:nl] if r[3]))
print("first unlinked rank", next(i for i, r in enumerate(rank) if not r[3]) + 1, rank[next(i for i, r in enumerate(rank) if not r[3])])
for i, r in enumerate(rank):
    if r[3]: print(i + 1, r)

# ownership map: owner -> brand -> price engine
OWN = {"betvictor": "BVGroup", "betano_uk": "Kaizen Gaming", "livescorebet": "LiveScore Group", "virginbet": "LiveScore Group",
       "grosvenor": "Rank Group", "casumo": "Casumo", "leovegas": "MGM (LeoVegas)", "unibet_uk": "FDJ United",
       "coral": "Entain", "ladbrokes_uk": "Entain", "williamhill": "evoke$^\\dagger$", "sport888": "evoke$^\\dagger$",
       "paddypower": "Flutter", "betfair_sb_uk": "Flutter", "skybet": "Flutter", "betfred_uk": "Betfred",
       "betway": "Super Group", "boylesports": "BoyleSports"}
ENG = {"betvictor": "BVGroup platform", "betano_uk": "BVGroup platform", "livescorebet": "Kambi", "virginbet": "Kambi",
       "grosvenor": "Kambi", "casumo": "Kambi", "leovegas": "Kambi", "unibet_uk": "Kindred in-house",
       "coral": "Entain platform", "ladbrokes_uk": "Entain platform", "williamhill": "evoke platform", "sport888": "evoke platform",
       "paddypower": "Flutter UKI platform", "betfair_sb_uk": "Flutter UKI platform", "skybet": "Flutter UKI platform",
       "betfred_uk": "Betfred Technology", "betway": "Super Group (ex-Apricot)", "boylesports": "not disclosed"}
WEAK = {"casumo", "leovegas", "boylesports"}          # supplier link old, in transition or unknown
WL = {"betano_uk", "virginbet"}                       # white label on the register
SH = {"betvictor", "betano_uk", "livescorebet", "virginbet", "grosvenor", "coral", "ladbrokes_uk", "williamhill",
      "sport888", "paddypower", "betfair_sb_uk", "skybet"}   # in a top-9 data pair
dy = 0.62
import re
def nid(k): return re.sub(r'[^A-Za-z]', '', k)
Y = {b: -i * dy for i, b in enumerate(ORDER)}
def centre(mp):
    c = defaultdict(list)
    for b in ORDER: c[mp[b]].append(Y[b])
    return {k: st.mean(v) for k, v in c.items()}
oy, ey = centre(OWN), centre(ENG)
T = [r"\begin{tikzpicture}[font=\footnotesize,",
     r" own/.style={anchor=east,text=ink}, eng/.style={anchor=west,draw=ink,fill=wash,rounded corners=2pt,inner sep=2.5pt,font=\footnotesize\bfseries},",
     r" br/.style={draw=mute,fill=white,rounded corners=2pt,minimum width=2.5cm,inner sep=2pt},",
     r" sh/.style={br,draw=art,fill=art!8,thick}]"]
for k, y in oy.items(): T.append(rf"\node[own] (o-{nid(k)}) at (0,{y:.3f}) {{{k}}};")
for k, y in ey.items(): T.append(rf"\node[eng] (e-{nid(k)}) at (8.6,{y:.3f}) {{{k}}};")
for b in ORDER:
    sty = "sh" if b in SH else "br"
    T.append(rf"\node[{sty}] ({b}) at (4.3,{Y[b]:.3f}) {{{NM[b]}{r'\,\textcolor{art}{\tiny\textbf{WL}}' if b in WL else ''}}};")
    T.append(rf"\draw[mute!70] (o-{nid(OWN[b])}.east) -- ({b}.west);")
    style = "densely dashed, mute" if b in WEAK else "ink, semithick"
    T.append(rf"\draw[{style}] ({b}.east) -- (e-{nid(ENG[b])}.west);")
T.append(rf"\node[font=\scriptsize\bfseries,text=mute] at (-1.2,{dy*1.3:.2f}) {{OWNER}};")
T.append(rf"\node[font=\scriptsize\bfseries,text=mute] at (4.3,{dy*1.3:.2f}) {{BRAND (UK site)}};")
T.append(rf"\node[font=\scriptsize\bfseries,text=mute,anchor=west] at (8.6,{dy*1.3:.2f}) {{PRICING PLATFORM}};")
T.append(r"\end{tikzpicture}")
open(os.path.join(HERE, "gen", "fig_records_map.tex"), "w").write("\n".join(T) + "\n")
