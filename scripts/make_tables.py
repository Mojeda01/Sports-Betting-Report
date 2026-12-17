import json
import os; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # run from the report root
s = json.load(open("results/stats.json"))
EX = {"betfair_ex_uk", "betfair_ex_eu", "smarkets", "matchbook"}
NAMES = {"betano_uk": "Betano", "betfair_sb_uk": "Betfair Sportsbook", "betfred_uk": "Betfred", "betvictor": "BetVictor",
 "betway": "Betway", "boylesports": "BoyleSports", "casumo": "Casumo", "coral": "Coral", "grosvenor": "Grosvenor",
 "ladbrokes_uk": "Ladbrokes", "leovegas": "LeoVegas", "livescorebet": "LiveScore Bet", "paddypower": "Paddy Power",
 "skybet": "Sky Bet", "sport888": "888sport", "unibet_uk": "Unibet UK", "virginbet": "Virgin Bet", "williamhill": "William Hill",
 "unibet_nl": "Unibet NL", "unibet_se": "Unibet SE", "unibet_fr": "Unibet FR", "leovegas_se": "LeoVegas SE", "pmu_fr": "PMU",
 "betclic_fr": "Betclic", "winamax_fr": "Winamax FR", "winamax_de": "Winamax DE", "betsson": "Betsson", "nordicbet": "NordicBet",
 "marathonbet": "Marathonbet", "onexbet": "1xBet", "pinnacle": "Pinnacle", "betonlineag": "BetOnline", "mybookieag": "MyBookie",
 "tipico_de": "Tipico", "codere_it": "Codere", "coolbet": "Coolbet", "gtbets": "GTbets", "betanysports": "BetAnySports",
 "everygame": "Everygame", "betfair_ex_uk": "Betfair Exchange UK", "betfair_ex_eu": "Betfair Exchange EU",
 "smarkets": "Smarkets", "matchbook": "Matchbook"}
def nm(b): return NAMES.get(b, b.replace("_", r"\_"))
def n(b): return nm(b) + (r"$^\dagger$" if b in EX else "")
out = {}
# s1 longtable
L = [r"\begin{longtable}{@{}lrrrrr@{}}\toprule Bookmaker & Prices & Mean OR & Median OR & Mark-up, favourite & Mark-up, longshot\\\midrule\endhead\bottomrule\endfoot"]
for b, k, m, md, f, l in s["s1"]["table"]:
    L.append(f"{n(b)} & {k:,} & {m:.2f}\\% & {md:.2f}\\% & {f:.2f}\\% & {l:.2f}\\%\\\\")
L.append(r"\end{longtable}"); out["t1"] = "\n".join(L)
with open("gen/fig_or.dat", "w") as f:
    f.write("i book mean fav long\n")
    for i, r in enumerate(reversed(s["s1"]["table"])):
        f.write(f"{i} {{{nm(r[0])}}} {r[2]:.3f} {r[4]:.3f} {r[5]:.3f}\n")
out["orticks"] = ",".join(r[0].replace("_", r"\_") for r in reversed(s["s1"]["table"]))
# s2
t = s["s2"]["table"]; c = s["s2"]["consensus"]
L = [r"\begin{tabular}{@{}rlrrr@{}}\toprule Rank & Bookmaker & Matches & Log-loss (nats) & Brier score\\\midrule"]
rows = list(enumerate(t, 1))
for i, (b, k, ll, br) in rows[:8]: L.append(f"{i} & {n(b)} & {k} & {ll:.4f} & {br:.4f}\\\\")
L.append(r"\midrule & \textit{Market consensus} & " + f"{c[0]} & {c[1]:.4f} & {c[2]:.4f}\\\\\\midrule")
for i, (b, k, ll, br) in rows[-5:]: L.append(f"{i} & {n(b)} & {k} & {ll:.4f} & {br:.4f}\\\\")
L.append(r"\midrule & \textit{Pure guess (1/3 each)} & 60 & 1.0986 & 0.6667\\\bottomrule\end{tabular}"); out["t2"] = "\n".join(L)
# s3
L = [r"\begin{longtable}{@{}lrrrrr@{}}\toprule Bookmaker & Moves & Followed & Stamp lag, median (s) & P90 (s) & Caught up later\\\midrule\endhead\bottomrule\endfoot"]
for r in sorted(s["s3"]["table"], key=lambda r: -r[7]):
    if r[8] < 100: continue
    fu = f"{r[5]:.0f}\\% ({r[6]})" if r[5] is not None and r[6] >= 10 else "--"
    L.append(f"{n(r[0])} & {r[8]} & {r[7]:.0f}\\% & {r[2]:+.0f} & {r[3]:+.0f} & {fu}\\\\")
L.append(r"\end{longtable}"); out["t3"] = "\n".join(L)
# s4
L = [r"\begin{tabular}{@{}lrrrr@{}}\toprule Time before kick-off & Price pairs & Mean CLV & Favourite & Other outcomes\\\midrule"]
for lab, k, a, fa, d in s["s4"]:
    if a is None: L.append(f"{lab} & 0 & \\multicolumn{{3}}{{c}}{{no snapshots}}\\\\"); continue
    L.append(f"{lab} & {k:,} & {a:+.2f}\\% & {fa:+.2f}\\% & {d:+.2f}\\%\\\\")
L.append(r"\bottomrule\end{tabular}"); out["t4"] = "\n".join(L)
# s5
L = [r"\begin{tabular}{@{}lrrr@{}}\toprule Bookmaker & Prices & Share with EV$>0$ & P99 EV\\\midrule"]
for b, k, sh, p99 in s["s5"]["table"][:12]: L.append(f"{n(b)} & {k:,} & {sh:.1f}\\% & {p99:+.2f}\\%\\\\")
L.append(r"\midrule \multicolumn{4}{@{}l}{\footnotesize\textit{\dots{} the remaining 31 books: between 0\% and 1.2\%}}\\")
L.append(r"\bottomrule\end{tabular}"); out["t5"] = "\n".join(L)
for k, v in out.items(): open(f"gen/tab_{k}.tex", "w").write(v + "\n")
print("ok")
