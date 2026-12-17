import json
import os; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # run from the report root
d = json.load(open("results/direction.json"))
N = {"betano_uk": "Betano", "betvictor": "BetVictor", "livescorebet": "LiveScore", "virginbet": "Virgin", "unibet_nl": "Unibet NL",
     "unibet_se": "Unibet SE", "williamhill": "William Hill", "sport888": "888sport", "coral": "Coral", "ladbrokes_uk": "Ladbrokes",
     "paddypower": "Paddy Power", "skybet": "Sky Bet", "betfair_sb_uk": "Betfair SB", "grosvenor": "Grosvenor",
     "leovegas_se": "LeoVegas SE", "onexbet": "1xBet", "marathonbet": "Marathonbet", "betsson": "Betsson", "nordicbet": "NordicBet",
     "betfred_uk": "Betfred", "boylesports": "BoyleSports", "betway": "Betway", "casumo": "Casumo", "leovegas": "LeoVegas",
     "unibet_uk": "Unibet UK", "pinnacle": "Pinnacle", "tipico_de": "Tipico", "winamax_fr": "Winamax FR", "betclic_fr": "Betclic"}
rows = list(d.items())
with open("gen/fig_mistakes.dat", "w") as f:
    f.write("i label same afirst bfirst solo\n")
    for i, (k, v) in enumerate(reversed(rows)):
        a, b = k.split("|"); s = v["shared"]
        lab = ("{\\color{mute}comparison: " if v["control"] else "{") + f"{N[a]} / {N[b]}" + "}"
        f.write(f"{i} {{{lab}}} {s['same']} {s['a_first']} {s['b_first']} {s['solo_a'] + s['solo_b']}\n")
# stamps + outages table
L = [r"\begin{tabular}{@{}lrrrrr@{}}\toprule & \multicolumn{2}{c}{\texttt{last\_update} gap, identical prices} & \multicolumn{3}{c}{Outages (missing from a snapshot)}\\\cmidrule(lr){2-3}\cmidrule(l){4-6}",
     r"Pair (A / B) & median & P90 & both & only A & only B\\\midrule"]
for k, v in rows:
    a, b = k.split("|"); s = v["stamps_ident"]; o = v["outages"]
    if v["control"] and k not in ("betway|casumo", "betfred_uk|boylesports", "betfred_uk|williamhill"): continue
    if k == "betway|casumo": L.append(r"\midrule")
    st_ = f"{s['med_abs']:.0f}\\,s & {s['p90_abs']:.0f}\\,s" if s and s["n"] >= 30 else r"\multicolumn{2}{c}{too few}"
    name = ("\\textit{comparison:} " if v["control"] else "") + f"{N[a]} / {N[b]}"
    L.append(f"{name} & {st_} & {o['both']} & {o['only_a']} & {o['only_b']}\\\\")
L.append(r"\bottomrule\end{tabular}")
open("gen/tab_direction.tex", "w").write("\n".join(L))
print("ok")
