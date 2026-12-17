"""Public links between bookmakers, from chapter 11 (registers, company reports) and chapter 8 (trade press).
Used only as labels to test against; a pair is 'publicly linked' if it shares an owner, a documented platform,
the same brand in both regions, or both are exchanges."""
OWNER = {
    "flutter": ["paddypower", "betfair_sb_uk", "skybet", "betfair_ex_uk", "betfair_ex_eu"],
    "entain": ["coral", "ladbrokes_uk"],
    "evoke": ["williamhill", "sport888"],
    "fdj_kindred": ["unibet_uk", "unibet_fr", "unibet_nl", "unibet_se"],
    "mgm": ["leovegas", "leovegas_se", "casumo"],
    "betsson": ["betsson", "nordicbet"],
    "winamax": ["winamax_de", "winamax_fr"],
    "banijay": ["betclic_fr", "tipico_de"],
    "livescore": ["livescorebet", "virginbet"],
    "bv_licence": ["betvictor", "betano_uk"],          # Betano is a white label on BV Gaming's UK licence
}
KAMBI = ["livescorebet", "virginbet", "grosvenor", "casumo", "leovegas", "unibet_uk"]   # chapter 11: five on the platform, Unibet takes the feed
EXCHANGES = ["betfair_ex_uk", "betfair_ex_eu", "smarkets", "matchbook"]
OFFSHORE_US = ["mybookieag", "betonlineag", "gtbets", "everygame", "betanysports"]

def tags(bm):
    t = {"owner:" + g for g, v in OWNER.items() if bm in v}
    if bm in KAMBI: t.add("platform:kambi")
    if bm in EXCHANGES: t.add("exchange")
    return t

def linked(a, ra, b, rb):
    if a == b and ra != rb: return True                 # same brand, both regions
    return bool(tags(a) & tags(b))
