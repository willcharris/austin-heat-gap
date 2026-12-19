import truststore
truststore.inject_into_ssl()
import json, urllib.request, datetime, pathlib
IDS = {"rec_centers": "8dff-2vkt", "senior_centers": "3yna-uh9e", "libraries": "tc36-hn4j"}
BASE = "https://data.austintexas.gov"
out = pathlib.Path("data/raw"); out.mkdir(parents=True, exist_ok=True)

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "austin-heat-gap/0.1"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

for name, vid in IDS.items():
    print("=" * 60); print(name, vid)
    try:
        meta = get(f"{BASE}/api/views/{vid}.json")
        upd = meta.get("rowsUpdatedAt")
        print("title:", meta.get("name"))
        print("rows updated:", datetime.datetime.fromtimestamp(upd, datetime.UTC).date() if upd else None)
        print("columns:", [(c["fieldName"], c.get("dataTypeName")) for c in meta.get("columns", [])])
        rows = get(f"{BASE}/resource/{vid}.json?$limit=5000")
        (out / f"austin_{name}_{vid}.json").write_text(json.dumps(rows))
        print("row count:", len(rows))
        for r in rows[:3]:
            print(json.dumps(r)[:400])
    except Exception as e:
        print("FAILED:", repr(e))
