"""Bundle real simulator inputs and C++ reference outputs into data.js (so index.html runs from file://).
Run: python3 build_data.py  (reads ../matches.csv ../matchdays.csv ../results.csv ../chaos.csv ../curves.csv)"""
import csv, json, os
from collections import OrderedDict
H = os.path.dirname(os.path.abspath(__file__)); S = os.path.dirname(H)
rd = lambda f: list(csv.DictReader(open(os.path.join(S, f))))
matches = [[[float(r[f"pe{i}"]) for i in range(3)], [float(r[f"pl{i}"]) for i in range(3)]] for r in rd("matches.csv")]
days = OrderedDict()
for r in rd("matchdays.csv"): days.setdefault(r["day"], []).append([float(r["p_fav"]), float(r["p_draw"]), float(r["p_dog"])])
res = {(r["regime"], r["lam"], r["beta"], r["N"]): r for r in rd("results.csv")}
ch = {r["name"]: r for r in rd("chaos.csv")}
cv = rd("curves.csv"); grid = [int(k) for k in cv[0] if k != "name"]
curves = {r["name"]: [float(r[str(g)]) for g in grid] for r in cv if r["name"] in ("equal|base", "equal|rho0.30")}
ref = dict(ruin30k=float(res[("random", "0.75", "0.0", "380")]["ruin_30000"]),
           ruin10k=float(res[("random", "0.75", "0.0", "380")]["ruin_10000"]),
           ploss=float(res[("random", "0.75", "0.0", "380")]["ploss"]),
           pA0=float(ch["equal|base"]["pA"]), pA3=float(ch["equal|rho0.30"]["pA"]),
           q0=float(ch["equal|base"]["u999"]), q3=float(ch["equal|rho0.30"]["u999"]))
out = dict(matches=matches, days=list(days.values()), grid=grid, curves=curves, ref=ref)
open(os.path.join(H, "data.js"), "w").write("window.D=" + json.dumps(out, separators=(",", ":")) + ";\n")
print(len(matches), "matches,", len(days), "matchdays", ref)
