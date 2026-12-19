import truststore
truststore.inject_into_ssl()
import csv, glob, os, itertools, statistics, urllib.request
from collections import defaultdict
import numpy as np
import rasterio
import shapefile
import planetary_computer
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds, transform_geom
from rasterio.features import rasterize
from pystac_client import Client

tfile = "data/raw/noaa_tmax_mabry.csv"
if not os.path.exists(tfile):
    url = ("https://www.ncei.noaa.gov/access/services/data/v1?dataset=daily-summaries"
           "&stations=USW00013958&startDate=2013-06-01&endDate=2026-08-31"
           "&dataTypes=TMAX&units=standard&format=csv")
    open(tfile, "wb").write(urllib.request.urlopen(url, timeout=120).read())
tmax = {}
for r in csv.DictReader(open(tfile, encoding="utf-8")):
    if r.get("TMAX"):
        tmax[r["DATE"]] = float(r["TMAX"])
print("TMAX days:", len(tmax))

def fl(x):
    try: return float(x)
    except Exception: return 999.0

sc = []
for r in csv.DictReader(open("data/raw/landsat_items_pc.csv", encoding="utf-8")):
    d = r["datetime"][:10]
    if not ("06" <= d[5:7] <= "08"): continue
    if fl(r["cloud"]) > 20: continue
    if tmax.get(d, 0) < 100: continue
    sc.append((d, r["id"], fl(r["cloud"]), tmax[d]))
sc.sort()
print("qualifying scenes (clear, TMAX >= 100 F at Camp Mabry):", len(sc), "(39 expected)")
if len(sc) != 39:
    raise SystemExit("count differs from the earlier check; stopping to find out why")

want = {l.strip() for l in open("data/processed/austin_block_group_ids.txt", encoding="utf-8")
        if len(l.strip()) == 12 and l.strip().isdigit()}
sf = shapefile.Reader(glob.glob("data/raw/tiger_bg_tx/**/*.shp", recursive=True)[0])
raw = []
for sr in sf.iterShapeRecords():
    d = sr.record.as_dict()
    if d["GEOID"] in want:
        raw.append((d["GEOID"], sr.shape.__geo_interface__))
geoids = [g for g, _ in raw]; n = len(raw)
print("block groups:", n)

cat = Client.open("https://planetarycomputer.microsoft.com/api/stac/v1",
                  modifier=planetary_computer.sign_inplace)
bbox = (-98.05, 30.05, -97.45, 30.60)
MIN_PX, KEEP = 30, 0.90
geom_cache, long_rows, summary, pcts = {}, [], [], {}

for d, sid, cloud, tm in sc:
    try:
        item = next(cat.search(collections=["landsat-c2-l2"], ids=[sid]).items())
        a, q = item.assets["lwir11"], item.assets["qa_pixel"]
        rb = a.extra_fields["raster:bands"][0]
        with rasterio.open(a.href) as src:
            crs = src.crs
            b = transform_bounds("EPSG:4326", crs, *bbox)
            win = from_bounds(*b, transform=src.transform).round_offsets().round_lengths()
            dn = src.read(1, window=win); wt = src.window_transform(win)
        with rasterio.open(q.href) as src:
            qa = src.read(1, window=win)
        key = str(crs)
        if key not in geom_cache:
            geom_cache[key] = [transform_geom("EPSG:4269", crs, g) for _, g in raw]
        shapes = [(g, i + 1) for i, g in enumerate(geom_cache[key])]
        labels = rasterize(shapes, out_shape=dn.shape, transform=wt, fill=0, dtype="int32")
        valid = dn > 0; clear = (qa & 0b11111) == 0; land = ((qa >> 7) & 1) == 0
        inside = labels > 0
        clear_share = float((inside & valid & clear).sum() / inside.sum())
        use = valid & clear & land
        temp_c = dn.astype("float64") * rb["scale"] + rb["offset"] - 273.15
        lab = labels.ravel(); u = use.ravel()
        cnt = np.bincount(lab[u], minlength=n + 1)[1:]
        sm = np.bincount(lab[u], weights=temp_c.ravel()[u], minlength=n + 1)[1:]
        mean = np.where(cnt > 0, sm / np.maximum(cnt, 1), np.nan)
        ok = cnt >= MIN_PX
        pct = np.full(n, np.nan)
        idx = np.where(ok)[0]
        rk = np.empty(len(idx)); rk[np.argsort(mean[idx])] = np.arange(len(idx))
        pct[idx] = rk / (len(idx) - 1)
        kept = clear_share >= KEEP
        if kept: pcts[d] = pct
        summary.append((d, sid[:4], tm, clear_share, float(np.nanmean(mean)), int(ok.sum()), kept))
        for i in range(n):
            long_rows.append((d, geoids[i], round(mean[i], 3) if not np.isnan(mean[i]) else "",
                              int(cnt[i]), round(pct[i], 4) if not np.isnan(pct[i]) else "", int(kept)))
        print(f"{d} {sid[:4]} TMAX {tm:.0f}F  clear share {clear_share:.3f}  mean {np.nanmean(mean):.1f}C  bgs ok {int(ok.sum())}  {'KEPT' if kept else 'DROPPED'}", flush=True)
    except Exception as e:
        print("FAILED", d, sid, repr(e), flush=True)

with open("data/processed/heat_scenes_long.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["date", "geoid", "mean_c", "px_used", "pct", "kept"]); w.writerows(long_rows)

by_year = defaultdict(list)
for d in sorted(pcts): by_year[d[:4]].append(d)
print("\nkept scenes per summer:", {y: len(v) for y, v in sorted(by_year.items())})
elig = {y: np.nanmean(np.vstack([pcts[d] for d in v]), axis=0) for y, v in by_year.items() if len(v) >= 2}
print("summers with 2+ kept scenes:", sorted(elig))
with open("data/processed/heat_summer.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["geoid", "year", "n_scenes", "pct_mean"])
    for y, arr in sorted(elig.items()):
        for g, v in zip(geoids, arr):
            w.writerow([g, y, len(by_year[y]), "" if np.isnan(v) else round(v, 4)])

def spear(a, b):
    m = ~np.isnan(a) & ~np.isnan(b)
    ra = np.argsort(np.argsort(a[m])); rb_ = np.argsort(np.argsort(b[m]))
    return float(np.corrcoef(ra, rb_)[0, 1])

ys = sorted(elig)
pairs = [spear(elig[a], elig[b]) for a, b in itertools.combinations(ys, 2)]
print("\nSPEARMAN between summer-average heat percentiles (summers with 2+ kept scenes)")
print("  all pairs: n %d | min %.2f | median %.2f | max %.2f" % (len(pairs), min(pairs), statistics.median(pairs), max(pairs)))
print("  consecutive years:", {f"{a}-{b}": round(spear(elig[a], elig[b]), 2) for a, b in zip(ys, ys[1:]) if int(b) == int(a) + 1})
ds = sorted(pcts)
sp = [spear(pcts[a], pcts[b]) for a, b in itertools.combinations(ds, 2)]
print("SPEARMAN between single scenes (%d scenes, %d pairs): min %.2f | median %.2f | max %.2f" %
      (len(ds), len(sp), min(sp), statistics.median(sp), max(sp)))
print("\nwrote data/processed/heat_scenes_long.csv and heat_summer.csv")
