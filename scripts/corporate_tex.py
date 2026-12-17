# Figure writer for corporate.py (executed inside it: uses BRANDS, JUR, matrix, trees, ubo, enf, summary, HERE).
# Writes gen/fig_corp_matrix.tex, fig_corp_tree_*.tex, fig_corp_ubo.tex, fig_corp_alliance.tex, fig_corp_enforce.tex.
import math as _m


def tex(s):
    return (str(s).replace("\\", "/").replace("&", "\\&").replace("%", "\\%").replace("#", "\\#").replace("_", "\\_")
            .replace("$", "\\$"))


def W(name, body):
    open(os.path.join(HERE, "gen", name), "w").write(body)


STYLES = r"""
\tikzset{
 corp/.style={font=\sffamily},
 op/.style={rounded corners=2.5pt, fill=art, draw=art, text=white, font=\sffamily\scriptsize\bfseries, align=center, inner sep=3pt, text width=#1},
 tech/.style={rounded corners=2.5pt, fill=white, draw=art, dashed, text=art, font=\sffamily\scriptsize\bfseries, align=center, inner sep=3pt, text width=#1},
 hold/.style={rounded corners=2.5pt, fill=white, draw=ink, text=ink, font=\sffamily\scriptsize, align=center, inner sep=3pt, text width=#1},
 abroad/.style={rounded corners=2.5pt, fill=ink, draw=ink, text=white, font=\sffamily\scriptsize\bfseries, align=center, inner sep=3pt, text width=#1},
 person/.style={rounded corners=7pt, fill=wash, draw=mute, text=ink, font=\sffamily\scriptsize, align=center, inner sep=3pt, text width=#1},
 nochain/.style={rounded corners=2.5pt, fill=white, draw=mute, dashed, text=mute, font=\sffamily\scriptsize, align=center, inner sep=3pt, text width=#1},
 own/.style={-{Stealth[length=4pt]}, draw=ink!70, line width=0.6pt},
 pct/.style={font=\sffamily\tiny, text=mute, fill=white, inner sep=1pt},
}"""
W("fig_corp_styles.tex", STYLES + "\n")

# ---------------------------------------------------------------- A. licence matrix
order = list(BRANDS)
cols = list(JUR)
cw, rh, lw = 0.92, 0.37, 5.0            # column width, row height (cm), label area
L = [r"\begin{tikzpicture}[corp, x=1cm, y=1cm]"]
nat = [c for c in cols if JUR[c][2] == "national"]; hub = [c for c in cols if JUR[c][2] == "hub"]
x0 = lambda i: lw + i * cw
top = 0.0
# tier bands
for grp, lab in ((nat, "Tier 1 \\textperiodcentered{} national markets"), (hub, "Tier 1 \\textperiodcentered{} international hubs")):
    a, b = cols.index(grp[0]), cols.index(grp[-1])
    L.append(rf"\fill[{'wash' if grp is nat else 'art!8'}] ({x0(a)-cw/2+0.03:.2f},{top+1.55:.2f}) rectangle ({x0(b)+cw/2-0.03:.2f},{top+1.95:.2f});")
    L.append(rf"\node[font=\sffamily\scriptsize\bfseries, text={'ink' if grp is nat else 'art'}] at ({(x0(a)+x0(b))/2:.2f},{top+1.75:.2f}) {{{lab}}};")
for i, c in enumerate(cols):
    code, regname, _ = JUR[c]
    L.append(rf"\node[font=\sffamily\small\bfseries] at ({x0(i):.2f},{top+1.2:.2f}) {{{code}}};")
    L.append(rf"\node[font=\sffamily\tiny, text=mute, rotate=0, align=center, text width={cw-0.05:.2f}cm] at ({x0(i):.2f},{top+0.8:.2f}) {{{tex(regname)}}};")
L.append(rf"\node[font=\sffamily\scriptsize\bfseries, anchor=east] at ({x0(len(cols))+0.55:.2f},{top+1.2:.2f}) {{n}};")
y = top
prev = None
for k in order:
    b = BRANDS[k]
    y -= rh
    if b["group"] != prev and prev is not None:
        L.append(rf"\draw[mute!35, line width=0.3pt] (0,{y+rh/2:.2f}) -- ({x0(len(cols))+0.6:.2f},{y+rh/2:.2f});")
    if b["group"] != prev:
        L.append(rf"\node[anchor=west, font=\sffamily\tiny, text=mute] at (2.35,{y:.2f}) {{{tex(b['group'])}}};")
    prev = b["group"]
    lab = tex(b["label"]) + ("$^{\\ast}$" if not b["data"] else "")
    L.append(rf"\node[anchor=west, font=\sffamily\scriptsize] at (0,{y:.2f}) {{{lab}}};")
    n = 0
    for i, c in enumerate(cols):
        cell = matrix[k][c]
        if (len(order) - order.index(k)) % 2 == 0:
            pass
        if not cell:
            L.append(rf"\fill[mute!25] ({x0(i):.2f},{y:.2f}) circle (0.6pt);"); continue
        wl = (k == "betano" and c == "uk")
        if cell["cls"] == "S" and not wl:
            L.append(rf"\fill[art] ({x0(i):.2f},{y:.2f}) circle (4.2pt);"); n += 1
        elif wl:
            L.append(rf"\draw[art, line width=1pt] ({x0(i):.2f},{y:.2f}) circle (3.6pt); \fill[art] ({x0(i):.2f},{y:.2f}) circle (1.6pt);"); n += 1
        elif cell["cls"] == "L":
            L.append(rf"\draw[art, line width=1pt] ({x0(i):.2f},{y:.2f}) circle (3.6pt);"); n += 1
        else:
            L.append(rf"\fill[mute!60] ({x0(i)-0.08:.2f},{y-0.08:.2f}) rectangle ({x0(i)+0.08:.2f},{y+0.08:.2f});")
    L.append(rf"\node[anchor=east, font=\sffamily\scriptsize\bfseries, text={'art' if n else 'mute'}] at ({x0(len(cols))+0.55:.2f},{y:.2f}) {{{n}}};")
# UK column highlight (where the report's bettors live)
ui = cols.index("uk")
L.insert(1, rf"\draw[art, line width=0.5pt, rounded corners=3pt] ({x0(ui)-cw/2+0.06:.2f},{y-0.25:.2f}) rectangle ({x0(ui)+cw/2-0.06:.2f},{top+1.45:.2f});")
# legend
ly = y - 0.75
leg = [(r"\fill[art] (0,0) circle (4.2pt);", "licence covers fixed-odds sports betting (B2C)"),
       (r"\draw[art, line width=1pt] (0,0) circle (3.6pt); \fill[art] (0,0) circle (1.6pt);", "on another company's licence (white label)"),
       (r"\draw[art, line width=1pt] (0,0) circle (3.6pt);", "licensed; the register does not state the type"),
       (r"\fill[mute!60] (-0.08,-0.08) rectangle (0.08,0.08);", "licensed for other gambling only (casino, poker, slots)")]
for j, (g, t) in enumerate(leg):
    lx = (j % 2) * 8.2; yy = ly - (j // 2) * 0.42
    L.append(rf"\begin{{scope}}[shift={{({lx+0.15:.2f},{yy:.2f})}}]{g}\end{{scope}}")
    L.append(rf"\node[anchor=west, font=\sffamily\scriptsize] at ({lx+0.4:.2f},{yy:.2f}) {{{t}}};")
L.append(r"\end{tikzpicture}")
W("fig_corp_matrix.tex", "\n".join(L) + "\n")


# ---------------------------------------------------------------- B. ownership trees
def layout(nodes, edges, hgap, vgap):
    ch = defaultdict(list); par = defaultdict(list)
    for a, b_, _ in edges: ch[a].append(b_); par[b_].append(a)
    lvl = {}
    def L_(n):
        if n in lvl: return lvl[n]
        lvl[n] = 0 if not par[n] else 1 + max(L_(p) for p in par[n]); return lvl[n]
    for n in nodes: L_(n)
    # push leaves (licensees) to the bottom row of their own column only if they are operators
    x = {}; nxt = [0.0]
    def place(n):
        if n in x: return x[n]
        kids = [c for c in ch[n] if lvl[c] > lvl[n]]
        if not kids:
            x[n] = nxt[0]; nxt[0] += 1; return x[n]
        xs = [place(c) for c in sorted(kids, key=lambda c: nodes[c]["label"])]
        x[n] = sum(xs) / len(xs); return x[n]
    roots = sorted([n for n in nodes if not par[n]], key=lambda n: (nodes[n]["type"] != "person", nodes[n]["label"]))
    for r in roots: place(r)
    # co-owners of one company: spread them symmetrically above it, then push apart any overlaps on a level
    for lv in sorted(set(lvl.values())):
        row = [n for n in nodes if lvl[n] == lv]
        byc = defaultdict(list)
        for n in row:
            kids = [c for c in ch[n] if lvl[c] > lvl[n]]
            if kids: byc[min(kids, key=lambda c: lvl[c])].append(n)
        for c, ps in byc.items():
            if len(ps) > 1:
                ps.sort(key=lambda n: nodes[n]["label"])
                for i, n in enumerate(ps): x[n] = x[c] + (i - (len(ps) - 1) / 2)
        # an owner that skips a level (owns a company further down) goes to the side, so its arrow does not cross
        for c, ps in byc.items():
            if len(ps) == 1 and lvl[c] > lv + 1 and len(row) > 1:
                others = [x[m] for m in row if m != ps[0]]
                x[ps[0]] = max(max(others) + 1, x[c] + 1)
    for lv in sorted(set(lvl.values()), reverse=True):
        row = sorted([n for n in nodes if lvl[n] == lv], key=lambda n: x[n])
        for i in range(1, len(row)):
            if x[row[i]] - x[row[i - 1]] < 1: x[row[i]] = x[row[i - 1]] + 1
    return {n: (x[n] * hgap, -lvl[n] * vgap) for n in nodes}


STY = dict(operator="op", tech="tech", company="hold", foreign="abroad", person="person", nochain="nochain")
for g, t in trees.items():
    hgap, vgap, tw = 2.75, 1.25, 2.35
    pos = layout(t["nodes"], t["edges"], hgap, vgap)
    ids = {n: f"n{i}" for i, n in enumerate(sorted(t["nodes"]))}
    L = [r"\begin{tikzpicture}[corp, baseline=(current bounding box.north)]"]
    for n, (px, py) in sorted(pos.items()):
        d = t["nodes"][n]
        sub = d.get("sub", "")
        if d.get("uk_account"): sub = f"UK licence {d['uk_account']}"
        if d["type"] == "foreign": sub = "registered in " + sub
        subt = sub if d["type"] == "person" else tex(sub)
        lab = tex(d["label"]) + (r"\\[-1pt]{\fontsize{5.5}{6}\selectfont\mdseries " + subt + "}" if sub else "")
        L.append(rf"\node[{STY[d['type']]}={tw}cm] ({ids[n]}) at ({px:.2f},{py:.2f}) {{{lab}}};")
    for a, b_, bd in t["edges"]:
        lab = "" if t["nodes"][a]["type"] == "person" else rf"node[pct] {{{bd}}}"
        L.append(rf"\draw[own] ({ids[a]}) -- {lab} ({ids[b_]});")
    # register-named licence holders for the group, as chips under the tree
    regs_ = [(cc, w) for cc, w in t["registered"]]
    if regs_:
        miny = min(p[1] for p in pos.values()); minx = min(p[0] for p in pos.values()); maxx = max(p[0] for p in pos.values())
        width = max(maxx - minx + tw, 6.6)
        chips = " ".join(rf"\mbox{{\colorbox{{wash}}{{\textcolor{{art}}{{\bfseries {JUR[cc][0]}}}\,{tex(w)}}}}}" for cc, w in regs_)
        L.append(rf"\node[anchor=north west, font=\sffamily\tiny, text width={width:.2f}cm, align=left] at ({minx - tw/2:.2f},{miny - 0.75:.2f}) "
                 rf"{{\textcolor{{mute}}{{Licence holders the registers name for this group (no ownership link published in the UK register):}}\\[1pt] {chips}}};")
    L.append(r"\end{tikzpicture}")
    W(f"fig_corp_tree_{re.sub(r'[^a-z0-9]', '', g.lower())}.tex", "\n".join(L) + "\n")


# ---------------------------------------------------------------- C. ownership rings (UBO)
L = [r"\begin{tikzpicture}[corp]"]
for j, (g, u) in enumerate(ubo.items()):
    cx, cy = (j % 3) * 5.6, -(j // 3) * 6.4
    path = u["path"]
    n = len(path)
    r0, dr = 0.32, 0.27
    L.append(rf"\begin{{scope}}[shift={{({cx:.2f},{cy:.2f})}}]")
    for i in range(n - 1, -1, -1):
        name, typ, bd = path[i]
        r = r0 + i * dr
        if i == 0: fill = "art"
        elif i == n - 1: fill = {"foreign": "ink", "person": "mute!45", "company": "ink!55", "nochain": "mute!25"}.get(typ, "ink!40")
        else: fill = f"art!{max(8, 40 - 7 * i)}"
        L.append(rf"\fill[{fill}] (0,0) circle ({r:.2f});")
        L.append(rf"\draw[white, line width=0.8pt] (0,0) circle ({r:.2f});")
    # crosshair
    R_ = r0 + (n - 1) * dr
    L.append(rf"\draw[mute!50, line width=0.25pt] ({-R_-0.25:.2f},0) -- ({R_+0.25:.2f},0) (0,{-R_-0.25:.2f}) -- (0,{R_+0.25:.2f});")
    L.append(rf"\node[font=\sffamily\small\bfseries, anchor=south] at (0,{R_+0.32:.2f}) {{{tex(g)}}};")
    # labels: outermost (ultimate) above-left, licensee centre, count below
    top_lab = " \\& ".join(tex(x) for x in u["tops"]) if u["tops"] else tex(path[-1][0])
    kind = {"foreign": "registered abroad: the UK register ends here", "person": "individuals (beneficial owners)",
            "company": "UK plc, no person with significant control filed",
            "nochain": "corporate owner with no registration number given"}[u["top_types"][0] if u["top_types"] else "company"]
    L.append(rf"\node[font=\sffamily\scriptsize, align=center, text width=5.1cm, anchor=north] at (0,{-R_-0.3:.2f}) "
             rf"{{\textbf{{{n-1}}} layer{'s' if n-1 != 1 else ''} between the licensee and \\ \textcolor{{art}}{{\bfseries {top_lab}}}\\[-1pt]"
             rf"\textcolor{{mute}}{{\tiny {kind}}}}};")
    L.append(rf"\node[font=\sffamily\tiny, text=white, align=center, text width=0.9cm] at (0,0) {{licensee}};" if n > 1 else "")
    L.append(r"\end{scope}")
L.append(r"\end{tikzpicture}")
W("fig_corp_ubo.tex", "\n".join(L) + "\n")

# Per-group ring legends (layer names) as a compact table
rows = []
for g, u in ubo.items():
    steps = r" $\leftarrow$ ".join(tex(nm) + (rf"\,{{\color{{mute}}({bd})}}" if bd else "") for nm, _, bd in u["path"])
    rows.append(rf"\textbf{{{tex(g)}}} & {steps} \\")
W("tab_corp_ubo.tex", "\\begin{tabular}{@{}>{\\raggedright\\arraybackslash}p{1.7cm}>{\\raggedright\\arraybackslash}p{14.4cm}@{}}\n\\toprule\n"
  "Group & Licensee $\\leftarrow$ owner $\\leftarrow$ \\dots{} $\\leftarrow$ last owner on record (share band from the PSC filing)\\\\\\midrule\n"
  + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")

# ---------------------------------------------------------------- D. alliance map
# Links: shared UK licence account (derived from the register), common group (registers / Companies House) and
# platform supply (trade press, as in Section 8).
uk_acct = {k: BRANDS[k]["uk"][0] for k in BRANDS if BRANDS[k]["uk"] and matrix[k]["uk"]}
shared = defaultdict(list)
for k, a in uk_acct.items(): shared[a].append(k)
shared = {a: ks for a, ks in shared.items() if len(ks) > 1}
HUBS = OrderedDict([
    ("Flutter", ("group", ["paddypower", "betfair_sb", "betfair_ex", "skybet"])),
    ("Entain", ("group", ["coral", "ladbrokes"])),
    ("evoke", ("group", ["williamhill", "sport888"])),
    ("Betsson", ("group", ["betsson", "nordicbet"])),
    ("BV Gaming licence", ("licence", ["betvictor", "betano"])),
    ("FDJ United", ("group", ["unibet"])),
    ("Kambi", ("platform", ["unibet", "leovegas", "casumo", "grosvenor", "livescore", "virginbet"])),
    ("Enzo / LiveScore", ("group", ["livescore", "virginbet"])),
])
ring = []
for h, (_, ks) in HUBS.items():
    for k in ks:
        if k not in ring: ring.append(k)
N = len(ring); Rb, Rh = 5.0, 2.55
ang = {k: 90 - (i + 0.5) * 360 / N for i, k in enumerate(ring)}
L = [r"\begin{tikzpicture}[corp]"]
for rr in (Rb + 0.85, Rb, Rh, 0.9):
    L.append(rf"\draw[mute!18, line width=0.3pt] (0,0) circle ({rr});")
L.append(r"\draw[mute!25, line width=0.25pt] (-6.2,0) -- (6.2,0) (0,-6.2) -- (0,6.2);")
hpos = {}
for h, (typ, ks) in HUBS.items():
    a = [ang[k] for k in ks]
    # circular mean
    mx = sum(_m.cos(_m.radians(t)) for t in a); my = sum(_m.sin(_m.radians(t)) for t in a)
    th = _m.degrees(_m.atan2(my, mx)); hpos[h] = (Rh * _m.cos(_m.radians(th)), Rh * _m.sin(_m.radians(th)), th)
for h, (typ, ks) in HUBS.items():
    hx, hy, _ = hpos[h]
    for k in ks:
        bx, by = Rb * _m.cos(_m.radians(ang[k])), Rb * _m.sin(_m.radians(ang[k]))
        st = dict(group="ink!75, line width=0.9pt", licence="art, line width=1.6pt",
                  platform="art!70, line width=0.8pt, dashed")[typ]
        L.append(rf"\draw[{st}] ({hx:.2f},{hy:.2f}) .. controls ({hx*1.35:.2f},{hy*1.35:.2f}) and ({bx*0.8:.2f},{by*0.8:.2f}) .. ({bx:.2f},{by:.2f});")
for h, (typ, ks) in HUBS.items():
    hx, hy, _ = hpos[h]
    if typ == "group":
        L.append(rf"\node[draw=ink, fill=white, line width=0.8pt, minimum size=0.9cm, regular polygon, regular polygon sides=6, inner sep=0pt] at ({hx:.2f},{hy:.2f}) {{}};")
    elif typ == "licence":
        L.append(rf"\node[draw=art, fill=art, minimum size=0.95cm, regular polygon, regular polygon sides=6, inner sep=0pt] at ({hx:.2f},{hy:.2f}) {{}};")
    else:
        L.append(rf"\node[draw=art, fill=white, dashed, line width=0.8pt, circle, minimum size=1.0cm] at ({hx:.2f},{hy:.2f}) {{}};")
    tc = "white" if typ == "licence" else ("art" if typ == "platform" else "ink")
    L.append(rf"\node[font=\sffamily\tiny\bfseries, text={tc}, align=center, text width=1.2cm] at ({hx:.2f},{hy:.2f}) {{{tex(h).replace(' / ', '/ ').replace(' licence', '\\\\licence')}}};")
# shared UK licence: an arc just outside the ring joining the brands that trade under one licence
for a_, ks in shared.items():
    ks = [k for k in ks if k in ang]
    if len(ks) < 2: continue
    a1, a2 = sorted(ang[k] for k in ks)
    if a2 - a1 > 180: a1, a2 = a2, a1 + 360
    L.append(rf"\draw[art, line width=2.2pt, line cap=round] ({a1:.1f}:{Rb+0.0:.2f}) arc[start angle={a1:.1f}, end angle={a2:.1f}, radius={Rb:.2f}];")
for k in ring:
    t_ = ang[k]; bx, by = Rb * _m.cos(_m.radians(t_)), Rb * _m.sin(_m.radians(t_))
    L.append(rf"\fill[art] ({bx:.2f},{by:.2f}) circle (3pt); \fill[white] ({bx:.2f},{by:.2f}) circle (1.2pt);")
    lx, ly = (Rb + 0.25) * _m.cos(_m.radians(t_)), (Rb + 0.25) * _m.sin(_m.radians(t_))
    anchor = "west" if _m.cos(_m.radians(t_)) > 0.15 else ("east" if _m.cos(_m.radians(t_)) < -0.15 else ("south" if by > 0 else "north"))
    L.append(rf"\node[anchor={anchor}, font=\sffamily\scriptsize] at ({lx:.2f},{ly:.2f}) {{{tex(BRANDS[k]['label'])}}};")
# legend
L.append(r"\begin{scope}[shift={(-6.6,-6.3)}]")
L.append(r"\draw[ink!75, line width=0.9pt] (0,0) -- (0.6,0); \node[anchor=west, font=\sffamily\scriptsize] at (0.7,0) {same group (registers, Companies House)};")
L.append(r"\draw[art, line width=1.6pt] (0,-0.4) -- (0.6,-0.4); \node[anchor=west, font=\sffamily\scriptsize] at (0.7,-0.4) {same UK licence (Gambling Commission register; also the arcs on the ring)};")
L.append(r"\draw[art!70, line width=0.8pt, dashed] (0,-0.8) -- (0.6,-0.8); \node[anchor=west, font=\sffamily\scriptsize] at (0.7,-0.8) {platform or odds supply (trade press, Section~\ref{sec:engines})};")
L.append(r"\end{scope}")
L.append(r"\end{tikzpicture}")
W("fig_corp_alliance.tex", "\n".join(L) + "\n")

# ---------------------------------------------------------------- E. enforcement timeline
def dnum(d):
    y_, m_, dd = map(int, d.split("-")); return y_ + (m_ - 1) / 12 + (dd - 1) / 365
t0, t1 = dnum(summary["uk_range"][0]) - 0.05, dnum(summary["uk_range"][1]) + 0.05
groups = []
for e in enf:
    if e["group"] not in groups: groups.append(e["group"])
sx = 12.0 / (t1 - t0); gl = 3.0
L = [r"\begin{tikzpicture}[corp]"]
for i, g in enumerate(groups):
    yy = -i * 0.75
    L.append(rf"\node[anchor=east, font=\sffamily\scriptsize\bfseries] at ({gl-0.15:.2f},{yy:.2f}) {{{tex(g)}}};")
    L.append(rf"\draw[mute!30, line width=0.3pt] ({gl:.2f},{yy:.2f}) -- ({gl+12:.2f},{yy:.2f});")
yb = -(len(groups) - 1) * 0.75 - 0.6
L.append(rf"\draw[ink, line width=0.4pt] ({gl:.2f},{yb:.2f}) -- ({gl+12:.2f},{yb:.2f});")
for yr in range(int(t0) + 1, int(t1) + 1):
    xx = gl + (yr - t0) * sx
    L.append(rf"\draw[ink] ({xx:.2f},{yb:.2f}) -- ({xx:.2f},{yb-0.1:.2f}); \node[font=\sffamily\scriptsize, anchor=north] at ({xx:.2f},{yb-0.1:.2f}) {{{yr}}};")
    L.append(rf"\draw[mute!20, line width=0.3pt] ({xx:.2f},{yb:.2f}) -- ({xx:.2f},0.4);")
seen = defaultdict(int)
for e in enf:
    i = groups.index(e["group"]); yy = -i * 0.75; xx = gl + (dnum(e["date"]) - t0) * sx
    key = (e["group"], e["date"]); off = seen[key] * 0.0; seen[key] += 1
    if e["kind"] == "Sanction":
        L.append(rf"\fill[art] ({xx:.2f},{yy:.2f}) circle (3.2pt);")
    else:
        L.append(rf"\draw[art, line width=1pt, fill=white] ({xx:.2f},{yy:.2f}) circle (3pt);")
    if seen[key] == 1:
        n_same = sum(1 for f in enf if (f["group"], f["date"]) == key)
        lab = tex(e["licensee"].replace(" Limited", "")) + (f" +{n_same-1}" if n_same > 1 else "")
        nth = sum(1 for f in enf if f["group"] == e["group"] and f["date"] < e["date"] and
                  (f["date"] == min(g["date"] for g in enf if (g["group"], g["date"]) == (f["group"], f["date"]))))
        nth = len({f["date"] for f in enf if f["group"] == e["group"] and f["date"] < e["date"]})
        below = nth % 2 == 1
        L.append(rf"\node[font=\sffamily\tiny, text=mute, anchor={'north' if below else 'south'}] at ({xx:.2f},{yy+(-0.1 if below else 0.1):.2f}) {{{lab}}};")
L.append(rf"\fill[art] ({gl:.2f},{yb-0.9:.2f}) circle (3.2pt); \node[anchor=west, font=\sffamily\scriptsize] at ({gl+0.15:.2f},{yb-0.9:.2f}) {{sanction (penalty, warning or licence conditions)}};")
L.append(rf"\draw[art, line width=1pt, fill=white] ({gl+6.6:.2f},{yb-0.9:.2f}) circle (3pt); \node[anchor=west, font=\sffamily\scriptsize] at ({gl+6.75:.2f},{yb-0.9:.2f}) {{settlement (payment in lieu, public statement)}};")
L.append(r"\end{tikzpicture}")
W("fig_corp_enforce.tex", "\n".join(L) + "\n")
