#!/usr/bin/env python3
"""Step 1 of 'who copies whom', from the archive alone:
A shared mistakes (outlier prices) and who showed them first; B first listing of a match;
C aggregator timing noise from clone pairs; D shared outages. Writes direction.json."""
import json, math, os, statistics as st
from collections import defaultdict, Counter
from datetime import datetime

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # report root (this file is in scripts/)
D = json.load(open(os.path.join(HERE, "data", "odds_all.json")))
fx = {f["event_id"]: f for f in D["fixtures"]}
def ts(s): return datetime.fromisoformat(s.replace("Z", "+00:00"))
EXCH = {"betfair_ex_uk", "betfair_ex_eu", "smarkets", "matchbook"}
FAMILY = [{"livescorebet", "virginbet", "grosvenor"}, {"betano_uk", "betvictor"}, {"unibet_nl", "unibet_se", "leovegas_se"},
          {"sport888", "williamhill"}, {"coral", "ladbrokes_uk"}, {"paddypower", "skybet", "betfair_sb_uk"},
          {"marathonbet", "onexbet"}, {"betsson", "nordicbet"}]
def fam(b):
    for f in FAMILY:
        if b in f: return f
    return {b}
PAIRS = [("betano_uk", "betvictor"), ("livescorebet", "virginbet"), ("unibet_nl", "unibet_se"),
         ("williamhill", "sport888"), ("coral", "ladbrokes_uk"), ("paddypower", "skybet"), ("paddypower", "betfair_sb_uk"),
         ("grosvenor", "livescorebet"), ("grosvenor", "virginbet"), ("unibet_se", "leovegas_se"),
         ("onexbet", "marathonbet"), ("betsson", "nordicbet")]
CONTROL = [("betfred_uk", "boylesports"), ("betway", "casumo"), ("leovegas", "unibet_uk"), ("betfred_uk", "williamhill"),
           ("pinnacle", "tipico_de"), ("winamax_fr", "betclic_fr")]

bp = defaultdict(dict); lu = {}; present = defaultdict(set); region = {}
for e, rows in D["odds"].items():
    ko = fx[e]["commence_time"]
    for r in rows:
        if r["taken_at"] >= ko: continue
        bp[(e, r["taken_at"], r["bookmaker"])][r["outcome"]] = float(r["price"])
        lu[(e, r["taken_at"], r["bookmaker"])] = r.get("last_update")
        present[(e, r["taken_at"])].add(r["bookmaker"]); region[(e, r["taken_at"])] = r.get("region")
snaps = defaultdict(list)
for (e, t) in present: snaps[e].append(t)
for e in snaps: snaps[e].sort()
def fair(e, t, b):
    p = bp.get((e, t, b))
    if not p or len(p) != 3: return None
    s = sum(1 / x for x in p.values()); return {o: (1 / x) / s for o, x in p.items()}

# ---- consensus excluding a family (cache per family key)
_cons = {}
def cons(e, t, excl):
    k = (e, t, frozenset(excl))
    if k not in _cons:
        fs = [fair(e, t, b) for b in present[(e, t)] if b not in excl and b not in EXCH]
        fs = [f for f in fs if f]
        _cons[k] = {o: st.median(f[o] for f in fs) for o in fs[0]} if len(fs) >= 5 else None
    return _cons[k]

OUT_PP = 0.02
def outliers(b, e, t):
    f = fair(e, t, b); c = cons(e, t, fam(b))
    if not f or not c: return {}
    return {o: (1 if f[o] - c[o] > 0 else -1) for o in f if o in c and abs(f[o] - c[o]) >= OUT_PP}

# ---- A: shared mistakes and who had them first
def shared(a, b):
    first_a = first_b = same = 0; solo_a = solo_b = 0; joint = 0; any_a = 0
    lags = []
    for e, T in snaps.items():
        for o in ("_",):
            pass
        oa = [outliers(a, e, t) if (e, t, a) in bp and (e, t, b) in bp else None for t in T]
        ob = [outliers(b, e, t) if (e, t, a) in bp and (e, t, b) in bp else None for t in T]
        outs = {o for d in oa + ob if d for o in d}
        for o in outs:
            for sgn in (1, -1):
                # episodes: maximal runs of snapshots where either book is an outlier on (o, sgn)
                i = 0
                while i < len(T):
                    hit = lambda d: d is not None and d.get(o) == sgn
                    if hit(oa[i]) or hit(ob[i]):
                        j = i
                        while j + 1 < len(T) and (hit(oa[j + 1]) or hit(ob[j + 1])): j += 1
                        ia = next((k for k in range(i, j + 1) if hit(oa[k])), None)
                        ib = next((k for k in range(i, j + 1) if hit(ob[k])), None)
                        if ia is not None: any_a += 1
                        if ia is not None and ib is not None:
                            joint += 1
                            if ia < ib: first_a += 1; lags.append((ts(T[ib]) - ts(T[ia])).total_seconds() / 3600)
                            elif ib < ia: first_b += 1; lags.append((ts(T[ia]) - ts(T[ib])).total_seconds() / 3600)
                            else: same += 1
                        elif ia is not None: solo_a += 1
                        else: solo_b += 1
                        i = j + 1
                    else: i += 1
    return dict(joint=joint, same=same, a_first=first_a, b_first=first_b, solo_a=solo_a, solo_b=solo_b,
                share_shared=joint / (joint + solo_a + solo_b) if joint + solo_a + solo_b else None,
                lag_h=st.median(lags) if lags else None)

# ---- B: first listing of a match (only matches where both appear and the first snapshot of either is a shared-region one)
def listing(a, b):
    af = bf = same = 0
    for e, T in snaps.items():
        ta = next((t for t in T if a in present[(e, t)]), None); tb = next((t for t in T if b in present[(e, t)]), None)
        if not ta or not tb: continue
        first = min(ta, tb)
        if region[(e, first)] is None: continue
        # the later book must have been capturable in that snapshot: same region as where it later appears
        other = tb if ta < tb else ta
        if region[(e, first)] != region[(e, other)]: continue
        if ta < tb: af += 1
        elif tb < ta: bf += 1
        else: same += 1
    return dict(a_first=af, b_first=bf, same=same)

# ---- C: last_update stamps: clone gap = aggregator noise
def stamps(a, b, identical_only=True):
    g = []
    for (e, t, bk), u in lu.items():
        if bk != a or not u: continue
        v = lu.get((e, t, b))
        if not v: continue
        if identical_only and bp[(e, t, a)] != bp.get((e, t, b)): continue
        g.append((ts(u) - ts(v)).total_seconds())
    if not g: return None
    ab = [abs(x) for x in g]; g.sort(); ab.sort()
    return dict(n=len(g), med_abs=st.median(ab), p90_abs=ab[int(.9 * len(ab))], a_later=sum(x > 0 for x in g) / len(g),
                med_signed=st.median(g))

# ---- D: shared outages: book missing from a snapshot that the rest of its region carries
def outages(a, b):
    both = only_a = only_b = n = 0
    for e, T in snaps.items():
        ra = [t for t in T if a in present[(e, t)]]
        rb = [t for t in T if b in present[(e, t)]]
        if len(ra) < 3 or len(rb) < 3: continue
        lo, hi = max(ra[0], rb[0]), min(ra[-1], rb[-1])
        for t in T:
            if not (lo < t < hi) or len(present[(e, t)]) < 8: continue
            if region[(e, t)] != region[(e, ra[0])]: continue
            n += 1; ma, mb = a not in present[(e, t)], b not in present[(e, t)]
            both += ma and mb; only_a += ma and not mb; only_b += mb and not ma
    pa = (both + only_a) / n if n else 0; pb = (both + only_b) / n if n else 0
    return dict(n=n, both=both, only_a=only_a, only_b=only_b,
                p_b_given_a=both / (both + only_a) if both + only_a else None, p_b=pb, p_a=pa)

out = {}
for a, b in PAIRS + CONTROL:
    out[f"{a}|{b}"] = dict(control=(a, b) in CONTROL, shared=shared(a, b), listing=listing(a, b),
                           stamps_ident=stamps(a, b, True), stamps_all=stamps(a, b, False), outages=outages(a, b))
    s = out[f"{a}|{b}"]
    print(f"{a:12}|{b:13} {'CTRL' if s['control'] else '    '} mistakes joint={s['shared']['joint']:4} same={s['shared']['same']:4} "
          f"{a[:6]}1st={s['shared']['a_first']:3} {b[:6]}1st={s['shared']['b_first']:3} solo={s['shared']['solo_a']}/{s['shared']['solo_b']} "
          f"| list {s['listing']} | stamp {s['stamps_ident'] and round(s['stamps_ident']['med_abs'])}/{s['stamps_all'] and round(s['stamps_all']['med_abs'])} "
          f"| out {s['outages']['both']}/{s['outages']['only_a']}/{s['outages']['only_b']} n={s['outages']['n']}")
json.dump(out, open(os.path.join(HERE, "results", "direction.json"), "w"), indent=1)
