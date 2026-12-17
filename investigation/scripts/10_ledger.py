"""Render LEDGER.md auto sections (inventory, coverage matrix, hypotheses, rejected) from out/*.json.
Hand-written text outside the AUTO markers is kept. Run last."""
import os, re
from lib import load, INV

V = load("verdicts.json"); H = V["hypotheses"]; inv = load("inventory.json")
LENSES = ["A linear/rank", "B mutual info", "C conditional", "D lead-lag/lagged", "E co-occurrence/set overlap",
          "F distribution/regime/anomaly", "G graph", "H duplicates/artifacts"]
CELLS = ["S1", "S2", "S3", "S4", "S1×S2", "S1×S3", "S1×S4", "S2×S3", "S2×S4", "S3×S4"]
# lens category of every hypothesis (from its test design)
CAT = {}
for ids, c in (("H21 H34 H36 H80 H85 H87 H90 H96 H41 H33", "A"), ("H61 H84 H86 H91", "B"),
               ("H17 H35 H42 H56 H63 H64 H65 H71 H78 H88", "C"), ("H15 H16 H19 H26 H30 H31 H50 H51 H62 H67 H68 H89 H95", "D"),
               ("H02 H03 H04 H08 H10 H29 H44 H46 H47 H48 H57 H58 H59 H92 H94 H39", "E"),
               ("H14 H18 H20 H22 H23 H24 H25 H27 H28 H37 H38 H55 H69 H70 H75 H76 H77 H79 H82 H83 H93 H97 H98 H60 H74", "F"),
               ("H01 H05 H06 H07 H09 H11 H43 H45 H49 H53 H54 H81 H66", "G"), ("H12 H13 H32 H40 H52 H73", "H")):
    for i in ids.split(): CAT.setdefault(i, []).append(c)
for ids, c in (("H105", "A"), ("H99", "B"), ("H100 H103 H112 H119 H106", "C"), ("H101 H104 H117 H120", "D"), ("H109", "E"),
               ("H110 H111 H113 H114 H115 H116", "F"), ("H107 H108", "G"), ("H102 H118", "H")):
    for i in ids.split(): CAT.setdefault(i, []).append(c)
for i, extra in (("H30", "A"), ("H62", "A"), ("H83", "A"), ("H78", "D"), ("H35", "D"), ("H72", "G")):
    CAT.setdefault(i, []).append(extra)
def cell(src):
    s = sorted(src.replace(" ", "").split(","))
    return s[0] if len(s) == 1 else "×".join(s)
NA = {  # reasoned N/A cells (no field family in that source pair can carry the lens)
    ("B", "S3"): "S3 has one numeric field family (cost, remaining) fixed by the API price list and a counter: no non-linear relation to probe",
    ("C", "S3"): "no third S3 variable to condition on",
    ("F", "S3"): "remaining credits is a monotone counter within a month; cost is fixed per endpoint (H29)",
    ("G", "S3"): "no entities in S3", ("H", "S3"): "one row per API call; duplicates would be the collector's retries, not data",
    ("G", "S1"): "fixtures have two team entities per row; team graph has one edge per match with no weights to test",
    ("H", "S1"): "event ids are API hashes, one row per event (checked: 152 unique)",
    ("C", "S1"): "S1 has 3 usable fields (sport, commence_time, seen_at): conditioning leaves one variable",
    ("E", "S1"): "co-occurrence of sport x time is H28/H85/H86",
    ("G", "S1×S3"): "no entities shared", ("H", "S1×S3"): "no shared generated fields", ("B", "S1×S3"): "only daily counts available (n=45 days)",
    ("C", "S1×S3"): "only daily counts", ("E", "S1×S3"): "only daily counts", ("F", "S1×S3"): "only daily counts",
    ("G", "S2×S3"): "no entities in S3", ("H", "S2×S3"): "S3 ts vs S2 taken_at overlap is the join itself (inventory: 279/279 within 120 s)",
    ("B", "S2×S3"): "one usable S3 variable per snapshot (remaining)", ("C", "S2×S3"): "one usable S3 variable",
    ("E", "S2×S3"): "one usable S3 variable", ("F", "S2×S3"): "covered by H62 regime-free test; remaining is monotone",
    ("G", "S3×S4"): "no entities shared", ("H", "S3×S4"): "no shared generated fields", ("B", "S3×S4"): "45 days only",
    ("C", "S3×S4"): "45 days only", ("D", "S3×S4"): "45 days only; spend is scheduled before matches by design (see H30)",
    ("E", "S3×S4"): "45 days only", ("F", "S3×S4"): "45 days only",
    ("G", "S1×S4"): "same entities as S1 (teams); no weights", ("H", "S1×S4"): "S1 has no S4-like generated fields",
    ("B", "S1×S4"): "60 matched matches and 2 S1 fields; MI on 60 points is not estimable with bins", ("E", "S1×S4"): "the join itself (60/60)",
    ("F", "S1×S4"): "S1 has no distribution beyond sport (EPL only in S4)", ("D", "S1×S4"): "S1 times precede results by construction",
    ("B", "S4"): "covered by rank tests H36/H80; MI on 140 rows adds no power", ("D", "S4"): "no time series in S4 (one row per match)",
    ("G", "S4"): "referee-team graph: each referee sees few teams (140 matches); covered by H37/H55/H79 as group tests",
    ("G", "S2×S4"): "S4 has no entity beyond teams/books; book identity tested in H32/H40", ("E", "S2×S4"): "the join and column identity (H32)",
    ("F", "S2×S4"): "60 matches; regime splits leave ~10 per cell", 
    ("G", "S1×S2"): "team-book bipartite graph is complete within coverage (every book quotes every team it covers); team shading is H42/H56",
    ("A", "S3"): "remaining credits vs time is a monotone counter by construction; cost is fixed per endpoint", ("H", "S1×S2"): "S1 has no price-like generated fields", ("C", "S1×S3"): "only daily counts",
}
cov = {(l[0], c): [] for l in LENSES for c in CELLS}
for h in H:
    for c_ in CAT.get(h["id"], ["?"]):
        k = (c_, cell(h["sources"]))
        if k in cov: cov[k].append(h["id"])
empty = [k for k, v in cov.items() if not v and not NA.get(k)]

def fmt(x, nd=4):
    if x is None: return "–"
    if isinstance(x, float): return f"{x:.{nd}g}"
    return str(x)
L = []
L.append("## Inventory (auto, from out/inventory.json)\n")
for src, fields in inv.items():
    if src == "_joins": continue
    L.append(f"### {src}\n\n| field | type | rows | missing % | cardinality | range / top | shape |\n|---|---|---|---|---|---|---|")
    for f, d in fields.items():
        if "type" not in d: L.append(f"| {f} | – | {d.get('rows', d.get('count', '–'))} | – | – | {d.get('note', d.get('meta_keys', ''))} | – |"); continue
        rng = f"{d.get('min')} … {d.get('max')}" if "min" in d else ", ".join(f"{a} ({b})" for a, b in d.get("top", []))[:90]
        L.append(f"| {f} | {d['type']} | {d['rows']} | {d['missing_pct']} | {d['cardinality']} | {rng} | {d.get('shape', '–')} |")
    L.append("")
L.append("### Join keys (measured)\n")
for k, v in inv["_joins"].items(): L.append(f"- **{k}**: {v}")
inv_md = "\n".join(L)

C = ["## Coverage matrix (auto)\n", "Cell = hypothesis ids testing that lens on that source pair, or N/A with the reason.\n",
     "| lens | " + " | ".join(CELLS) + " |", "|---|" + "---|" * len(CELLS)]
for l in LENSES:
    row = []
    for c in CELLS:
        ids = cov[(l[0], c)]
        row.append(", ".join(ids) if ids else ("N/A: " + NA[(l[0], c)]) if NA.get((l[0], c)) else "**EMPTY**")
    C.append(f"| {l} | " + " | ".join(row) + " |")
C.append(f"\n- [{'x' if not empty else ' '}] Coverage matrix has no empty cells")
C.append(f"\nEmpty cells: {len(empty)}" + (": " + ", ".join(f"{a}/{b}" for a, b in empty) if empty else ""))
cov_md = "\n".join(C)

R = ["## Hypotheses (auto)\n", f"Family for BH-FDR: {V['family_size']} tests ({len(H)} hypotheses + {V['family_size'] - len(H)} pair tests).\n"]
for r in sorted({h["round"] for h in H}):
    R.append(f"### Round {r}\n\n| id | hypothesis | sources | lens | effect | null mean | p | q (BH) | holdout (conf, p) | adj p | verdict |\n|---|---|---|---|---|---|---|---|---|---|---|")
    for h in [h for h in H if h["round"] == r]:
        R.append(f"| {h['id']} | {h['title']} | {h['sources']} | {h['lens']} | {fmt(h['effect'])} {h.get('unit', '')} | {fmt(h['null'][0])} | {fmt(h['p_test'])} | "
                 f"{fmt(h['q'])} | {fmt(h['conf'])}, {fmt(h['conf_p'])} | {fmt(h['adj_p'])} | **{h['verdict']}** |")
    R.append("")
R.append("## Rejected (auto; never deleted)\n\n| id | failing test |\n|---|---|")
for h in H:
    if h["verdict"] == "Rejected": R.append(f"| {h['id']} | {h['failed']} |")
from mechanisms import MECH, REFINES
R.append("\n## Confirmed findings: mechanism and novelty\n")
for h in H:
    if h["verdict"] == "Confirmed":
        nov = f"refinement of {REFINES[h['id']]}" if h["id"] in REFINES else "new"
        R.append(f"- **{h['id']}** ({nov}; effect {fmt(h['effect'])} {h.get('unit', '')}, null mean {fmt(h['null'][0])}, q = {fmt(h['q'])}, "
                 f"holdout {fmt(h['conf'])} (p = {fmt(h['conf_p'])})): {MECH.get(h['id'], 'mechanism unknown')}")
R.append("\n## Stopping criteria (auto)\n")
rounds = sorted({h["round"] for h in H})
newc = {r: [h["id"] for h in H if h["round"] == r and h["verdict"] == "Confirmed" and h["id"] not in REFINES] for r in rounds}
for r in rounds: R.append(f"- Round {r}: {sum(h['round'] == r for h in H)} hypotheses, new surviving candidates: {len(newc[r])} {newc[r] if newc[r] else ''}")
last2 = rounds[-2:]
R.append(f"- [{'x' if all(not newc[r] for r in last2) else ' '}] Two consecutive rounds ({last2[0]}, {last2[1]}) with zero new surviving candidates")
R.append(f"- [{'x' if len(H) >= 30 and all(h['verdict'] in ('Confirmed', 'Rejected') for h in H) else ' '}] {len(H)} hypotheses, all resolved")
R.append(f"- [{'x' if all(h['id'] in MECH for h in H if h['verdict'] == 'Confirmed') else ' '}] Every Confirmed finding has effect, null, q, holdout and a mechanism paragraph")
hyp_md = "\n".join(R)

p = os.path.join(INV, "LEDGER.md"); s = open(p).read()
def put(s, tag, body):
    pat = re.compile(rf"<!-- AUTO:{tag} -->.*?<!-- /AUTO:{tag} -->", re.S)
    blk = f"<!-- AUTO:{tag} -->\n{body}\n<!-- /AUTO:{tag} -->"
    return pat.sub(lambda m: blk, s) if pat.search(s) else s.replace(f"<!-- AUTO:{tag} -->", blk)
s = put(s, "INVENTORY", inv_md); s = put(s, "COVERAGE", cov_md); s = put(s, "HYPOTHESES", hyp_md)
open(p, "w").write(s)
print("empty cells:", empty)
print("uncategorised:", [h["id"] for h in H if h["id"] not in CAT])
