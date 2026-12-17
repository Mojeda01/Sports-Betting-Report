import json, os, time, urllib.request, urllib.error
BASE="https://pve.tailb9fae1.ts.net:8443/api/v1"; K=os.environ["RESONANCE_KEY"]
def get(p):
    for a in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(BASE+p,headers={"X-API-Key":K}),timeout=90) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429,503): time.sleep(int(e.headers.get("Retry-After",30))); continue
            raise
fx=get("/odds/fixtures?limit=10000")["data"]; out={}
for f in fx:
    rows=[];off=0
    while True:
        r=get(f"/odds/{f['event_id']}?limit=10000&offset={off}"); rows+=r["data"]; time.sleep(0.7)
        if not r.get("more"): break
        off+=10000
    out[f["event_id"]]=rows
json.dump({"fixtures":fx,"odds":out,"credits":get("/odds/credits?limit=10000")},open(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__))), "data", "odds_all.json"),"w"))
print(len(fx),sum(map(len,out.values())))
