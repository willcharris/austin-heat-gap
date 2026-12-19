import truststore
truststore.inject_into_ssl()
import requests, zipfile, pathlib, shapefile
from shapely.geometry import shape, Point
from shapely.ops import unary_union

base = pathlib.Path("data/raw")

# 1. Austin city boundary from Census places (2023)
pdir = base / "tiger_place_tx"
pdir.mkdir(parents=True, exist_ok=True)
pz = pdir / "tl_2023_48_place.zip"
if not pz.exists():
    r = requests.get("https://www2.census.gov/geo/tiger/TIGER2023/PLACE/tl_2023_48_place.zip", timeout=300)
    print("place file status:", r.status_code, "| bytes:", len(r.content))
    r.raise_for_status()
    pz.write_bytes(r.content)
with zipfile.ZipFile(pz) as z:
    z.extractall(pdir)
ps = shapefile.Reader(str(pdir / "tl_2023_48_place.shp"))
pf = [f[0] for f in ps.fields[1:]]
ni = pf.index("NAME")
austin = [ps.shape(i) for i, rec in enumerate(ps.records()) if rec[ni] == "Austin"]
print("places named Austin:", len(austin))
city = unary_union([shape(s.__geo_interface__) for s in austin])

# 2. Travis block groups, count by internal point and by centroid
bs = shapefile.Reader(str(base / "tiger_bg_tx" / "tl_2023_48_bg.shp"))
bf = [f[0] for f in bs.fields[1:]]
ci, la, lo, gi = (bf.index(c) for c in ("COUNTYFP", "INTPTLAT", "INTPTLON", "GEOID"))
n_pt = n_cent = n_travis = 0
for sr in bs.iterShapeRecords():
    rec = sr.record
    if rec[ci] != "453":
        continue
    n_travis += 1
    if city.contains(Point(float(rec[lo]), float(rec[la]))):
        n_pt += 1
    if city.contains(shape(sr.shape.__geo_interface__).centroid):
        n_cent += 1
print("Travis block groups:", n_travis)
print("inside Austin by TIGER internal point:", n_pt)
print("inside Austin by polygon centroid:", n_cent)

# 3. Population-weighted block group centers (URL from memory, unverified)
u = "https://www2.census.gov/geo/docs/reference/cenpop2020/blkgrp/CenPop2020_Mean_BG48.txt"
r = requests.get(u, timeout=120)
print("\ncenter-of-population file status:", r.status_code)
if r.status_code == 200:
    (base / "CenPop2020_Mean_BG48.txt").write_bytes(r.content)
    lines = r.text.splitlines()
    print("header:", lines[0])
    print("rows:", len(lines) - 1)
    print("example:", lines[1])
