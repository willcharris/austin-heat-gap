import truststore
truststore.inject_into_ssl()
import csv, glob, sys
import numpy as np
import rasterio
import shapefile
import planetary_computer
from shapely.geometry import shape
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds, transform_geom
from rasterio.features import rasterize
from pystac_client import Client

date = sys.argv[1]
rows = [r for r in csv.DictReader(open("data/raw/landsat_items_pc.csv", encoding="utf-8"))
        if r["datetime"].startswith(date)]
if not rows:
    raise SystemExit("no scene on " + date)
item_id = rows[0]["id"]
print("scene:", item_id, "| cloud:", rows[0]["cloud"])

want = {l.strip() for l in open("data/processed/austin_block_group_ids.txt", encoding="utf-8")
        if len(l.strip()) == 12 and l.strip().isdigit()}
print("block groups wanted:", len(want))

shp = glob.glob("data/raw/tiger_bg_tx/**/*.shp", recursive=True)
if not shp:
    raise SystemExit("no .shp under data/raw/tiger_bg_tx")
print("shapefile:", shp[0])
sf = shapefile.Reader(shp[0])

cat = Client.open("https://planetarycomputer.microsoft.com/api/stac/v1",
                  modifier=planetary_computer.sign_inplace)
item = next(cat.search(collections=["landsat-c2-l2"], ids=[item_id]).items())
a, q = item.assets["lwir11"], item.assets["qa_pixel"]
rb = a.extra_fields["raster:bands"][0]
scale, offset = rb["scale"], rb["offset"]

bbox = (-98.05, 30.05, -97.45, 30.60)
with rasterio.open(a.href) as src:
    crs = src.crs
    b = transform_bounds("EPSG:4326", crs, *bbox)
    win = from_bounds(*b, transform=src.transform).round_offsets().round_lengths()
    dn = src.read(1, window=win)
    wt = src.window_transform(win)
with rasterio.open(q.href) as src:
    qa = src.read(1, window=win)

recs, shapes = [], []
for sr in sf.iterShapeRecords():
    d = sr.record.as_dict()
    if d["GEOID"] not in want:
        continue
    g = transform_geom("EPSG:4269", crs, sr.shape.__geo_interface__)
    recs.append(dict(geoid=d["GEOID"], lat=float(d["INTPTLAT"]), lon=float(d["INTPTLON"]),
                     aland=float(d["ALAND"]), awater=float(d["AWATER"]), area=shape(g).area))
    shapes.append((g, len(recs)))
n = len(recs)
print("matched block groups:", n)

labels = rasterize(shapes, out_shape=dn.shape, transform=wt, fill=0, dtype="int32")
valid = dn > 0
clear = (qa & 0b11111) == 0
land = ((qa >> 7) & 1) == 0
use = valid & clear & land
temp_c = dn.astype("float64") * scale + offset - 273.15

lab = labels.ravel(); u = use.ravel()
tot = np.bincount(lab, minlength=n + 1)
cnt = np.bincount(lab[u], minlength=n + 1)
sm = np.bincount(lab[u], weights=temp_c.ravel()[u], minlength=n + 1)

MIN_PX = 30
for i, r in enumerate(recs, start=1):
    r["expected_px"] = round(r["area"] / 900.0)
    r["px_window"] = int(tot[i]); r["px_used"] = int(cnt[i])
    r["mean_c"] = sm[i] / cnt[i] if cnt[i] > 0 else float("nan")
    r["water_tiger"] = r["awater"] / (r["aland"] + r["awater"]) if r["aland"] + r["awater"] > 0 else 0.0
    r["removed"] = 1 - cnt[i] / tot[i] if tot[i] > 0 else float("nan")

ok = [r for r in recs if r["px_used"] >= MIN_PX]
order = np.argsort([r["mean_c"] for r in ok]); rank = np.empty(len(ok)); rank[order] = np.arange(len(ok))
for r, k in zip(ok, rank):
    r["pct"] = k / (len(ok) - 1)
for r in recs:
    r.setdefault("pct", float("nan"))

cov = np.array([r["px_window"] / r["expected_px"] if r["expected_px"] else np.nan for r in recs])
print(f"\nblock groups with at least {MIN_PX} usable pixels: {len(ok)} of {n}")
print("coverage (pixels in window / pixels expected from polygon area): median %.3f | below 0.9: %d" %
      (np.nanmedian(cov), int((cov < 0.9).sum())))
rem = np.array([r["removed"] for r in recs]); wt_ = np.array([r["water_tiger"] for r in recs])
m = ~np.isnan(rem)
print("removed-pixel share vs TIGER water share: correlation %.2f" % np.corrcoef(rem[m], wt_[m])[0, 1])
mc = np.array([r["mean_c"] for r in ok])
print("block group mean surface temp, deg C: min %.1f | p5 %.1f | median %.1f | p95 %.1f | max %.1f" %
      (mc.min(), *np.percentile(mc, [5, 50, 95]), mc.max()))

srt = sorted(ok, key=lambda r: r["mean_c"])
def show(title, g):
    print("\n" + title)
    for r in g:
        print(f"  {r['geoid']}  {r['mean_c']:.1f} C  lat {r['lat']:.4f} lon {r['lon']:.4f}  px {r['px_used']}  water {100*r['water_tiger']:.0f}%")
show("8 HOTTEST block groups", srt[::-1][:8])
show("8 COOLEST block groups", srt[:8])

fields = ["geoid", "lat", "lon", "expected_px", "px_window", "px_used", "mean_c", "pct", "water_tiger", "removed"]
with open(f"data/processed/heat_{date}.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore"); w.writeheader(); w.writerows(recs)
print(f"\nwrote data/processed/heat_{date}.csv")
