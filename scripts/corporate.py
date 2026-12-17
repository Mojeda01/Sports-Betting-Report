#!/usr/bin/env python3
"""Chapter 11, part 1: corporate and licensing overview of the bookmakers in this report.
Reads the registers saved in corporate/raw/ (regulators, Gambling Commission, Companies House) and writes
results/corporate.json plus the figure snippets gen/fig_corp_*.tex. Stdlib only, no network.

The BRANDS table says how each brand is recognised in each register (domain names where the register lists them,
licensee names where it does not). Every licence shown in the report is found in a saved register file by this script;
nothing is typed in by hand except the recognition patterns, the UK account numbers and the CH companies to start from."""
import json, os, re, sys
from collections import defaultdict, OrderedDict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corp_registers as R

HERE = R.HERE
CH = os.path.join(R.RAW, "ch")
os.makedirs(os.path.join(HERE, "gen"), exist_ok=True)

# ----------------------------------------------------------------------------------------------------------------
# Jurisdictions and our tiering (an assumption of this report, following the framework: tier 1 = strict regulators
# with enforceable player-fund, fairness and dispute rules; hubs are tier-1 regulators that license for export).
JUR = OrderedDict([
    ("uk", ("UK", "UKGC", "national")),
    ("ie", ("IE", "Revenue", "national")),
    ("de", ("DE", "GGL", "national")),
    ("dk", ("DK", "Spil.myn.", "national")),
    ("es", ("ES", "DGOJ", "national")),
    ("fr", ("FR", "ANJ", "national")),
    ("it", ("IT", "ADM", "national")),
    ("nl", ("NL", "KSA", "national")),
    ("se", ("SE", "SGA", "national")),
    ("mt", ("MT", "MGA", "hub")),
    ("gi", ("GI", "GGD", "hub")),
    ("im", ("IM", "GSC", "hub")),
])

# brand: label, group, in our price data?, domain regex (registers that list sites), licensee-name regex (MT, GI, IM),
#        Irish register regex (PDF text), UK Gambling Commission accounts (remote licensee first, then group accounts)
B = lambda label, group, dom, nm, ie, uk, data=True: dict(label=label, group=group, dom=dom, nm=nm, ie=ie, uk=uk, data=data)
BRANDS = OrderedDict([
    ("paddypower",  B("Paddy Power", "Flutter", r"paddypower\.", r"PPB Counterparty", r"PADDY POWER", ["39439", "1034"])),
    ("betfair_sb",  B("Betfair Sportsbook", "Flutter", r"betfair\.(?!view)", r"PPB Counterparty", r"\bBETFAIR\b", ["39439"])),
    ("betfair_ex",  B("Betfair Exchange", "Flutter", r"betfair\.(?!view)", r"TSE Malta", r"\bBETFAIR\b", ["39561"])),
    ("skybet",      B("Sky Bet", "Flutter", r"skybet\.", r"Bonne Terre", r"SKY BET\b", ["65519", "67370"])),
    ("coral",       B("Coral", "Entain", r"coral\.co\.uk", r"LC International|ElectraWorks", r"WWW\.CORAL", ["54743", "1611"])),
    ("ladbrokes",   B("Ladbrokes", "Entain", r"ladbrokes\.", r"LC International|ElectraWorks", r"WWW\.LADBROK", ["54743", "1611"])),
    ("williamhill", B("William Hill", "evoke", r"williamhill\.", r"WHG|William Hill", r"WILLIAM HILL", ["39225", "2752"])),
    ("sport888",    B("888sport", "evoke", r"(?<![\w-])888(sport)?\.", r"^888|Virtual Global", r"888SPORT", ["39028"])),
    ("unibet",      B("Unibet", "FDJ United (Kindred)", r"unibet\.", r"Kindred|Trannel", r"UNIBET", ["45322"])),
    ("betsson",     B("Betsson", "Betsson", r"betsson\.", r"^BML Group", None, [])),
    ("nordicbet",   B("NordicBet", "Betsson", r"nordicbet\.", r"^NGG", None, [])),
    ("livescore",   B("LiveScore Bet", "LiveScore (Enzo)", r"livescorebet\.", r"Livescore Betting", r"LIVESCORE BET", ["56859"])),
    ("virginbet",   B("Virgin Bet", "LiveScore (Enzo)", r"virginbet\.", r"Virgin Bet", None, ["54310"])),
    ("betvictor",   B("BetVictor", "BV Group", r"betvictor\.", r"^BV \(Gib", r"BETVICTOR", ["39576"])),
    ("betano",      B("Betano", "Kaizen Gaming", r"betano\.", r"Kaizen", None, ["39576"])),
    ("grosvenor",   B("Grosvenor", "Rank Group", r"grosvenorcasinos\.", r"Rank Interactive", None, ["57924", "614"])),
    ("leovegas",    B("LeoVegas", "MGM (LeoVegas)", r"leovegas\.", r"LeoVegas", r"LEOVEGAS", ["39198"])),
    ("casumo",      B("Casumo", "Casumo", r"casumo\.", r"Jocularis|Casumo", r"CASUMO", ["61549"])),
    ("betfred",     B("Betfred", "Betfred", r"betfred\.", r"Petfre", r"BETFRED", ["39544", "1058"])),
    ("boylesports", B("BoyleSports", "BoyleSports", r"boylesports\.", r"Boylesports", r"BOYLESPORTS", ["39469", "3536"])),
    ("betway",      B("Betway", "Super Group", r"betway\.", r"^Betway", r"BETWAY", ["39372"])),
    ("matchbook",   B("Matchbook", "Matchbook", r"matchbook\.", r"Triplebet|Matchbook", r"MATCHBOOK", ["39504"])),
    ("smarkets",    B("Smarkets", "Smarkets", r"smarkets\.", r"Smarkets", r"SMARKETS", ["39173"])),
    ("winamax",     B("Winamax", "Winamax", r"winamax\.", r"Winamax", None, [])),
    ("tipico",      B("Tipico", "Tipico", r"tipico\.", r"^Tipico Co", None, [])),
    ("betclic",     B("Betclic", "Banijay (Betclic)", r"betclic\.", r"Betclic", None, [])),
    ("codere",      B("Codere", "Codere", r"codere\.", r"Codere", None, [])),
    ("pmu",         B("PMU", "PMU", r"pmu\.fr", r"Pari Mutuel", None, [])),
    ("coolbet",     B("Coolbet", "Coolbet", r"coolbet\.", r"^Polar Limited", None, [])),
    ("marathonbet", B("Marathonbet", "Marathonbet", r"marathonbet\.", r"Marathon", None, [])),
    ("pinnacle",    B("Pinnacle", "Pinnacle", r"pinnacle\.", r"Pinnacle", None, [])),
    ("onexbet",     B("1xBet", "1xBet", r"1xbet\.", r"1xbet", r"1XBET", [])),
    ("betonline",   B("BetOnline", "BetOnline", r"betonline\.", r"BetOnline", None, [])),
    ("mybookie",    B("MyBookie", "MyBookie", r"mybookie\.", r"MyBookie", None, [])),
    ("gtbets",      B("GTbets", "GTbets", r"gtbets\.", r"GTbets", None, [])),
    ("everygame",   B("Everygame", "Everygame", r"everygame\.", r"Everygame", None, [])),
    ("betanysports",B("BetAnySports", "BetAnySports", r"betanysports\.", r"BetAnySports", None, [])),
    ("bet365",      B("bet365", "bet365", r"bet365\.", r"Hillside", r"BET365", ["55148"], data=False)),
])

# Scope: does the register entry cover fixed-odds sports betting for consumers (B2C)?
SPORT = dict(uk=r"Remote (General Betting Standard - Real Event|Betting Intermediary)", mt=r"Type [23]",
             gi=r"(Bookmaker|Betting Intermediary) \(B2C\)", de=r"Sportwetten", dk=r"Væddemål", fr=r"Paris sportifs",
             nl=r"sportweddenschap", se=r"vadhållning", ie=r".", im=r"Full")
NOSCOPE = {"es", "it"}          # registers that list licensees but not the licence type


def match_brand(b, cc, rows, ietext):
    if cc == "uk":
        acc = b["uk"][:1] if b["uk"] else []
        hits = [r for r in rows if r["id"] in acc]
    elif cc == "ie":
        if not b["ie"] or not re.search(b["ie"], ietext): return None
        return dict(cls="S", who="named in the register", kind="remote bookmaker / intermediary licence")
    elif cc in ("mt", "gi"):
        hits = [r for r in rows if re.search(b["nm"], r["name"], re.I)]
        if cc == "mt": hits = [r for r in hits if "(Licensed)" in r["kind"]]
    else:
        hits = [r for r in rows if re.search(b["dom"], r["text"], re.I)]
    if not hits: return None
    kinds = "; ".join(sorted({h["kind"] for h in hits}))
    if cc in NOSCOPE: cls = "L"
    else: cls = "S" if re.search(SPORT[cc], kinds) else "O"
    return dict(cls=cls, who=" / ".join(sorted({h["name"].replace("\xa0", " ") for h in hits})), kind=kinds)


regs = {cc: R.REGISTERS[cc]() for cc in JUR if cc != "ie"}
ietext = " ".join(r["text"] for r in R.ie()).upper()
ie_raw = __import__("subprocess").run(["pdftotext", "-layout", os.path.join(R.latest("ie"),
                                      "revenue_register_licensed_remote_bookmakers.pdf"), "-"],
                                      capture_output=True, text=True).stdout.upper()
regs["ie"] = []

matrix = OrderedDict()
for k, b in BRANDS.items():
    matrix[k] = OrderedDict((cc, match_brand(b, cc, regs[cc], ie_raw)) for cc in JUR)

# ----------------------------------------------------------------------------------------------------------------
# Enforcement: UK Gambling Commission regulatory actions (account numbers) and the MGA enforcement register.
s = R._text(os.path.join(R.latest("uk"), "ukgc_regulatory_actions_full.html"))
ACTIONS = re.findall(r"\| (\w+) \| ([^|]+?) \| Account number: \| (\d+)--> \| Decision date: \| ([^|]+?) \| "
                     r"Outcomes: \| ([^|]+?)(?= \|)", s)
MONTHS = {m: i + 1 for i, m in enumerate("January February March April May June July August September October "
                                         "November December".split())}
def iso(d):
    dd, mm, yy = d.split(); return f"{yy}-{MONTHS[mm]:02d}-{int(dd):02d}"

uk_names = {r["id"]: r["name"] for r in regs["uk"]}
group_accounts = defaultdict(set)
for k, b in BRANDS.items():
    for a in b["uk"]: group_accounts[b["group"]].add(a)
# Flutter's other UK licensees that share the PPB/Betfair names in the register
for r in regs["uk"]:
    if re.match(r"(PPB |Betfair )", r["name"]): group_accounts["Flutter"].add(r["id"])
acct_group = {a: g for g, s_ in group_accounts.items() for a in s_}
enf = []
for kind, name, acct, date, outcome in ACTIONS:
    if acct in acct_group:
        enf.append(dict(group=acct_group[acct], licensee=name, account=acct, date=iso(date), kind=kind,
                        outcome=outcome, penalty=("penalty" in outcome.lower())))
enf.sort(key=lambda e: e["date"])
uk_range = (min(iso(a[3]) for a in ACTIONS), max(iso(a[3]) for a in ACTIONS))

m = R._text(os.path.join(R.latest("mt"), "mga_enforcement_register.html"))
MGA = re.findall(r"\| (\d\d/\d\d/\d{4}) ([^|]{10,300}?)(?= \|)", m)
mga_hits = []
for d, t in MGA:
    for k, b in BRANDS.items():
        if re.search(b["nm"].lstrip("^"), t, re.I) and len(b["nm"]) > 4: mga_hits.append(dict(brand=k, date=d, title=t))

# ----------------------------------------------------------------------------------------------------------------
# Companies House: ownership chains from persons with significant control (PSC).
def chj(n, f):
    p = os.path.join(CH, n, f + ".json")
    return json.load(open(p)) if os.path.exists(p) else None

def band(noc):
    for x in noc:
        mm = re.search(r"ownership-of-shares-(\d+)-to-(\d+)-percent", x)
        if mm: return f"{mm.group(1)}--{mm.group(2)}\\%" + (" (trust)" if "trust" in x else "")
    return "control" if noc else ""

def nice(name):
    t = name.title()
    for a, b_ in (("(Uk)", "(UK)"), ("Vhl", "VHL"), (" Plc", " plc"), ("Uk ", "UK "), (" Of ", " of "), ("Tse ", "TSE "), ("Sbg ", "SBG "), ("Bv ", "BV ")): t = t.replace(a, b_)
    return t


def chain_up(n, seen=None):
    """Return (nodes, edges): nodes id -> dict(label, type, sub), edges (owner, owned, band)."""
    seen = seen or set(); nodes, edges = {}, []
    pr = chj(n, "profile")
    nodes[n] = dict(label=nice(pr["company_name"]) if pr else n, type="company", sub=f"CH {n}",
                    status=pr.get("company_status") if pr else None)
    if n in seen: return nodes, edges
    seen.add(n)
    for it in (chj(n, "psc") or {}).get("items", []):
        if it.get("ceased"): continue
        idf = it.get("identification", {}); reg = (idf.get("registration_number") or "").replace(" ", "")
        b = band(it.get("natures_of_control", []))
        if it["kind"].startswith("individual"):
            pid = "p:" + it["name"]; nodes[pid] = dict(label=re.sub(r"^(Mr|Mrs|Ms) ", "", it["name"]), type="person", sub=band(it.get("natures_of_control", [])))
            edges.append((pid, n, b))
        else:
            local = reg.zfill(8) if reg.isdigit() else None
            if local and os.path.isdir(os.path.join(CH, local)) and (idf.get("country_registered") or "").lower() not in ("ireland", "gibraltar"):
                nn, ee = chain_up(local, seen); nodes.update(nn); edges += ee; edges.append((local, n, b))
            else:
                where = idf.get("country_registered") or idf.get("place_registered") or idf.get("legal_authority") or ""
                if "Ireland" in (idf.get("legal_authority") or ""): where = "Ireland"
                fid = "f:" + it["name"]
                nodes[fid] = dict(label=nice(it["name"]), type="foreign" if reg else "nochain",
                                  sub=(f"{where} {reg}".strip() if reg else "no registration number given"))
                edges.append((fid, n, b))
    return nodes, edges

# Starting companies (UK licensees or their UK holding companies) per group. Companies House name matches that turned
# out to be unrelated companies with the same name are excluded (see FALSE_MATCH).
FALSE_MATCH = {"11507998": "LC International Ltd (owned by two individuals; Entain's LC International is in Gibraltar)",
               "11790118": "UK 888 Limited (owned by an individual; 888 UK Limited is in Gibraltar)",
               "10900582": "Platinum Gaming Ltd (dissolved; Kindred's Platinum Gaming is in Gibraltar)",
               "06687605": "Recro Ltd (dissolved; Casumo's Recro Limited is not UK-registered)",
               "07642661": "Evoke Ltd (owned by an individual; unrelated to evoke plc)"}
TREES = OrderedDict([
    ("Flutter", ["03822566", "15883599", "16474280", "05140986", "05172296"]),
    ("evoke", ["00278208"]),
    ("Entain", ["00775667"]),
    ("Rank Group", ["00877080"]),
    ("Betfred", ["10588330"]),
    ("bet365", ["08273456"]),
])
UKLIC = {}   # CH number -> UK GC account (licence holders among the CH companies)
for r in R._csv(os.path.join(HERE, "corporate", "gc_to_ch.csv")):
    if r["company_number"] and r["company_number"] not in FALSE_MATCH: UKLIC[r["company_number"]] = r["gc_account"]
UKLIC.setdefault("15883599", "65519"); UKLIC.setdefault("16474280", "67370")
lic_kind = {r["id"]: r["kind"] for r in regs["uk"]}

trees = OrderedDict()
for g, starts in TREES.items():
    nodes, edges = {}, []
    for n in starts:
        nn, ee = chain_up(n); nodes.update(nn); edges += ee
    edges = sorted(set(edges))
    for n, d in nodes.items():
        a = UKLIC.get(n)
        if a and d["type"] == "company":
            k = lic_kind.get(a, "")
            d["uk_account"] = a
            d["type"] = "tech" if re.search(r"Software", k) and not re.search(r"Betting", k) else "operator"
    # licence holders the registers name for this group (offshore-registered entities, no PSC link available)
    reg_ents = set()
    for k, b in BRANDS.items():
        if b["group"] != g: continue
        for cc, c in matrix[k].items():
            if c and cc not in ("ie",): reg_ents.update((cc, w) for w in c["who"].split(" / "))
    trees[g] = dict(nodes=nodes, edges=edges, registered=sorted(reg_ents))

# Ultimate owners (end of each chain) for the UBO figure
def ultimate(tree):
    owned = {e[1] for e in tree["edges"]}; owners = {e[0] for e in tree["edges"]}
    return [n for n in tree["nodes"] if n not in owned and n in owners]

ubo = OrderedDict()
for g, t in trees.items():
    tops = ultimate(t)
    # longest chain length from a licensee up to a top owner
    up = defaultdict(list)
    for a, b_, bd in t["edges"]: up[b_].append((a, bd))
    def longest(n, depth=0):
        if not up[n]: return [(n, None)]
        best = []
        for a, bd in up[n]:
            p = longest(a)
            if len(p) + 1 > len(best): best = [(n, bd)] + p
        return best
    lic = [n for n, d in t["nodes"].items() if d["type"] in ("operator", "tech")]
    paths = [longest(n) for n in lic]
    path = max(paths, key=len) if paths else []
    if len(path) > 1:   # all owners of the last company on the longest chain
        tops = [a for a, _ in up[path[-2][0]]] if len(path) > 1 else tops
    ubo[g] = dict(tops=[t["nodes"][n]["label"] for n in tops], top_types=[t["nodes"][n]["type"] for n in tops],
                  path=[(t["nodes"][n]["label"], t["nodes"][n]["type"], bd) for n, bd in path])

# ----------------------------------------------------------------------------------------------------------------
# Summary numbers
data_brands = [k for k, b in BRANDS.items() if b["data"]]
def has(k, cls=("S", "L")): return [cc for cc, c in matrix[k].items() if c and c["cls"] in cls]
summary = dict(
    brands=len(data_brands),
    registers=len(JUR),
    uk_sport=[BRANDS[k]["label"] for k in data_brands if matrix[k]["uk"] and matrix[k]["uk"]["cls"] == "S"],
    none=[BRANDS[k]["label"] for k in data_brands if not has(k, ("S", "L", "O"))],
    hub_only=[BRANDS[k]["label"] for k in data_brands if has(k) and all(JUR[c][2] == "hub" for c in has(k))],
    widest=sorted(((len(has(k)), BRANDS[k]["label"]) for k in BRANDS), reverse=True)[:6],
    uk_actions_total=len(ACTIONS), uk_range=uk_range, uk_actions_ours=len(enf),
    uk_groups_actioned=sorted({e["group"] for e in enf}),
    mga_entries=len(MGA), mga_hits=mga_hits,
)
out = dict(jurisdictions=JUR, brands={k: {kk: v for kk, v in b.items()} for k, b in BRANDS.items()},
           matrix=matrix, enforcement=enf, trees={g: dict(nodes=t["nodes"], edges=t["edges"], registered=t["registered"])
           for g, t in trees.items()}, ubo=ubo, false_matches=FALSE_MATCH, summary=summary)
json.dump(out, open(os.path.join(HERE, "results", "corporate.json"), "w"), indent=1, ensure_ascii=False)

if __name__ == "__main__" and "-v" in sys.argv:
    for k in BRANDS:
        print(f"{BRANDS[k]['label']:18}", " ".join(f"{cc}:{matrix[k][cc]['cls'] if matrix[k][cc] else '.'}" for cc in JUR))
    print(json.dumps(summary, indent=1, ensure_ascii=False))
    for g, u in ubo.items(): print(g, u)

# ----------------------------------------------------------------------------------------------------------------
# Figures
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "corporate_tex.py")).read())
