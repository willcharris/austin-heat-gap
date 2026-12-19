import truststore
truststore.inject_into_ssl()
import pathlib, collections, shapefile
from shapely.geometry import shape, Point
from shapely.ops import unary_union

base = pathlib.Path("data/raw")
ps = shapefile.Reader(str(base / "tiger_place_tx" / "tl_2023_48_place.shp"))
pf = [f[0] for f in ps.fields[1:]]
ni = pf.index("NAME")
austin = [ps.shape(i) for i, rec in enumerate(ps.records()) if rec[ni] == "Austin"]
city = unary_union([shape(s.__geo_interface__) for s in austin])
minx, miny, maxx, maxy = city.bounds

bs = shapefile.Reader(str(base / "tiger_bg_tx" / "tl_2023_48_bg.shp"))
bf = [f[0] for f in bs.fields[1:]]
ci, la, lo, gi = (bf.index(c) for c in ("COUNTYFP", "INTPTLAT", "INTPTLON", "GEOID"))
counts, geoids = collections.Counter(), collections.defaultdict(list)
for rec in bs.iterRecords():
    x, y = float(rec[lo]), float(rec[la])
    if minx <= x <= maxx and miny <= y <= maxy and city.contains(Point(x, y)):
        counts[rec[ci]] += 1
        geoids[rec[ci]].append(rec[gi])
print("block groups inside Austin by county FIPS:", dict(counts))
print("total:", sum(counts.values()))
print("FIPS reference: 453 Travis, 491 Williamson, 209 Hays")
pathlib.Path("data/processed").mkdir(parents=True, exist_ok=True)
with open("data/processed/austin_block_group_ids.txt", "w") as f:
    for c in sorted(geoids):
        f.write("\n".join(geoids[c]) + "\n")
print("saved data/processed/austin_block_group_ids.txt")
