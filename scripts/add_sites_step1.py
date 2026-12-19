import truststore
truststore.inject_into_ssl()
import csv, json, urllib.parse, urllib.request

sites = [
    ("ARCH (500 E 7th St)", "500 E 7th St, Austin, TX 78701"),
    ("Asian American Resource Center", "8401 Cameron Rd, Austin, TX 78754"),
    ("Emma S. Barrientos MACC", "600 River St, Austin, TX 78701"),
    ("George Washington Carver Museum", "1165 Angelina St, Austin, TX 78702"),
    ("Travis Co CC Central Austin", "5325 Airport Blvd, Austin, TX 78751"),
    ("Travis Co CC Oak Hill", "8656 State Highway 71 W, Austin, TX 78735"),
    ("Travis Co CC Del Valle", "3518 FM 973 S, Del Valle, TX 78617"),
    ("Travis Co CC Pflugerville", "15822 Foothill Farms Loop, Pflugerville, TX 78660"),
    ("Travis Co CC Jonestown", "18649 FM 1431, Jonestown, TX 78645"),
    ("Travis Co CC Manor", "600 W Carrie Manor St, Manor, TX 78653"),
]
out = []
print("GEOCODER (Census Public_AR_Current)")
for name, addr in sites:
    url = ("https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?address="
           + urllib.parse.quote(addr) + "&benchmark=Public_AR_Current&format=json")
    try:
        data = json.load(urllib.request.urlopen(url, timeout=60))
        m = data["result"]["addressMatches"]
    except Exception as e:
        print(f"  {name}: FAILED {e!r}"); out.append((name, addr, "", "", "", "failed")); continue
    if not m:
        print(f"  {name}: NO MATCH for {addr}"); out.append((name, addr, "", "", "", "no_match")); continue
    c = m[0]["coordinates"]
    inbox = 30.0 <= c["y"] <= 30.7 and -98.2 <= c["x"] <= -97.4
    print(f"  {name}: {m[0]['matchedAddress']} | lat {c['y']:.5f} lon {c['x']:.5f} | matches {len(m)} | in Austin box: {inbox}")
    out.append((name, addr, m[0]["matchedAddress"], c["y"], c["x"], "ok"))
with open("data/processed/cool_places_additions.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["name", "query_address", "matched_address", "lat", "lon", "status"]); w.writerows(out)

print("\nPOOL DATASET xaxa-886r")
url = "https://data.austintexas.gov/resource/xaxa-886r.json?$limit=1000"
raw = urllib.request.urlopen(url, timeout=60).read()
open("data/raw/austin_pool_schedule_xaxa-886r.json", "wb").write(raw)
rows = json.loads(raw)
print("rows:", len(rows))
print("columns:", sorted({k for r in rows for k in r}))
for r in rows[:2]:
    print(json.dumps(r, indent=1)[:1500])
