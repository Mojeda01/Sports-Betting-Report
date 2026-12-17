"""Loaders for the regulator registers saved in corporate/raw/ (stdlib only).
Each loader returns a list of rows: dict(name=licensee, text=everything searchable, kind=licence description)."""
import csv, glob, html, os, re, zipfile, subprocess

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(HERE, "corporate", "raw")


def latest(cc):
    return sorted(glob.glob(os.path.join(RAW, "regulators", cc, "*")))[-1]


def _csv(p):
    return list(csv.DictReader(open(p, encoding="utf-8")))


def _text(p):
    t = open(p, encoding="utf-8", errors="replace").read()
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
    s = html.unescape(re.sub(r"<[^>]+>", " | ", t))
    return re.sub(r"(\s*\|\s*)+", " | ", s)


def _xlsx_rows(p):
    """Rows of the first sheet as lists, placed by column letter (namespace prefixes such as x: are allowed)."""
    z = zipfile.ZipFile(p)
    ss = []
    if "xl/sharedStrings.xml" in z.namelist():
        ss = [html.unescape(re.sub("<[^>]+>", "", m)) for m in
              re.findall(r"<(?:\w+:)?si>(.*?)</(?:\w+:)?si>", z.read("xl/sharedStrings.xml").decode("utf-8-sig"), re.S)]
    out = []
    sheet = z.read("xl/worksheets/sheet1.xml").decode("utf-8-sig")
    for row in re.findall(r"<(?:\w+:)?row[^>]*>(.*?)</(?:\w+:)?row>", sheet, re.S):
        cells = {}
        for attrs, body in re.findall(r"<(?:\w+:)?c\b([^>]*?)(?:/>|>(.*?)</(?:\w+:)?c>)", row, re.S):
            ref = re.search(r'r="([A-Z]+)', attrs)
            col = 0
            for ch in ref.group(1): col = col * 26 + ord(ch) - 64
            v = re.search(r"<(?:\w+:)?v>(.*?)</(?:\w+:)?v>", body or "", re.S)
            if 't="s"' in attrs and v: val = ss[int(v.group(1))]
            elif 't="inlineStr"' in attrs: val = html.unescape(re.sub("<[^>]+>", "", body))
            elif v: val = html.unescape(v.group(1))
            else: continue
            cells[col - 1] = val.strip()
        out.append([cells.get(i, "") for i in range(max(cells) + 1)] if cells else [])
    return out


def uk():
    d = os.path.join(RAW, "gc")
    acc = {r["Account Number"]: r["Licence Account Name"] for r in _csv(os.path.join(d, "businesses.csv"))}
    extra = {}
    for f, col in (("domain-names.csv", "Domain Name"), ("trading-names.csv", "Trading Name")):
        for r in _csv(os.path.join(d, f)):
            if r["Status"] == "Active": extra.setdefault(r["Account Number"], []).append(r[col])
    lic = {}
    for r in _csv(os.path.join(d, "licences.csv")):
        if r["Status"] == "Active": lic.setdefault(r["Account Number"], []).append(f'{r["Type"]} {r["Activity"]}')
    return [dict(name=n, id=a, kind="; ".join(sorted(set(lic.get(a, [])))),
                 text=" ".join([n] + extra.get(a, []))) for a, n in acc.items()]


def mt():
    rows = _csv(os.path.join(latest("mt"), "mga_register_parsed.csv"))
    return [dict(name=r["company_name"], id=r["Authorisation Number"],
                 kind=f'{r["Authorisation type"]} ({r["Status"]})', text=r["company_name"]) for r in rows]


def de():
    rows = _csv(os.path.join(latest("de"), "ggl_whitelist_parsed.csv"))
    return [dict(name=r["name"], id="", kind=r["type"], text=f'{r["name"]} {r["websites"]}') for r in rows]


def dk():
    rows = _csv(os.path.join(latest("dk"), "spillemyndigheden_parsed.csv"))
    return [dict(name=r["Udbyder"], id="", kind=r["Tilladelser"], text=f'{r["Udbyder"]} {r["Domæner"]}') for r in rows]


def es():
    rows = _csv(os.path.join(latest("es"), "dgoj_operadores_parsed.csv"))
    return [dict(name=r["operator"], id="", kind="licensed online operator (DGOJ)", text=f'{r["operator"]} {r["domains"]}')
            for r in rows]


def it():
    rows = _csv(os.path.join(latest("it"), "adm_concessionari_parsed.csv"))
    return [dict(name=r["concessionario"], id=r["codice_concessione"], kind=f'online concession ({r["canale"]})',
                 text=f'{r["concessionario"]} {r["sito"]}') for r in rows]


def nl():
    rows = _csv(os.path.join(latest("nl"), "kansspelwijzer_parsed.csv"))
    return [dict(name=r["name"], id=r["Nummer vergunning"], kind=r["Vergunningtype"],
                 text=f'{r["name"]} {r["Merknaam"]} {r["Website"]}') for r in rows]


def fr():
    s = _text(os.path.join(latest("fr"), "anj_operateurs_agrees.html"))
    s = s[s.find("en cliquant ici."):s.find("Pour contacter")]
    tok = [t.strip(" :") for t in s.split(" | ")]
    tok = [t for t in tok if t]
    out = []
    for i, t in enumerate(tok):
        if t.startswith("Nom d"):
            j = i + 1; sites = []
            while not tok[j].startswith("Catégor"): sites.append(tok[j]); j += 1
            out.append(dict(name=tok[i - 1], id="", kind=tok[j + 1], text=f"{tok[i - 1]} {' '.join(sites)}"))
    return out


def se():
    """Spelinspektionen: one row per licence/listing; online operators are 'Kommersiellt online' (casino) and
    'Kommersiellt vadhållning' (betting). Rows of one licensee are merged."""
    rows = _xlsx_rows(os.path.join(latest("se"), "spelinspektionen_licensregister.xlsx"))
    head = rows[0]; agg = {}
    for r in rows[1:]:
        d = dict(zip(head, r))
        if not d.get("Licenstyp", "").startswith("Kommersiellt") or d.get("Status") != "Aktiv": continue
        a = agg.setdefault(d["Aktör"], dict(name=d["Aktör"], id="", kinds=set(), text=d["Aktör"]))
        a["kinds"].add(d["Licenstyp"]); a["text"] += " " + d.get("Webbadress", "") + " " + d.get("Notering", "")
    return [dict(name=a["name"], id="", kind=", ".join(sorted(a["kinds"])), text=a["text"]) for a in agg.values()]


def gi():
    s = _text(os.path.join(latest("gi"), "licence_holders.html"))
    s = s[s.find("B2C Remote Gambling Operators"):]
    out = []
    s = s.replace("\xa0", " ")
    for m in re.finditer(r"\| (\d+) \| ([^|]+?) \| Approved [Bb]rands((?: \| [^|]+?\(B2[BC]\))+)(?= \|)", s):
        out.append(dict(name=m.group(2).strip(), id=m.group(1), kind=m.group(3).strip(" |").replace(" | ", "; "),
                        text=m.group(2)))
    return out


def im():
    s = _text(os.path.join(latest("im"), "online_register.html"))
    out = []
    for m in re.finditer(r"Company Name \| ([^|]+?) \| Licence Status \| ([^|]+?) \|.*?OGRA Licence type \| ([^|]+?) \|"
                         r" Website Domains? \|((?: [^|]*\|){0,6})", s):
        if m.group(2).strip() != "Active": continue
        out.append(dict(name=m.group(1).strip(), id="", kind=m.group(3).strip(), text=f"{m.group(1)} {m.group(4)}"))
    return out


def ie():
    """Revenue register of remote bookmakers (PDF). One row per licence block (starts at a 7-digit licence ref)."""
    p = os.path.join(latest("ie"), "revenue_register_licensed_remote_bookmakers.pdf")
    t = subprocess.run(["pdftotext", "-layout", p, "-"], capture_output=True, text=True).stdout
    blocks, cur = [], None
    for line in t.splitlines():
        m = re.match(r"\s*(\d{7})\s", line)
        if m: cur = [m.group(1), line]; blocks.append(cur)
        elif cur: cur.append(line)
    out = []
    for b in blocks:
        txt = re.sub(r"\s+", " ", " ".join(b[1:]))
        out.append(dict(name=txt[:90], id=b[0], kind="remote bookmaker's licence", text=txt))
    return out


REGISTERS = dict(uk=uk, mt=mt, gi=gi, im=im, ie=ie, de=de, dk=dk, es=es, fr=fr, it=it, nl=nl, se=se)
