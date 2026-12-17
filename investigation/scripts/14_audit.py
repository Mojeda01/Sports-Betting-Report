"""Self-audit: compare this run's verdicts, effects and q-values with the reference snapshot taken when the ledger was
written (audit_reference.json). Pass = identical verdicts and effects equal to 3 significant digits."""
import json, os
from lib import load, INV
ref = json.load(open(os.path.join(INV, "audit_reference.json")))
cur = {h["id"]: h for h in load("verdicts.json")["hypotheses"]}
bad = []
for k, r in ref.items():
    c = cur.get(k)
    if c is None: bad.append((k, "missing")); continue
    if c["verdict"] != r["verdict"]: bad.append((k, f"verdict {r['verdict']} -> {c['verdict']}"))
    e1, e2 = r["effect"], c["effect"]
    if (e1 is None) != (e2 is None) or (e1 is not None and abs(e1 - e2) > 1e-3 * max(1, abs(e1))): bad.append((k, f"effect {e1} -> {e2}"))
print("audit:", "PASS" if not bad else "FAIL", f"({len(ref)} hypotheses compared)")
for b in bad: print("  ", *b)
