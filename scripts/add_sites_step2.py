import truststore
truststore.inject_into_ssl()
import json, urllib.parse, urllib.request
from collections import Counter

BASE = "https://geocoding.geo.census.gov/geocoder/locations/"
def one(addr):
    url = BASE + "onelineaddress?address=" + urllib.parse.quote(addr) + "&benchmark=Public_AR_Current&format=json"
    return json.load(urllib.request.urlopen(url, timeout=60))["result"]["addressMatches"]
def parts(street, city, state, zip_):
    q = urllib.parse.urlencode(dict(street=street, city=city, state=state, zip=zip_,
                                    benchmark="Public_AR_Current", format="json"))
    return json.load(urllib.request.urlopen(BASE + "address?" + q, timeout=60))["result"]["addressMatches"]

tries = [
    ("ARCH: East spelled out", lambda: one("500 East 7th Street, Austin, TX 78701")),
    ("ARCH: no zip", lambda: one("500 E 7th St, Austin, TX")),
    ("ARCH: split fields", lambda: parts("500 E 7th St", "Austin", "TX", "78701")),
    ("Eighth St Shelter next door: 501 E 8th St", lambda: one("501 E 8th St, Austin, TX 78701")),
    ("Jonestown: FM 1431", lambda: one("18649 FM 1431, Jonestown, TX 78645")),
    ("Jonestown: Ranch Road 1431", lambda: one("18649 Ranch Road 1431, Jonestown, TX 78645")),
    ("Jonestown: Farm to Market Road", lambda: one("18649 Farm to Market Road 1431, Jonestown, TX 78645")),
    ("Jonestown: with suite, no zip", lambda: one("18649 FM 1431 Ste 6A, Jonestown, TX")),
]
print("GEOCODER RETRIES")
for label, fn in tries:
    try:
        m = fn()
    except Exception as e:
        print(f"  {label}: FAILED {e!r}"); continue
    if not m:
        print(f"  {label}: no match"); continue
    for x in m[:2]:
        c = x["coordinates"]
        print(f"  {label}: {x['matchedAddress']} | lat {c['y']:.5f} lon {c['x']:.5f}")

rows = json.load(open("data/raw/austin_pool_schedule_xaxa-886r.json", encoding="utf-8"))
print("\nPOOL DATASET:", len(rows), "rows")
print("pool_type:", dict(Counter(r.get("pool_type", "?") for r in rows)))
print("status:", dict(Counter(r.get("status", "?") for r in rows)))
print()
miss = 0
for r in sorted(rows, key=lambda r: (r.get("pool_type", ""), r.get("pool_name", ""))):
    loc = r.get("location_1") or {}
    la, lo = loc.get("latitude"), loc.get("longitude")
    if not la or not lo: miss += 1
    try:
        addr = json.loads(loc.get("human_address", "{}")).get("address", "")
    except Exception:
        addr = ""
    pos = f"{float(la):.4f},{float(lo):.4f}" if la and lo else "NO COORDS"
    print(f"  {r.get('pool_type','?'):<13} {r.get('pool_name','?'):<28} {r.get('status','?'):<22} {pos}  {addr}")
print("\nrows without coordinates:", miss)
