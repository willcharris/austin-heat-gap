import glob, json, math, warnings
import numpy as np, pandas as pd, geopandas as gpd, shapely
from shapely.geometry import mapping
warnings.simplefilter("ignore", RuntimeWarning)

MI = 1609.344
num = lambda s: pd.to_numeric(s, errors="coerce")
def gcol(cols): return next(c for c in cols if "geoid" in c.lower())
def find(cols, kind):
    for c in cols:
        l = c.lower()
        if kind == "lat" and (l in ("lat", "latitude", "y") or l.startswith("lat") or l.endswith("lat") or l.endswith("latitude")): return c
        if kind == "lon" and (l in ("lon", "lng", "longitude", "x") or l.startswith("lon") or l.endswith("lon") or l.endswith("lng") or l.endswith("longitude")): return c

want = [l.strip() for l in open("data/processed/austin_block_group_ids.txt", encoding="utf-8") if len(l.strip()) == 12 and l.strip().isdigit()]
g = gpd.read_file(glob.glob("data/raw/tiger_bg_tx/**/*.shp", recursive=True)[0])
g = g[g["GEOID"].isin(want)].sort_values("GEOID").reset_index(drop=True).to_crs("EPSG:4326")
ids = g["GEOID"].tolist(); n = len(ids)
print("block groups:", n)

gap = pd.read_csv("data/processed/bg_gap.csv", dtype=str); gap = gap.set_index(gap[gcol(gap.columns)].str.strip())
col = lambda name: num(gap[name].reindex(ids)).to_numpy(dtype=float)
pop, hh, p65, m65 = col("pop"), col("hh"), col("pop65"), col("pop65_moe")
nov, novm, sh65, shnov = col("nov"), col("nov_moe"), col("share65"), col("share_nov")

base = pd.read_csv("data/processed/bg_base.csv", dtype=str); base = base.set_index(base[gcol(base.columns)].str.strip())
lc, oc = find(base.columns, "lat"), find(base.columns, "lon")
if not (lc and oc): raise SystemExit(f"center columns not found: {list(base.columns)}")
blat = num(base[lc].reindex(ids)).to_numpy(float); blon = num(base[oc].reindex(ids)).to_numpy(float)
print("missing centers:", int(np.isnan(blat).sum()))

def hav(lat, lon, slat, slon):
    R = 6371008.8
    p1, p2 = np.radians(lat)[:, None], np.radians(slat)[None, :]
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin((np.radians(slon)[None, :] - np.radians(lon)[:, None]) / 2) ** 2
    return 2 * R * np.arcsin(np.sqrt(a))

A = [(r.name, r.lat, r.lon) for r in pd.read_csv("data/processed/cool_places_draft.csv").itertuples() if "recycled" not in str(r.name).lower()]
ad = pd.read_csv("data/processed/cool_places_additions.csv")
C = A + [(r.name, r.lat, r.lon) for r in ad.itertuples() if r.status == "ok" and not str(r.name).startswith("ARCH")]
C.append(("ARCH proxy (Eighth St Shelter, 501 E 8th St)", 30.26857, -97.73752))
pools = json.load(open("data/raw/austin_pool_schedule_xaxa-886r.json", encoding="utf-8"))
P = C + [(r["pool_name"] + " (pool or splash pad)", float(r["location_1"]["latitude"]), float(r["location_1"]["longitude"])) for r in pools]
print("sites A, C, P:", len(A), len(C), len(P))
SETS = {"A": A, "C": C, "P": P}; dist = {}; near = {}
for k, S in SETS.items():
    d = hav(blat, blon, np.array([s[1] for s in S]), np.array([s[2] for s in S]))
    dist[k] = d.min(axis=1); near[k] = np.array([S[i][0] for i in d.argmin(axis=1)])

hs = pd.read_csv("data/processed/heat_summer.csv", dtype={"geoid": str, "year": str})
years = sorted(hs["year"].unique())
raw = {y: hs[hs.year == y].set_index("geoid")["pct_mean"].reindex(ids).to_numpy(float) for y in years}
nsc = {y: int(hs[hs.year == y]["n_scenes"].iloc[0]) for y in years}
def rerank(v):
    ok = ~np.isnan(v); idx = np.where(ok)[0]
    rk = np.empty(len(idx)); rk[np.argsort(v[idx])] = np.arange(len(idx))
    o = np.full(len(v), np.nan); o[idx] = rk / (len(idx) - 1); return o
H = {y: rerank(raw[y]) for y in years}
avail = {y: ~np.isnan(raw[y]) for y in years}
HOT = {y: (H[y] > 2 / 3) & avail[y] for y in years}
avg_raw = np.nanmean(np.vstack([raw[y] for y in years]), axis=0)
heat_avg = rerank(avg_raw); hot_avg = (heat_avg > 2 / 3) & ~np.isnan(heat_avg)
hot_k = np.sum([HOT[y] for y in years], axis=0); n_av = np.sum([avail[y] for y in years], axis=0)
pred = {}
for i, y in enumerate(years):
    if i >= 2:
        c = rerank(np.nanmean(np.vstack([raw[z] for z in years[:i]]), axis=0)); pred[y] = (c > 2 / 3) & ~np.isnan(c)

sc = pd.read_csv("data/processed/heat_scenes_long.csv", dtype={"geoid": str}); sc = sc[(sc.kept == 1) & sc.mean_c.notna()]
tmean = sc.groupby("geoid")["mean_c"].mean().reindex(ids).to_numpy(float)
tn = sc.groupby("geoid")["mean_c"].count().reindex(ids).fillna(0).to_numpy(int)

ex = pd.read_csv("data/processed/bg_exposure.csv", dtype={"geoid": str}).set_index("geoid")["heat_pct"].reindex(ids).to_numpy(float)
m = ~np.isnan(ex) & ~np.isnan(heat_avg)
print("average layer vs earlier heat_pct: max abs diff %.4f | block groups whose hot flag differs: %d" %
      (np.abs(ex[m] - heat_avg[m]).max(), int(((ex[m] > 2 / 3) != (heat_avg[m] > 2 / 3)).sum())))

def nz(a): return np.nan_to_num(a, nan=0.0)
popz, p65z, m65z = nz(pop), nz(p65), nz(m65)
# --- hot third: rank only populated block groups; tied values share an average rank ---
def rerank_pop(v):
    ok = ~np.isnan(v) & (popz > 0)
    o = np.full(len(v), np.nan)
    r = pd.Series(v[ok]).rank(method="average").to_numpy() - 1
    o[ok] = r / (ok.sum() - 1)
    return o
raw = {y: np.where(popz > 0, raw[y], np.nan) for y in years}
H = {y: rerank_pop(raw[y]) for y in years}
avail = {y: ~np.isnan(raw[y]) for y in years}
HOT = {y: (H[y] > 2 / 3) & avail[y] for y in years}
avg_raw = np.nanmean(np.vstack([raw[y] for y in years]), axis=0)
heat_avg = rerank_pop(avg_raw); hot_avg = (heat_avg > 2 / 3) & ~np.isnan(heat_avg)
hot_k = np.sum([HOT[y] for y in years], axis=0); n_av = np.sum([avail[y] for y in years], axis=0)
pred = {}
for i, y in enumerate(years):
    if i >= 2:
        c = rerank_pop(np.nanmean(np.vstack([raw[z] for z in years[:i]]), axis=0)); pred[y] = (c > 2 / 3) & ~np.isnan(c)

def stat(hot, av, d, thr):
    base_ = av & (popz > 0); both = hot & (d > thr * MI) & base_
    P65 = p65z[base_].sum(); people = p65z[both].sum()
    return dict(people=int(round(people)), share=round(people / P65, 4), moe_share=round(math.sqrt((m65z[both] ** 2).sum()) / P65, 4),
                block_groups=int(both.sum()), p65_total=int(round(P65)))
layers = {"avg": (hot_avg, ~np.isnan(heat_avg)), **{y: (HOT[y], avail[y]) for y in years}}
res = {k: {str(t): {l: stat(h, a, dist[k], t) for l, (h, a) in layers.items()} for t in (0.5, 1.0, 2.0)} for k in SETS}
print("\nREPRODUCTION (new vs earlier)")
for k, exp in (("A", 12517), ("C", 12458), ("P", 9202)):
    print(f"  set {k}, 1 mi, average layer: {res[k]['1.0']['avg']['people']} vs {exp}")
for y, e in (("2013", 14437), ("2017", 10350), ("2025", 11533)):
    print(f"  set A, 1 mi, {y}: {res['A']['1.0'][y]['people']} vs {e}")

d = {"geoid": ids, "county": [i[2:5] for i in ids], "pop": popz.astype(int), "households": nz(hh).astype(int),
     "pop65": p65, "pop65_moe": m65, "pop65_moe_ratio": np.where(p65 > 0, m65 / np.where(p65 > 0, p65, 1), np.nan),
     "share65": sh65, "no_vehicle_hh": nov, "no_vehicle_hh_moe": novm, "share_no_vehicle": shnov,
     "heat_avg": heat_avg, "hot_avg": pd.array(np.where(np.isnan(heat_avg), np.nan, hot_avg.astype(float)), dtype="Int8"),
     "hot_k": hot_k, "summers_with_data": n_av, "temp_c_mean_proxy": tmean, "scenes_in_temp_mean": tn}
for k in SETS:
    d[f"dist_{k}_mi"] = dist[k] / MI; d[f"near_{k}"] = near[k]
for y in years:
    d[f"heat_{y}"] = H[y]; d[f"hot_{y}"] = pd.array(np.where(avail[y], HOT[y].astype(float), np.nan), dtype="Int8")
for y, v in pred.items(): d[f"pred_hot_{y}"] = v.astype(int)
out = gpd.GeoDataFrame(d, geometry=g.geometry.values, crs="EPSG:4326")
out.to_parquet("data/processed/austin_heat_gap.parquet")

feats = []
for rec, geom in zip(out.drop(columns="geometry").to_dict("records"), out.geometry):
    props = {}
    for k_, v in rec.items():
        if v is None or v is pd.NA or (isinstance(v, float) and math.isnan(v)): props[k_] = None
        elif isinstance(v, (np.integer,)): props[k_] = int(v)
        elif isinstance(v, (np.floating, float)): props[k_] = round(float(v), 4)
        elif isinstance(v, np.bool_): props[k_] = bool(v)
        else: props[k_] = v
    geo = shapely.set_precision(geom.simplify(0.00005, preserve_topology=True), 1e-5)
    feats.append({"type": "Feature", "geometry": mapping(geo), "properties": props})
json.dump({"type": "FeatureCollection", "features": feats}, open("data/processed/austin_heat_gap.geojson", "w"), separators=(",", ":"))
summary = {"years": years, "scenes_per_summer": nsc, "sites": {k: len(v) for k, v in SETS.items()},
           "thresholds_mi": [0.5, 1.0, 2.0], "results": res, "labels": {"heat": "proxy: late-morning Landsat surface temperature on 100 F+ days, clear scenes only",
           "sites": "observed: City-named sites, current snapshot; C and P are scenarios", "counts": "ACS 2023 5-year, margins of error approximate"}}
json.dump(summary, open("data/processed/summary.json", "w"), indent=1)

import os
for p in ("austin_heat_gap.parquet", "austin_heat_gap.geojson", "summary.json"):
    print(f"wrote {p}: {os.path.getsize('data/processed/' + p) / 1024:.0f} KB")
back = gpd.read_parquet("data/processed/austin_heat_gap.parquet")
print("readback:", back.shape, back.crs, "| columns:", len(back.columns))
print("with population but missing heat or gap:", int(((popz > 0) & (np.isnan(heat_avg) | np.isnan(dist['A']))).sum()))
