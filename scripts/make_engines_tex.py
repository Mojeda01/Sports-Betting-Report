#!/usr/bin/env python3
"""engines.json -> TikZ/pgfplots snippets for the shared-engines section."""
import json, statistics as st
import os; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # run from the report root
s = json.load(open("results/engines.json")); P = s["pairs"]; O = s["owner"]
def pr(a, b): return P.get(f"{a}|{b}") or P.get(f"{b}|{a}")
def esc(b): return b.replace("_", r"\_")
SHORT = {"betano_uk": "Betano", "betfair_sb_uk": "Betfair SB", "betfred_uk": "Betfred", "betvictor": "BetVictor",
         "betway": "Betway", "boylesports": "BoyleSports", "casumo": "Casumo", "coral": "Coral", "grosvenor": "Grosvenor",
         "ladbrokes_uk": "Ladbrokes", "leovegas": "LeoVegas", "livescorebet": "LiveScore Bet", "paddypower": "Paddy Power",
         "skybet": "Sky Bet", "sport888": "888sport", "unibet_uk": "Unibet UK", "virginbet": "Virgin Bet",
         "williamhill": "William Hill", "unibet_nl": "Unibet NL", "unibet_se": "Unibet SE", "unibet_fr": "Unibet FR",
         "leovegas_se": "LeoVegas SE", "pmu_fr": "PMU", "betclic_fr": "Betclic", "winamax_fr": "Winamax FR",
         "winamax_de": "Winamax DE", "betsson": "Betsson", "nordicbet": "NordicBet", "marathonbet": "Marathonbet",
         "onexbet": "1xBet", "pinnacle": "Pinnacle", "betonlineag": "BetOnline", "mybookieag": "MyBookie",
         "tipico_de": "Tipico", "codere_it": "Codere", "coolbet": "Coolbet", "gtbets": "GTbets"}
def nm(b): return SHORT.get(b, esc(b))

# --- heatmap (UK) as TikZ squares, coloured by identity
def heat(order, fname, size=0.42, key="ident"):
    L = [r"\begin{tikzpicture}[x=%.2fcm,y=-%.2fcm]" % (size, size)]
    n = len(order)
    for i, a in enumerate(order):
        for j, b in enumerate(order):
            v = 100 if a == b else (pr(a, b)[key] or 0) * 100
            L.append(r"\fill[art!%d] (%d,%d) rectangle +(1,1);" % (round(v), j, i))
            if a != b and v >= 50:
                L.append(r"\node[font=\tiny,text=%s] at (%.1f,%.1f) {%d};" % ("white" if v > 70 else "ink", j + .5, i + .5, round(v)))
        L.append(r"\node[anchor=east,font=\scriptsize] at (-0.1,%.1f) {%s};" % (i + .5, nm(a)))
        L.append(r"\node[anchor=north east,rotate=50,font=\scriptsize,inner sep=1pt] at (%.2f,%.2f) {%s};" % (i + .75, n + 0.12, nm(a)))
    L.append(r"\draw[mute!40] (0,0) rectangle (%d,%d);" % (n, n))
    for k in range(10):
        L.append(r"\fill[art!%d] (%.1f,%.2f) rectangle +(0.6,0.5);" % (100 - k * 11, n + 0.6, k * 0.5))
    L.append(r"\node[anchor=west,font=\tiny] at (%.1f,0.25) {100\%%};" % (n + 1.25))
    L.append(r"\node[anchor=west,font=\tiny] at (%.1f,4.75) {0\%%};" % (n + 1.25))
    L.append(r"\end{tikzpicture}")
    open(fname, "w").write("\n".join(L))
heat(s["s5"]["order"], "gen/fig_heat_uk.tex")
import itertools
def link(bs, key):
    d = lambda a, b: 1 - (pr(a, b)[key] or 0)
    cl = [[b] for b in bs]
    while len(cl) > 1:
        i, j = min(itertools.combinations(range(len(cl)), 2), key=lambda p: st.mean(d(a, b) for a in cl[p[0]] for b in cl[p[1]]))
        cl[i] = cl[i] + cl[j]; del cl[j]
    return cl[0]
heat(link(s["s5"]["eu_order"], "fair_same"), "gen/fig_heat_eu.tex", 0.36, "fair_same")

# --- dendrogram (UK)
def dendro(order, merges, books, fname, w=0.62, h=5.0):
    x = {}; y = {}
    for i, b in enumerate(books): x[i] = order.index(b); y[i] = 0
    L = [r"\begin{tikzpicture}[x=%.2fcm,y=%.2fcm]" % (w, h)]
    for i, j, d, nid in merges:
        col = "art" if d <= 0.5 else "mute"
        L.append(r"\draw[%s,thick] (%.2f,%.3f) |- (%.2f,%.3f) -| (%.2f,%.3f);" % (col, x[i], y[i], (x[i] + x[j]) / 2, d, x[j], y[j]))
        x[nid] = (x[i] + x[j]) / 2; y[nid] = d
    for k, b in enumerate(order):
        L.append(r"\node[anchor=east,rotate=60,font=\scriptsize] at (%d,-0.02) {%s};" % (k, nm(b)))
    L.append(r"\draw[art,dashed] (-0.5,0.5) -- (%d.5,0.5) node[right,font=\tiny,text=art] {50\%% identical};" % (len(order) - 1))
    L.append(r"\draw[->,mute] (-0.8,0) -- (-0.8,1.02) node[above,font=\tiny,text=mute] {distance};")
    for t in (0, .25, .5, .75, 1):
        L.append(r"\node[left,font=\tiny,text=mute] at (-0.8,%.2f) {%.2f};" % (t, t))
    L.append(r"\end{tikzpicture}")
    open(fname, "w").write("\n".join(L))
dendro(s["s5"]["order"], s["s5"]["merges"], s["s5"]["books"], "gen/fig_dendro_uk.tex")

# --- scatter: exact identity vs agreement after removing margins (all sportsbook pairs)
pts = []; lab = []
named = {("betano_uk", "betvictor"), ("livescorebet", "virginbet"), ("unibet_nl", "unibet_se"), ("sport888", "williamhill"),
         ("coral", "ladbrokes_uk"), ("paddypower", "skybet"), ("marathonbet", "onexbet"), ("betsson", "nordicbet"),
         ("grosvenor", "livescorebet"), ("betonlineag", "pinnacle"), ("leovegas_se", "unibet_se")}
for k, p in P.items():
    a, b = k.split("|")
    if p.get("fair_same") is None: continue
    same = O.get(a) == O.get(b)
    pts.append((p["ident"] * 100, p["fair_same"] * 100, same))
    if (a, b) in named or (b, a) in named: lab.append((p["ident"] * 100, p["fair_same"] * 100, f"{nm(a)}/{nm(b)}"))
with open("gen/fig_scatter.dat", "w") as f:
    f.write("x y g\n")
    for x_, y_, g in pts: f.write(f"{x_:.2f} {y_:.2f} {int(g)}\n")
POS0 = {"Betano/BetVictor": "left", "Unibet NL/Unibet SE": "left", "LiveScore Bet/Virgin Bet": "below left",
       "Marathonbet/1xBet": "right", "Betsson/NordicBet": "right", "888sport/William Hill": "above",
       "Coral/Ladbrokes": "below", "Paddy Power/Sky Bet": "above", "Grosvenor/LiveScore Bet": "right",
       "BetOnline/Pinnacle": "right", "LeoVegas SE/Unibet SE": "right"}
POS = {"Betano/BetVictor": (78, 90), "Unibet NL/Unibet SE": (78, 101), "LiveScore Bet/Virgin Bet": (78, 79),
       "Marathonbet/1xBet": None, "Betsson/NordicBet": None, "888sport/William Hill": None, "Coral/Ladbrokes": None,
       "Paddy Power/Sky Bet": None, "Grosvenor/LiveScore Bet": None, "BetOnline/Pinnacle": None, "LeoVegas SE/Unibet SE": None}
with open("gen/fig_scatter_labels.tex", "w") as f:
    for x_, y_, t in lab:
        q = POS.get(t)
        if q:
            f.write(r"\draw[mute,very thin] (axis cs:%.1f,%.1f) -- (axis cs:%.1f,%.1f);" % (x_, y_, q[0], q[1]) + "\n")
            f.write(r"\node[font=\tiny,anchor=east,inner sep=1.5pt,fill=white,text=ink] at (axis cs:%.1f,%.1f) {%s};" % (q[0], q[1], t) + "\n")
        else:
            f.write(r"\node[font=\tiny,%s,inner sep=2pt,text=ink] at (axis cs:%.1f,%.1f) {%s};" % (POS0.get(t, "right"), x_, y_, t) + "\n")

# --- disagreement by hours to kick-off for the clone/overlay pairs
order_h = [">72h", "24-72h", "6-24h", "<6h"]
with open("gen/fig_hours.dat", "w") as f:
    f.write("i " + " ".join(k.replace("|", "-") for k in s["s4"]) + "\n")
    for i, h in enumerate(order_h):
        f.write(f"{i} " + " ".join(f"{(s['s4'][k]['by_hours'].get(h, [0,0,0])[2] or 0)*100:.2f}" for k in s["s4"]) + "\n")
print("ok")
