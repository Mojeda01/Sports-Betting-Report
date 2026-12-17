#!/usr/bin/env python3
"""Summarise results.csv from booksim: acceptance thresholds, heat-map data, break-even with sharper money (analytic).
Writes ../tab_sim_thresh.tex, ../fig_sim_heat_random.tex, ../fig_sim_heat_informed.tex, ../fig_sim_be.dat, ../sim.json"""
import csv, json, os
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE)
R = list(csv.DictReader(open(os.path.join(HERE, "results.csv"))))
M, S = 0.06, 900.0
def cell(reg, lam, beta, N):
    return next(r for r in R if r["regime"] == reg and float(r["lam"]) == lam and abs(float(r["beta"]) - beta) < 1e-9 and int(r["N"]) == N)
BETAS = [b / 10 for b in range(11)]; LAMS = [0.25, 0.5, 0.75, 1.0]
def max_unbal(reg, lam, N, test):
    """largest unbalanced share (1-beta) on the 10% grid that passes `test` (monotone search from beta=0 upwards)"""
    for b in BETAS:
        if test(cell(reg, lam, b, N)): return round(1 - b, 1)
    return None
tests = {"ev": lambda r: float(r["ev_book"]) > 0, "loss5": lambda r: float(r["ploss"]) < 0.05,
         "ruin1_30k": lambda r: float(r["ruin_30000"]) < 0.01}
out = {"books": sum(int(r["books"]) for r in R), "cells": len(R)}
T = {}
for reg in ("random", "informed"):
    for lam in LAMS:
        for N in (380, 3800, 38000):
            T[f"{reg}|{lam}|{N}"] = {k: max_unbal(reg, lam, N, t) for k, t in tests.items()}
out["thresholds"] = T
# sharper money (analytic, exact expected values): truth = p_e + kappa (p_l - p_e), clipped and renormalised
ms = [[float(x) for x in l.split(",")[1:7]] for l in open(os.path.join(HERE, "matches.csv")).read().split("\n")[1:] if l]
def ev_unbal(lam, kappa):
    tot = 0
    for r in ms:
        pe, pl = r[:3], r[3:]
        tr = [max(1e-6, pe[i] + kappa * (pl[i] - pe[i])) for i in range(3)]; z = sum(tr); tr = [x / z for x in tr]
        k = max(range(3), key=lambda i: pl[i] - pe[i])
        w = [(1 - lam) * pe[i] + lam * (i == k) for i in range(3)]
        tot += sum(tr[i] * (S - S * w[i] / (pe[i] * (1 + M))) for i in range(3))
    return tot / len(ms)
evb = S * M / (1 + M)
# table: max share of unbalanced books, N=380 (a season) and N=38000
L = [r"\begin{tabular}{@{}llccccc@{}}\toprule",
     r" & & Positive & \multicolumn{2}{c}{Losing season $<$5\%} & \multicolumn{2}{c}{Ruin $<$1\%, \pounds30k capital}\\\cmidrule(lr){4-5}\cmidrule(l){6-7}",
     r"Money & Skew $\lambda$ & expected profit & 380 books & 38,000 books & 380 books & 38,000 books\\\midrule"]
def fmt(x): return "none" if x is None else f"{x*100:.0f}\\%" if abs(x*100-round(x*100))<1e-9 else f"{x*100:.1f}\\%"
for reg in ("random", "informed"):
    for lam in LAMS:
        a, c = T[f"{reg}|{lam}|380"], T[f"{reg}|{lam}|38000"]
        exact = 1.0 if reg == "random" else min(1.0, evb / (evb - ev_unbal(lam, 1))) if ev_unbal(lam, 1) < 0 else 1.0
        L.append(f"{'Random' if reg=='random' else 'Informed'} & {lam:.2f} & {fmt(round(exact, 3))} & {fmt(a['loss5'])} & {fmt(c['loss5'])} & {fmt(a['ruin1_30k'])} & {fmt(c['ruin1_30k'])}\\\\")
    if reg == "random": L.append(r"\midrule")
L.append(r"\bottomrule\end{tabular}")
open(os.path.join(UP, "gen", "tab_sim_thresh.tex"), "w").write("\n".join(L) + "\n")

# heat maps: chance of a losing season, N=380, beta (x) by lambda (y)
for reg in ("random", "informed"):
    H = [r"\begin{tikzpicture}[x=0.62cm,y=0.62cm]"]
    for yi, lam in enumerate(LAMS):
        for xi, b in enumerate(BETAS):
            v = float(cell(reg, lam, b, 380)["ploss"]) * 100
            H.append(rf"\fill[art!{min(100, round(v * 1.8))}!white] ({xi},{yi}) rectangle ++(1,1);")
            H.append(rf"\node[font=\tiny,text={'white' if v > 30 else 'ink'}] at ({xi+.5},{yi+.5}) {{{v:.0f}}};")
        H.append(rf"\node[anchor=east,font=\scriptsize] at (-0.1,{yi+.5}) {{{lam:.2f}}};")
    for xi, b in enumerate(BETAS):
        H.append(rf"\node[font=\scriptsize] at ({xi+.5},-0.4) {{{round((1-b)*100)}}};")
    H.append(rf"\node[font=\scriptsize] at (5.5,-1.1) {{share of unbalanced books, \%}};")
    H.append(rf"\node[font=\scriptsize,rotate=90] at (-1.6,2) {{skew $\lambda$}};")
    H.append(rf"\node[font=\small\bfseries,anchor=south] at (5.5,4.15) {{{'Random money' if reg=='random' else 'Informed money'}}};")
    H.append(r"\end{tikzpicture}")
    open(os.path.join(UP, "gen", f"fig_sim_heat_{reg}.tex"), "w").write("\n".join(H) + "\n")

be = {}
with open(os.path.join(UP, "gen", "fig_sim_be.dat"), "w") as f:
    f.write("kappa ev1 ev075 ev05\n")
    for kk in range(0, 41):
        kappa = kk / 10
        e1, e75, e5 = ev_unbal(1, kappa), ev_unbal(.75, kappa), ev_unbal(.5, kappa)
        f.write(f"{kappa:.1f} {e1:.3f} {e75:.3f} {e5:.3f}\n")
for kappa in (1, 2, 3, 4):
    row = {}
    for lam in (0.5, 0.75, 1.0):
        eu = ev_unbal(lam, kappa)
        row[lam] = dict(ev_unbal=eu, max_unbal_share=1.0 if eu >= 0 else evb / (evb - eu))
    be[kappa] = row
out["ev_balanced"] = evb; out["sharper"] = be
json.dump(out, open(os.path.join(UP, "results", "sim.json"), "w"), indent=1)
print(json.dumps({k: out[k] for k in ("books", "cells", "ev_balanced")}))
for k, v in T.items(): print(k, v)
for k, v in be.items(): print("kappa", k, {l: (round(x["ev_unbal"], 1), round(x["max_unbal_share"] * 100, 1)) for l, x in v.items()})
