"""Chapter 11, part 2: shareholder and corporate structure (no network).

Reads results/corporate.json (UK ownership paths), corporate/raw/ch/*/ (profiles, PSC, PSC statements, officers) and
the hand-typed GROUPS table below (from corporate/raw/web/web_findings_2026-12-16.json, company reports and the
Companies House register). Writes results/corp_ownership.json and gen/fig_corp_{listing,layers,visibility,signals}.tex.
Source classes: R = public register, A = company or parent report / holding notice, P = press or data aggregator.
"""
import json, os, glob, collections

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CH = os.path.join(HERE, "corporate", "raw", "ch")
FALSE_MATCH = {"11507998", "11790118", "10900582", "06687605", "07642661"}
CORP = json.load(open(os.path.join(HERE, "results", "corporate.json")))

# lane: 0 listed itself, 1 listed parent, 2 private + owner on a public register, 3 private, owner from press only,
#       4 no owner found.  hub: first non-UK home on the way up (None = chain stays in the UK).
# sig: L listed somewhere, R owner named on a register, U UK chain complete, H via EU/UK hub, O offshore,
#      P owner from press only, X stake partly hidden by swaps / dual-class shares.
GROUPS = [
 dict(g="Flutter", brands="Paddy Power, Betfair, Sky Bet", lane=0, ex="NYSE, LSE", hub="Ireland",
      top="Spread: Capital Group, Vanguard, BlackRock (about 4--13\\% each)", src="P", sig="L U H"),
 dict(g="Entain", brands="Coral, Ladbrokes", lane=0, ex="LSE", hub="Isle of Man",
      top="Capital Group 10\\%, JPMorgan 6.7\\%, BlackRock 6.3\\%", src="A", sig="L H X"),
 dict(g="evoke", brands="William Hill, 888sport", lane=0, ex="LSE", hub="Gibraltar",
      top="Dalia Shaked about 19\\%, Artemis 9.9\\%, JPMorgan 5.2\\%", src="A", sig="L U H X"),
 dict(g="Betsson", brands="Betsson, NordicBet", lane=0, ex="Nasdaq Sthlm", hub="Malta",
      top="Founding families 41\\% of votes, 11\\% of capital", src="A", sig="L H X"),
 dict(g="Super Group", brands="Betway", lane=0, ex="NYSE", hub="Guernsey",
      top="Founders among the largest holders", src="A", sig="L H"),
 dict(g="Codere Online", brands="Codere", lane=0, ex="Nasdaq", hub="Luxembourg",
      top="Codere group majority", src="P", sig="L H"),
 dict(g="Rank", brands="Grosvenor", lane=1, ex="LSE; parent HKEX", hub="Hong Kong",
      top="Guoco Group 56\\% (Hong Leong, Malaysia)", src="A", sig="L U R"),
 dict(g="FDJ United", brands="Unibet", lane=1, ex="Euronext Paris", hub="Malta",
      top="FDJ about 99\\% of Kindred", src="A", sig="L H"),
 dict(g="MGM Resorts", brands="LeoVegas, Casumo", lane=1, ex="NYSE", hub="Malta",
      top="MGM 100\\% of LeoVegas", src="P", sig="L H"),
 dict(g="Banijay", brands="Betclic, Tipico", lane=1, ex="Euronext Ams.", hub="Malta",
      top="Banijay majority of Tipico; CVC and founders keep a stake", src="A", sig="L H"),
 dict(g="Sega Sammy", brands="Coolbet", lane=1, ex="Tokyo", hub="Malta",
      top="Sega Sammy 100\\% of GAN (2025)", src="A", sig="L H"),
 dict(g="bet365", brands="bet365", lane=2, ex="", hub=None,
      top="Denise Coates 50--75\\%, Coates family", src="R", sig="R U"),
 dict(g="Betfred", brands="Betfred", lane=2, ex="", hub=None,
      top="Done family, partly through a trust", src="R", sig="R U"),
 dict(g="Smarkets", brands="Smarkets", lane=2, ex="", hub=None,
      top="Founder Jason Trost (influence, no 25\\% holder)", src="R", sig="R U"),
 dict(g="PMU", brands="PMU", lane=2, ex="", hub=None,
      top="Mutual of the French racing societies (GIE)", src="A", sig="R"),
 dict(g="BVGroup", brands="BetVictor", lane=3, ex="", hub="Gibraltar",
      top="Michael Tabor (since 2014)", src="P", sig="H P"),
 dict(g="Kaizen Gaming", brands="Betano", lane=3, ex="", hub="Malta",
      top="Allwyn 36.75\\%; rest founders", src="P", sig="H P"),
 dict(g="BoyleSports", brands="BoyleSports", lane=3, ex="", hub="Ireland",
      top="Founder John Boyle (sale reported)", src="P", sig="H P"),
 dict(g="Pinnacle", brands="Pinnacle", lane=3, ex="", hub="Curaçao",
      top="Magnus Hedman (press; company names conflict)", src="P", sig="O P"),
 dict(g="1xBet", brands="1xBet", lane=3, ex="", hub="Cyprus / Curaçao",
      top="Disputed; alleged Russian owners", src="P", sig="O P"),
 dict(g="LiveScore Group", brands="LiveScore Bet, Virgin Bet", lane=4, ex="", hub="Gibraltar",
      top="Not confirmed", src="", sig="H"),
 dict(g="Winamax", brands="Winamax", lane=4, ex="", hub="France",
      top="Not confirmed (founders, private)", src="", sig=""),
 dict(g="Matchbook", brands="Matchbook", lane=4, ex="", hub="Alderney",
      top="Triplebet Ltd; owners not found", src="", sig="O"),
 dict(g="Marathonbet", brands="Marathonbet", lane=4, ex="", hub="Alderney / Curaçao",
      top="Alderney, Guernsey, Curaçao entities", src="", sig="O"),
 dict(g="Offshore US books", brands="BetOnline, MyBookie, Everygame, GTbets, BetAnySports", lane=4, ex="",
      hub="Panama / Curaçao / Antigua", top="Companies only (e.g. Duranbah Ltd N.V.)", src="P", sig="O"),
]

# UK layers above the licensee (from the Companies House chains) and the hops beyond the UK border.
LAYERS = [
 ("Flutter", "Flutter", ["Flutter Ent.\\ plc|IE|listed"]),
 ("evoke", "evoke", ["evoke plc (ex 888)|GI|listed"]),
 ("Entain", "Entain", ["(no number filed)|?|", "Entain plc|IM|listed"]),
 ("Rank", "Rank Group", ["Guoco Group|HK|listed", "Hong Leong|MY|family"]),
 ("Betfred", "Betfred", []),
 ("bet365", "bet365", []),
]


def tex(s):
    return str(s).replace("&", "\\&").replace("#", "\\#").replace("_", "\\_")


def W(name, body):
    open(os.path.join(HERE, "gen", name), "w").write(body)


# ---------------------------------------------------------------- register signals (Companies House)
stats = collections.Counter(); statements = collections.Counter(); addr = collections.defaultdict(list)
no_owner = []
for d in sorted(glob.glob(os.path.join(CH, "*", ""))):
    num = os.path.basename(os.path.dirname(d))
    if num in FALSE_MATCH: continue
    prof = json.load(open(d + "profile.json")); stats["companies"] += 1
    if prof.get("company_status") == "active": stats["active"] += 1
    if ((prof.get("accounts") or {}).get("last_accounts") or {}).get("type") == "dormant": stats["dormant"] += 1
    psc = [i for i in json.load(open(d + "psc.json")).get("items", []) if not i.get("ceased_on")]
    stats["psc_person"] += sum("individual" in i["kind"] for i in psc)
    stats["psc_corporate"] += sum("corporate" in i["kind"] for i in psc)
    stats["psc_super_secure"] += sum("super-secure" in i["kind"] for i in psc)
    try: st = [i for i in json.load(open(d + "psc_statements.json")).get("items", []) if not i.get("ceased_on")]
    except FileNotFoundError: st = []
    for i in st: statements[i["statement"]] += 1
    if not psc and not st and prof.get("company_status") == "active": no_owner.append(prof["company_name"])
    try:
        stats["corporate_officers"] += sum(1 for o in json.load(open(d + "officers.json")).get("items", [])
                                           if not o.get("resigned_on") and o.get("officer_role", "").startswith("corporate"))
    except FileNotFoundError: pass
    a = prof.get("registered_office_address") or {}
    addr[(a.get("postal_code") or "").upper().strip()].append(prof["company_name"])
concealing = sum(v for k, v in statements.items() if k != "no-individual-or-entity-with-signficant-control")
mass = sorted(((k, len(v)) for k, v in addr.items() if len(v) >= 7 and k), key=lambda x: -x[1])
lanes = collections.Counter(g["lane"] for g in GROUPS)
out = dict(stats=dict(stats), statements=dict(statements), concealing_statements=concealing, no_owner_active=no_owner,
           shared_addresses=mass, lanes=dict(lanes), groups=GROUPS)
json.dump(out, open(os.path.join(HERE, "results", "corp_ownership.json"), "w"), indent=1, ensure_ascii=False)

# ---------------------------------------------------------------- fig: register signal tiles
tiles = [
 (stats["companies"], "UK companies read", "Companies House, all our groups"),
 (concealing, "owners withheld", "``not identified'' or ``not complying''"),
 (statements["no-individual-or-entity-with-signficant-control"], "``no one controls''", "mostly widely held companies"),
 (stats["psc_super_secure"], "secret owners", "details withheld for safety"),
 (stats["corporate_officers"], "company directors", "directors that are companies"),
 (stats["dormant"], "dormant companies", "file no trading accounts"),
]
b = ["\\begin{tikzpicture}[corp]"]
for i, (n, t, s) in enumerate(tiles):
    x = i * 2.75
    hot = n > 0 and i in (1, 3)
    b.append(f"\\fill[{'art' if hot else 'wash'}] ({x},0) rectangle +(2.55,1.9);")
    b.append(f"\\draw[art, line width=1.4pt] ({x},1.9) -- +(2.55,0);")
    col = "white" if hot else ("art" if n == 0 and i in (1, 3) else "ink")
    b.append(f"\\node[anchor=north west, font=\\sffamily\\bfseries\\LARGE, text={col}] at ({x+0.12},1.75) {{{n}}};")
    b.append(f"\\node[anchor=north west, font=\\sffamily\\scriptsize\\bfseries, text={'white' if hot else 'ink'}, text width=2.35cm] at ({x+0.12},0.95) {{{t}}};")
    b.append(f"\\node[anchor=north west, font=\\sffamily\\tiny, text={'white' if hot else 'mute'}, text width=2.35cm] at ({x+0.12},0.55) {{{s}}};")
b.append("\\end{tikzpicture}")
W("fig_corp_signals.tex", "\n".join(b) + "\n")

# ---------------------------------------------------------------- fig: listing lanes
LANES = ["Listed itself", "Listed parent", "Private, owner\\\\on a register", "Private, owner\\\\from press only",
         "No owner found"]
LFILL = ["art", "art!70", "ink", "mute", "white"]
cw, gap = 3.18, 0.12
b = ["\\begin{tikzpicture}[corp]"]
# spectrum arrow
b.append(f"\\shade[left color=art, right color=wash] (0,0.55) rectangle ({5*cw-gap},0.68);")
b.append(f"\\node[anchor=west, font=\\sffamily\\tiny\\bfseries, text=art] at (0,0.88) {{MOST VISIBLE}};")
b.append(f"\\node[anchor=east, font=\\sffamily\\tiny\\bfseries, text=mute] at ({5*cw-gap},0.88) {{LEAST VISIBLE}};")
for li, name in enumerate(LANES):
    x = li * cw
    b.append(f"\\node[anchor=north, font=\\sffamily\\scriptsize\\bfseries, text=ink, align=center, text width={cw-0.2}cm] "
             f"at ({x+(cw-gap)/2},0.35) {{{name}}};")
    b.append(f"\\node[anchor=north, font=\\sffamily\\tiny, text=mute] at ({x+(cw-gap)/2},-0.35) {{{lanes[li]} groups}};")
    prev = None
    for k, g in enumerate([g for g in GROUPS if g["lane"] == li]):
        fill = LFILL[li]; txt = "ink" if li == 4 else "white"
        draw = "mute, dashed" if li == 4 else fill
        ex = f"\\hfill{{\\tiny\\mdseries {g['ex']}}}" if g["ex"] else ""
        src = f"\\hfill{{\\tiny [{g['src']}]}}" if g["src"] else ""
        at = f"({x},-0.75)" if prev is None else f"([yshift=-4pt]{prev}.south west)"
        name = f"c{li}x{k}"
        b.append(f"\\node[anchor=north west, rounded corners=2pt, fill={fill}, draw={draw}, text={txt}, inner sep=3pt, "
                 f"text width={cw-gap-0.2}cm, font=\\sffamily\\scriptsize] ({name}) at {at} "
                 f"{{\\textbf{{{tex(g['g'])}}}{ex}\\\\[-1pt]{{\\tiny {tex(g['brands'])}}}\\\\[1pt]"
                 f"{{\\tiny\\itshape {g['top']}}}{src}}};")
        prev = name
b.append("\\end{tikzpicture}")
W("fig_corp_listing.tex", "\n".join(b) + "\n")

# ---------------------------------------------------------------- fig: layers to the top, with the UK border
ubo = CORP["ubo"]
b = ["\\begin{tikzpicture}[corp, chip/.style={rounded corners=1.5pt, minimum height=0.42cm, inner sep=1.5pt, "
     "font=\\sffamily\\tiny, align=center}]"]
step, row = 0.62, 0.78
BORDER = 9.5 * step + 0.6
rows = []
for gi, (lab, key, beyond) in enumerate(LAYERS):
    path = ubo[key]["path"]; tops = ubo[key]["tops"]; ttype = ubo[key]["top_types"]
    uk = [p for p in path if p[1] not in ("foreign", "person", "nochain")]
    rows.append((lab, uk, path[-1], tops, ttype, beyond))
maxuk = max(len(r[1]) for r in rows)
BORDER = maxuk * step + 2.9
H = len(rows) * row
b.append(f"\\fill[wash] ({BORDER},0.45) rectangle ({BORDER+5.7},{-H+0.2});")
b.append(f"\\draw[art, line width=1.2pt, dash pattern=on 4pt off 2pt] ({BORDER},0.6) -- ({BORDER},{-H+0.1});")
b.append(f"\\node[anchor=south east, font=\\sffamily\\tiny\\bfseries, text=ink] at ({BORDER-0.1},0.45) {{INSIDE THE UK REGISTER}};")
b.append(f"\\node[anchor=south west, font=\\sffamily\\tiny\\bfseries, text=art] at ({BORDER+0.1},0.45) {{BEYOND THE BORDER}};")
for i, (lab, uk, last, tops, ttype, beyond) in enumerate(rows):
    y = -i * row
    b.append(f"\\node[anchor=east, font=\\sffamily\\scriptsize\\bfseries] at (1.3,{y}) {{{lab}}};")
    x = 1.55
    b.append(f"\\node[chip, fill=art, text=white, minimum width=0.5cm] (a) at ({x},{y}) {{L}};")
    for k, p in enumerate(uk[1:]):
        x += step
        b.append(f"\\node[chip, draw=ink, fill=white, minimum width=0.5cm] (b) at ({x},{y}) {{{k+1}}};")
        b.append(f"\\draw[ink!60] (a) -- (b); \\node[coordinate] (a) at (b) {{}};")
        b.append(f"\\coordinate (a) at (b.east);")
    lastx = x
    if beyond or lab == "Rank":
        b.append(f"\\draw[ink!40, dotted, line width=0.8pt] ({lastx+0.3},{y}) -- ({BORDER-(2.0 if lab == 'Rank' else 0.1)},{y});")
    if "person" in ttype:
        who = "Coates family" if lab == "bet365" else "Done family"
        b.append(f"\\node[chip, fill=wash, draw=mute, rounded corners=5pt, anchor=east] at ({BORDER-0.15},{y}) {{{who}}};")
        b.append(f"\\node[font=\\sffamily\\tiny\\itshape, text=art, anchor=west] at ({BORDER+0.15},{y}) {{chain ends at named people, in the UK}};")
    if lab == "Rank":
        b.append(f"\\node[chip, fill=art!55, text=white, anchor=east] at ({BORDER-0.15},{y}) {{Rank plc (LSE)}};")
    prevh = None
    for hi, h in enumerate(beyond):
        name, cc, kind = h.split("|")
        sty = "fill=ink, text=white" if kind else "draw=mute, dashed, text=mute, fill=white"
        if kind == "family": sty = "fill=wash, draw=mute, text=ink, rounded corners=5pt"
        nm = f"h{i}x{hi}"
        at = f"({BORDER+0.25},{y})" if prevh is None else f"([xshift=10pt]{prevh}.east)"
        b.append(f"\\node[chip, {sty}, anchor=west] ({nm}) at {at} {{{name} \\textbf{{{cc}}}}};")
        src = f"({BORDER-0.1},{y})" if prevh is None else f"({prevh}.east)"
        b.append(f"\\draw[-{{Stealth[length=3pt]}}, ink!60] {src} -- ({nm}.west);")
        prevh = nm
b.append(f"\\node[anchor=north west, font=\\sffamily\\tiny, text=mute, text width=15cm] at (0,{-H+0.05}) "
         f"{{\\tikz\\node[chip, fill=art, text=white]{{L}}; licensee \\quad \\tikz\\node[chip, draw=ink]{{1}}; UK holding company "
         f"\\quad \\tikz\\node[chip, fill=ink, text=white]{{\\,}}; foreign company (IE Ireland, GI Gibraltar, IM Isle of Man, HK Hong Kong, MY Malaysia)"
         f" \\quad \\tikz\\node[chip, draw=mute, dashed]{{\\,}}; owner filed without a number}};")
b.append("\\end{tikzpicture}")
W("fig_corp_layers.tex", "\n".join(b) + "\n")

# ---------------------------------------------------------------- fig: visibility scorecard
COLS = [("L", "Listed\\\\(self or parent)"), ("R", "Owner named\\\\on a register"), ("U", "UK chain\\\\complete"),
        ("H", "Leaves via\\\\a hub"), ("O", "Offshore\\\\home"), ("P", "Owner only\\\\in press"),
        ("X", "Stake partly\\\\hidden")]
GOOD = {"L", "R", "U"}
cx, ry, x0 = 1.75, 0.5, 4.2
b = ["\\begin{tikzpicture}[corp]"]
for j, (k, t) in enumerate(COLS):
    x = x0 + j * cx
    b.append(f"\\node[anchor=south, font=\\sffamily\\tiny\\bfseries, align=center, text={'ink' if k in GOOD else 'art'}] at ({x},0.05) {{{t}}};")
b.append(f"\\draw[ink!30] ({x0-0.55},-0.0) -- ({x0+len(COLS)*cx-0.6},0);")
b.append(f"\\draw[art, line width=0.8pt] ({x0+2.5*cx},0.9) -- ({x0+2.5*cx},{-len(GROUPS)*ry-0.1});")
for i, g in enumerate(GROUPS):
    y = -(i + 0.6) * ry
    if i % 2 == 0:
        b.append(f"\\fill[wash] (0,{y-ry/2}) rectangle ({x0+len(COLS)*cx-0.6},{y+ry/2});")
    b.append(f"\\node[anchor=east, font=\\sffamily\\scriptsize] at ({x0-0.7},{y}) {{{tex(g['g'])}}};")
    s = set(g["sig"].split())
    for j, (k, _) in enumerate(COLS):
        x = x0 + j * cx
        if k in s:
            if k in GOOD: b.append(f"\\fill[ink] ({x},{y}) circle (0.11);")
            else: b.append(f"\\node[regular polygon, regular polygon sides=6, fill=art, inner sep=0pt, minimum size=0.28cm] at ({x},{y}) {{}};")
        else:
            b.append(f"\\draw[ink!25] ({x},{y}) circle (0.05);")
b.append(f"\\node[anchor=north west, font=\\sffamily\\tiny, text=mute, text width=12cm] at (0,{-(len(GROUPS)+0.3)*ry}) "
         f"{{Left of the red line: what makes an owner easy to see (black dots). Right: what makes it harder (red hexagons).}};")
b.append("\\end{tikzpicture}")
W("fig_corp_visibility.tex", "\n".join(b) + "\n")

if __name__ == "__main__":
    print(json.dumps({k: out[k] for k in ("stats", "statements", "concealing_statements", "no_owner_active", "shared_addresses", "lanes")}, indent=1))
