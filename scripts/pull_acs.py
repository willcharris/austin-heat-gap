import truststore
truststore.inject_into_ssl()
import os, csv, requests

key = os.environ.get("CENSUS_API_KEY")
if not key:
    raise SystemExit("CENSUS_API_KEY is not set in this terminal")

BASE = "https://api.census.gov/data/2023/acs/acs5"
male65 = [f"B01001_{i:03d}E" for i in range(20, 26)]
female65 = [f"B01001_{i:03d}E" for i in range(44, 50)]
veh = ["B25044_001E", "B25044_003E", "B25044_010E"]
wanted = ["B01001_001E"] + male65 + female65 + veh

labels = {}
for g in ("B01001", "B25044"):
    r = requests.get(f"{BASE}/groups/{g}.json", timeout=60)
    print(g, "groups status:", r.status_code)
    labels.update({k: v.get("label") for k, v in r.json()["variables"].items()})
print("\nLabel check (verify these before using the numbers):")
for v in wanted:
    print(f"  {v}: {labels.get(v)}")

params = {"get": "NAME," + ",".join(wanted), "for": "block group:*",
          "in": "state:48 county:453", "key": key}
r = requests.get(BASE, params=params, timeout=120)
print("\ndata status:", r.status_code)
data = r.json()
header, rows = data[0], data[1:]
print("rows:", len(rows))
gi = [header.index(c) for c in ("state", "county", "tract", "block group")]
out_header = ["GEOID"] + header
with open("data/raw/acs2023_bg_travis.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(out_header)
    for row in rows:
        w.writerow(["".join(row[i] for i in gi)] + row)

vi = [header.index(v) for v in wanted]
neg = sum(1 for row in rows for i in vi if row[i] is None or int(row[i]) < 0)
print("negative or null values (Census sentinel codes):", neg)
zero_pop = sum(1 for row in rows if row[header.index("B01001_001E")] in ("0", None))
print("block groups with zero total population:", zero_pop)
print("saved data/raw/acs2023_bg_travis.csv")
