#!/usr/bin/env python3
"""Turn chaos.csv / curves.csv into report data: return periods (years) by loss, thresholds A/B, heat map, EVT check."""
import csv, json, math, os
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE)
MDY = 29 / 52 * 365          # matchdays per year at the data's pace
C = {r["name"]: r for r in csv.DictReader(open(os.path.join(HERE, "chaos.csv")))}
cur = list(csv.reader(open(os.path.join(HERE, "curves.csv"))))
grid = [float(x) for x in cur[0][1:]]; K = {r[0]: [float(x) for x in r[1:]] for r in cur[1:]}
def years(p): return 1 / (p * MDY) if p > 0 else float("nan")
lines = ["equal|base", "equal|fav0.075", "equal|rho0.20", "fan|base", "fan|chalk0.075", "fan|rho0.20"]
with open(os.path.join(UP, "gen", "fig_chaos_rp.dat"), "w") as f:
    f.write("loss " + " ".join(l.replace("|", "_").replace(".", "") for l in lines) + "\n")
    for i, g in enumerate(grid):
        f.write(f"{g:.0f} " + " ".join(f"{years(K[l][i]):.5g}" if K[l][i] > 0 else "nan" for l in lines) + "\n")
def rl(name, T):
    """return level for T years from the GPD fit"""
    r = C[name]; u, pu, xi, s = float(r["u999"]), float(r["pu"]), float(r["xi"]), float(r["sigma"])
    p = 1 / (T * MDY)
    if pu <= 0 or s <= 0: return None
    return u + s / xi * ((p / pu) ** (-xi) - 1) if abs(xi) > 1e-6 else u - s * math.log(p / pu)
def emp_rl(name, T):
    p = 1 / (T * MDY); c = K[name]
    for i in range(len(grid) - 1):
        if c[i] >= p >= c[i + 1] and c[i + 1] > 0:   # log-linear interpolation
            a = (math.log(c[i]) - math.log(p)) / (math.log(c[i]) - math.log(c[i + 1])); return grid[i] + a * (grid[i + 1] - grid[i])
    return None
tab = []
for name, label in [("equal|base", "Equal stakes, independent"), ("equal|draw0.075", "Equal, draws +7.5pp"),
                    ("equal|fav0.075", "Equal, favourites $-$7.5pp"), ("equal|rho0.10", "Equal, correlation 0.10"),
                    ("equal|rho0.30", "Equal, correlation 0.30"), ("fan|base", "Favourite-heavy, independent"),
                    ("fan|chalk0.075", "Fav.-heavy, favourites +7.5pp"), ("fan|rho0.10", "Fav.-heavy, correlation 0.10"),
                    ("fan|rho0.30", "Fav.-heavy, correlation 0.30")]:
    r = C[name]
    tab.append(dict(label=label, ev=float(r["ev_matchday"]), pA=float(r["pA"]), pB=float(r["pB"]),
                    yA=years(float(r["pA"])), yB=years(float(r["pB"])), rl10=rl(name, 10), rl10e=emp_rl(name, 10),
                    rl100=rl(name, 100), xi=float(r["xi"])))
heat = {}
for r in C.values():
    if r["name"].startswith("heat|"):
        _, lam, rho = r["name"].split("|"); heat[f"{float(lam):.2f}|{float(rho):.2f}"] = float(r["pA"])
json.dump(dict(mdy=MDY, table=tab, heat=heat), open(os.path.join(UP, "results", "chaos_sim.json"), "w"), indent=1)
for t in tab: print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in t.items()})
# heat map tex: chance a matchday loses more than 10% of capital, per year (expected number of such days)
L = [r"\begin{tikzpicture}[x=0.95cm,y=0.62cm]"]
lams = [0.0, 0.25, 0.5, 0.75, 1.0]; rhos = [0.0, 0.05, 0.1, 0.15, 0.2, 0.3]
for yi, lam in enumerate(lams):
    for xi_, rho in enumerate(rhos):
        v = heat[f"{lam:.2f}|{rho:.2f}"] * MDY
        L.append(rf"\fill[art!{min(100, round(v * 6))}!white] ({xi_},{yi}) rectangle ++(1,1);")
        L.append(rf"\node[font=\scriptsize,text={'white' if v > 9 else 'ink'}] at ({xi_+.5},{yi+.5}) {{{v:.1f}}};")
    L.append(rf"\node[anchor=east,font=\scriptsize] at (-0.05,{yi+.5}) {{{lam:.2f}}};")
for xi_, rho in enumerate(rhos): L.append(rf"\node[font=\scriptsize] at ({xi_+.5},-0.4) {{{rho:.2f}}};")
L.append(r"\node[font=\scriptsize] at (3,-1.1) {correlation of results within a matchday, $\rho$};")
L.append(r"\node[font=\scriptsize,rotate=90] at (-1.3,2.5) {stake on the favourite, $\lambda$};")
L.append(r"\end{tikzpicture}")
open(os.path.join(UP, "gen", "fig_chaos_heat.tex"), "w").write("\n".join(L) + "\n")
