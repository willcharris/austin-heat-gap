import json, csv, math, pathlib

raw = pathlib.Path("data/raw")
sites = []

def add(src, name, addr, lat, lon):
    sites.append({"source": src, "name": name, "address": addr,
                  "lat": float(lat) if lat not in (None, "") else None,
                  "lon": float(lon) if lon not in (None, "") else None})

for r in json.load(open(raw / "austin_rec_centers_8dff-2vkt.json")):
    loc = r.get("location_1") or {}
    add("rec", r.get("recreation_centers"), r.get("address"), loc.get("latitude"), loc.get("longitude"))

for r in json.load(open(raw / "austin_senior_centers_3yna-uh9e.json")):
    c = (r.get("location1") or {}).get("coordinates") or [None, None]
    add("senior", r.get("recreation_centers"), r.get("address"), c[1], c[0])

lib_drift = []
for r in json.load(open(raw / "austin_libraries_tc36-hn4j.json")):
    a = r.get("address") or {}
    street = ""
    try:
        street = json.loads(a.get("human_address", "{}")).get("address", "")
    except Exception:
        pass
    add("library", r.get("name"), street, a.get("latitude"), a.get("longitude"))
    try:
        t = r["latitude_longitude"].strip("()").split(",")
        tl, tn = float(t[0]), float(t[1])
        la, lo = float(a["latitude"]), float(a["longitude"])
        lib_drift.append((math.hypot((tl - la) * 111000, (tn - lo) * 96000), r.get("name")))
    except Exception:
        pass

def dist(a, b):
    return math.hypot((a["lat"] - b["lat"]) * 111000,
                      (a["lon"] - b["lon"]) * 96000)

print(f"{len(sites)} sites; missing coords:", sum(s["lat"] is None for s in sites))
bad = [s["name"] for s in sites if s["lat"] and not (30.0 < s["lat"] < 30.7 and -98.2 < s["lon"] < -97.4)]
print("outside Austin box:", bad)
if lib_drift:
    print("library coordinate drift (m): max %.0f, median %.0f" %
          (max(d for d, _ in lib_drift), sorted(d for d, _ in lib_drift)[len(lib_drift) // 2]))

print("\nSites within 100 m of another site (possible duplicates):")
ok = [s for s in sites if s["lat"]]
for i, a in enumerate(ok):
    for b in ok[i + 1:]:
        d = dist(a, b)
        if d < 100:
            print(f"  {d:.0f} m: [{a['source']}] {a['name']}  <->  [{b['source']}] {b['name']}")

pathlib.Path("data/processed").mkdir(parents=True, exist_ok=True)
with open("data/processed/cool_places_draft.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["source", "name", "address", "lat", "lon"])
    w.writeheader(); w.writerows(sites)

print("\nAll sites:")
for s in sites:
    print(f"  [{s['source']:6}] {s['name']} | {s['address']} | {s['lat']}, {s['lon']}")
