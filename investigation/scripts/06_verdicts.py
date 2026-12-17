"""Phase 3: verdicts over every round. BH-FDR is applied once over the full search family: all hypothesis tests
plus all 1,035 pair tests from 03_pairs.py. A hypothesis is Confirmed only if it passes every gate, in this order:
  leakage/tautology -> permutation null + FDR (q < 0.05) -> direction -> holdout (same sign, conf_p < 0.05)
  -> confounder (adj_p < 0.05) -> Simpson (same sign in every stratum with an effect).
The first failing gate is recorded. Writes out/verdicts.json."""
import glob, os
from lib import OUT, load, save, bh

H = []
for f in sorted(glob.glob(os.path.join(OUT, "h_round*.json"))): H += load(os.path.basename(f))
PT = load("pairtests.json")
pvals = []
for h in H:
    p = h["p"]
    if p is not None and h["direction"] == "two-sided": p = min(1.0, 2 * min(p, 1 - p + 1e-3))
    h["p_test"] = p
    pvals.append(p if p is not None else 1.0)
fam = pvals + [d["p"] for d in PT.values()]
q = bh(fam)
for h, qq in zip(H, q[:len(H)]): h["q"] = qq
pair_q = dict(zip(PT, q[len(H):]))

def same_sign(x, ref, base=0.0):
    return x is not None and x == x and (x - base > 0) == (ref - base > 0)

for h in H:
    e = h["effect"]; fail = None
    if h.get("leak"): fail = "leakage/tautology: " + h.get("leak_note", "")
    elif h["p_test"] is None: fail = "no permutation test possible"
    elif h["q"] >= 0.05: fail = f"permutation null + FDR (q = {h['q']:.3f})"
    elif h["direction"] == "+" and not (e is not None and e - (h["null"][0] or 0) > 0): fail = "direction"
    elif h["conf"] is None or h["conf_p"] is None: fail = "holdout not available"
    elif not same_sign(h["conf"], e, h["null"][0] or 0) or h["conf_p"] >= 0.05: fail = f"holdout (confirmation effect {h['conf']}, p = {h['conf_p']})"
    elif h["adj_p"] is None: fail = "confounder check not available"
    elif h["adj_p"] >= 0.05: fail = f"confounder (p within strata = {h['adj_p']})"
    else:
        if h.get("strata_centred"): base, ref = 0, e - (h["null"][0] or 0)
        else: base, ref = (h["null"][0] or 0), e
        bad = [k for k, (v, n) in h["strata"].items() if v is not None and v == v and (n is None or n >= 10) and not same_sign(v, ref, base)]
        if bad: fail = "Simpson (opposite sign in " + ", ".join(bad) + ")"
    h["verdict"] = "Rejected" if fail else "Confirmed"; h["failed"] = fail
save("verdicts.json", dict(hypotheses=H, pair_q=pair_q, family_size=len(fam)))
for r in sorted({h["round"] for h in H}):
    R = [h for h in H if h["round"] == r]
    print(f"round {r}: {len(R)} hypotheses, {sum(h['verdict'] == 'Confirmed' for h in R)} confirmed")
for h in H: print(h["id"], h["verdict"], "" if not h["failed"] else "<- " + h["failed"][:90])
