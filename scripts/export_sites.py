import json
import pandas as pd

feats = []
def add(name, lat, lon, tier, kind):
    feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(float(lon), 5), round(float(lat), 5)]},
                  "properties": {"name": name, "tier": tier, "kind": kind}})

for r in pd.read_csv("data/processed/cool_places_draft.csv").itertuples():
    if "recycled" not in str(r.name).lower():
        add(r.name, r.lat, r.lon, "A", str(r.source))
ad = pd.read_csv("data/processed/cool_places_additions.csv")
for r in ad.itertuples():
    if r.status == "ok" and not str(r.name).startswith("ARCH"):
        add(r.name, r.lat, r.lon, "C", "addition")
add("ARCH proxy (Eighth St Shelter, 501 E 8th St)", 30.26857, -97.73752, "C", "proxy")
for r in json.load(open("data/raw/austin_pool_schedule_xaxa-886r.json", encoding="utf-8")):
    add(r["pool_name"] + " (pool or splash pad)", r["location_1"]["latitude"], r["location_1"]["longitude"], "P", r["pool_type"])
json.dump({"type": "FeatureCollection", "features": feats}, open("site/data/sites.geojson", "w"), separators=(",", ":"))
from collections import Counter
print("sites written:", dict(Counter(f["properties"]["tier"] for f in feats)))
