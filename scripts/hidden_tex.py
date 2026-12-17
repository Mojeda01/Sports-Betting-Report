"""Chapter 12 figures and numbers from the hidden-connections investigation (investigation/out/*.json; no network).
Writes gen/hidden_nums.tex (macros), gen/fig_hidden_map.tex, gen/fig_hidden_funnel.tex, gen/fig_hidden_rounds.tex,
gen/tab_hidden_links.tex, gen/tab_hidden_confirmed.tex. Run investigation/run_all.sh first if the investigation changed."""
import json, math, os, sys
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INV = os.path.join(HERE, "investigation"); sys.path.insert(0, os.path.join(INV, "scripts"))
from groups import linked, KAMBI
from mechanisms import REFINES
V = json.load(open(os.path.join(INV, "out", "verdicts.json"))); P = json.load(open(os.path.join(INV, "out", "pairtests.json")))
H = V["hypotheses"]; pq = V["pair_q"]
W = lambda n, s: open(os.path.join(HERE, "gen", n), "w").write(s)
SHORT = {"livescorebet": "LiveScore", "virginbet": "Virgin", "grosvenor": "Grosvenor", "unibet_uk": "Unibet", "unibet_nl": "Unibet NL",
         "unibet_se": "Unibet SE", "unibet_fr": "Unibet FR", "leovegas": "LeoVegas", "leovegas_se": "LeoVegas SE", "casumo": "Casumo",
         "pmu_fr": "PMU", "coral": "Coral", "ladbrokes_uk": "Ladbrokes", "williamhill": "W.\\,Hill", "sport888": "888sport",
         "betano_uk": "Betano", "betvictor": "BetVictor", "betsson": "Betsson", "nordicbet": "NordicBet", "marathonbet": "Marathon",
         "onexbet": "1xBet", "codere_it": "Codere", "mybookieag": "MyBookie", "everygame": "Everygame", "pinnacle": "Pinnacle",
         "betanysports": "BetAnySports", "betonlineag": "BetOnline", "betfair_ex_uk": "Betfair Ex", "betfair_ex_eu": "Betfair Ex",
         "smarkets": "Smarkets", "matchbook": "Matchbook", "winamax_de": "Winamax DE", "winamax_fr": "Winamax FR", "paddypower": "Paddy Power",
         "skybet": "Sky Bet", "betfair_sb_uk": "Betfair SB", "betway": "Betway", "boylesports": "BoyleSports", "betfred_uk": "Betfred",
         "betclic_fr": "Betclic", "tipico_de": "Tipico", "gtbets": "GTbets", "coolbet": "Coolbet"}
nm = lambda b, r: SHORT.get(b, b) + ("$^{\\textsc{eu}}$" if r == "eu" and b in ("williamhill", "sport888", "matchbook", "betfair_ex_eu") else "")
KAMBI_EXT = set(KAMBI) | {"unibet_nl", "unibet_se", "unibet_fr", "leovegas_se"}
def cls(d):
    if linked(d["a"], d["ra"], d["b"], d["rb"]): return "public"
    if d["a"] in KAMBI_EXT and d["b"] in KAMBI_EXT: return "kambi"
    return "hidden"

# ------------------------------------------------------------------ numbers
conf = [h for h in H if h["verdict"] == "Confirmed"]; new = [h for h in conf if h["id"] not in REFINES]
gates = Counter()
for h in H:
    f = h["failed"] or ""
    g = ("leak" if f.startswith("leakage") else "fdr" if f.startswith("permutation") else "holdout" if f.startswith("holdout") else
         "simpson" if f.startswith("Simpson") else "confounder" if f.startswith("confounder") else "notest" if f else "ok")
    gates[g] += 1
E = [d for k, d in P.items() if pq[k] < 0.05 and d["r"] >= 0.5 and d["p_h1"] is not None and d["p_h1"] < 0.05 and d["r_h1"] >= 0.4]
rounds = sorted({h["round"] for h in H})
newr = {r: sum(1 for h in new if h["round"] == r) for r in rounds}
mac = dict(HidHyp=len(H), HidConf=len(conf), HidNew=len(new), HidRej=len(H) - len(conf), HidRounds=len(rounds), HidFamily=V["family_size"],
           HidPairs=len(P), HidPairsSig=sum(1 for k in pq if pq[k] < 0.05), HidEdges=len(E), HidEdgesHidden=sum(cls(d) == "hidden" for d in E),
           HidEdgesKambi=sum(cls(d) == "kambi" for d in E), HidEdgesPublic=sum(cls(d) == "public" for d in E),
           HidGateFDR=gates["fdr"], HidGateLeak=gates["leak"], HidGateSimpson=gates["simpson"], HidGateHoldout=gates["holdout"],
           HidGateOther=gates["notest"] + gates["confounder"])
W("hidden_nums.tex", "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in mac.items()))

# ------------------------------------------------------------------ the map: strong, replicated links between books
nodes = sorted({(d["a"], d["ra"]) for d in E} | {(d["b"], d["rb"]) for d in E})
par = {n: n for n in nodes}
def find(x):
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
for d in E: par[find((d["a"], d["ra"]))] = find((d["b"], d["rb"]))
comp = defaultdict(list)
for n in nodes: comp[find(n)].append(n)
order = []
for c in sorted(comp.values(), key=lambda c: (-len(c), c)): order += sorted(c, key=lambda n: (n[0] in KAMBI_EXT, n))
N = len(order); R = 5.0; pos = {}
gap = 0.35; tot = N + gap * len(comp); k = 0.0; prev = None
for n in order:
    c = find(n)
    if prev is not None and c != prev: k += gap
    prev = c; a = 90 - 360 * k / tot; pos[n] = a; k += 1
L = ["\\begin{tikzpicture}[corp, x=1cm, y=1cm]",
     f"\\draw[wash, line width=14pt] (0,0) circle ({R});", f"\\draw[mute!30, line width=0.3pt] (0,0) circle ({R - 0.25});",
     "\\foreach \\r in {1.2,2.4} {\\draw[art!12, line width=0.5pt] (0,0) circle (\\r);}",
     "\\node[font=\\sffamily\\tiny\\bfseries, text=art!60, align=center] at (0,0) {SHARED\\\\DEVIATIONS};"]
STY = {"public": "ink!45", "kambi": "ink!70, dashed", "hidden": "art"}
for d in sorted(E, key=lambda d: ["public", "kambi", "hidden"].index(cls(d))):
    a1, a2 = pos[(d["a"], d["ra"])], pos[(d["b"], d["rb"])]
    w = 0.3 + 2.4 * (d["r"] - 0.5) / 0.5
    L.append(f"\\draw[{STY[cls(d)]}, line width={w:.2f}pt, opacity=0.9] ({a1}:{R - 0.3}) .. controls ({a1}:{R * 0.35}) and ({a2}:{R * 0.35}) .. ({a2}:{R - 0.3});")
for n in order:
    a = pos[n]; hid = any(cls(d) == "hidden" and n in ((d["a"], d["ra"]), (d["b"], d["rb"])) for d in E)
    col = "art" if hid else "ink"
    L.append(f"\\fill[{col}] ({a}:{R - 0.3}) circle (2.3pt); \\draw[white, line width=0.6pt] ({a}:{R - 0.3}) circle (2.3pt);")
    anc = "west" if math.cos(math.radians(a)) >= 0 else "east"; rot = a if anc == "west" else a + 180
    L.append(f"\\node[font=\\sffamily\\scriptsize{'\\bfseries' if hid else ''}, text={col}, anchor={anc}, rotate={rot:.1f}, inner sep=1pt] at ({a}:{R + 0.05}) {{{nm(*n)}}};")
L += ["\\begin{scope}[shift={(-7.6,-6.4)}, font=\\sffamily\\scriptsize]",
      "\\draw[ink!45, line width=1pt] (0,0) -- (0.7,0); \\node[anchor=west] at (0.8,0) {public link (owner, platform, same brand, exchanges)};",
      "\\draw[ink!70, dashed, line width=1pt] (0,-0.4) -- (0.7,-0.4); \\node[anchor=west] at (0.8,-0.4) {Kambi books outside the UK (consistent, not in our public map)};",
      "\\draw[art, line width=1.6pt] (0,-0.8) -- (0.7,-0.8); \\node[anchor=west, text=art] at (0.8,-0.8) {\\textbf{no public link known to us}};",
      "\\node[anchor=west, text=mute] at (8.9,-0.4) {line width = correlation, from 0.5 to 1};",
      "\\end{scope}", "\\end{tikzpicture}"]
W("fig_hidden_map.tex", "\n".join(L) + "\n")

# ------------------------------------------------------------------ funnel of the falsification gates
steps = [("hypotheses", len(H), "ink"), ("leakage / tautology", -gates["leak"], "mute"), ("null + FDR", -gates["fdr"], "mute"),
         ("holdout", -gates["holdout"], "mute"), ("Simpson", -gates["simpson"], "mute"), ("other", -(gates["notest"] + gates["confounder"]), "mute"),
         ("confirmed", len(conf), "art")]
L = ["\\begin{tikzpicture}[corp, x=1cm, y=1cm]"]; left = len(H); sc = 6.6 / len(H); y = 0
for i, (lab, v, col) in enumerate(steps):
    y = -i * 0.55
    if i == 0 or lab == "confirmed":
        w = abs(v) * sc
        L.append(f"\\fill[{col}] (0,{y}) rectangle ({w:.2f},{y - 0.38});")
        L.append(f"\\node[anchor=west, font=\\sffamily\\scriptsize\\bfseries, text=white] at (0.08,{y - 0.19}) {{{abs(v)}}};")
    else:
        w0 = left * sc; left += v; w1 = left * sc
        L.append(f"\\fill[wash] (0,{y}) rectangle ({w1:.2f},{y - 0.38}); \\fill[art!25] ({w1:.2f},{y}) rectangle ({w0:.2f},{y - 0.38});")
        L.append(f"\\node[anchor=west, font=\\sffamily\\tiny, text=art] at ({w0 + 0.05:.2f},{y - 0.19}) {{$-${-v}}};")
    L.append(f"\\node[anchor=east, font=\\sffamily\\scriptsize] at (-0.1,{y - 0.19}) {{{lab}}};")
L.append("\\end{tikzpicture}")
W("fig_hidden_funnel.tex", "\n".join(L) + "\n")

# ------------------------------------------------------------------ new survivors per round
coords = " ".join(f"({r},{newr[r]})" for r in rounds); tested = " ".join(f"({r},{sum(1 for h in H if h['round'] == r)})" for r in rounds)
W("fig_hidden_rounds.tex", f"""\\begin{{tikzpicture}}
\\begin{{axis}}[width=0.5\\linewidth, height=4.6cm, ybar=0pt, bar width=7pt, xtick={{{','.join(map(str, rounds))}}}, ymin=0,
  xlabel={{search round}}, ylabel={{hypotheses}}, axis lines=left, tick label style={{font=\\scriptsize}}, label style={{font=\\scriptsize}},
  legend style={{font=\\tiny, draw=none, at={{(0.5,-0.42)}}, anchor=north, legend columns=2}}, enlarge x limits=0.08]
\\addplot[fill=wash, draw=mute] coordinates {{{tested}}};
\\addplot[fill=art, draw=art] coordinates {{{coords}}};
\\legend{{tested, new survivors}}
\\end{{axis}}
\\end{{tikzpicture}}
""")

# ------------------------------------------------------------------ tables
hid = sorted([d for d in E if cls(d) == "hidden"], key=lambda d: -d["r"])
rows = []
for d in hid:
    rows.append(f"{nm(d['a'], d['ra'])} & {nm(d['b'], d['rb'])} & {d['r']:.2f} & {d['r_h0']:.2f} & {d['r_h1']:.2f} & {d['r_adj']:.2f} & {pq[f'{d['a']}@{d['ra']}|{d['b']}@{d['rb']}']:.3f}\\\\")
W("tab_hidden_links.tex", "\\begin{tabular}{llrrrrr}\\toprule\nBook & Book & $r$ & discovery & confirmation & adjusted & $q$\\\\\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\\end{tabular}\n")
def f3(x):
    if x is None: return "–"
    return "0.000" if abs(x) < 5e-4 else (f"{x:.0f}" if abs(x) >= 100 else f"{x:.3f}")
rows = []
for h in conf:
    eff = h["effect"]; nul = h["null"][0]
    rows.append(f"{h['id']} & {h['title'].replace('&', '\\&').replace('%', '\\%').replace('_', '\\_')} & {f3(eff)} & {f3(nul)} & {h['q']:.3f} & {f3(h['conf'])} & "
                f"{'ref.\\ ' + REFINES[h['id']] if h['id'] in REFINES else 'new'}\\\\")
W("tab_hidden_confirmed.tex", "\\begin{longtable}{>{\\raggedright\\arraybackslash}p{0.7cm}>{\\raggedright\\arraybackslash}p{6.9cm}rrrrl}\\toprule\n"
  "id & finding & effect & null & $q$ & holdout & \\\\\\midrule\\endhead\\bottomrule\\endfoot\n" + "\n".join(rows) + "\n\\end{longtable}\n")
print(mac)
