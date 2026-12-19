import csv, json, math
import numpy as np

def f(x):
    return float(x) if x not in ("", None) else float("nan")
def find(cols, kind):
    for c in cols:
        l = c.lower()
        if kind == "lat" and (l in ("lat", "latitude", "y") or l.startswith("lat") or l.endswith("lat") or l.endswith("latitude")): return c
        if kind == "lon" and (l in ("lon", "lng", "longitude", "x") or l.startswith("lon") or l.endswith("lon") or l.endswith("lng") or l.endswith("longitude")): return c
    return None
def gcol(cols): return next((c for c in cols if "geoid" in c.lower()), None)

gap = list(csv.DictReader(open("data/processed/bg_gap.csv", encoding="utf-8")))
base = list(csv.DictReader(open("data/processed/bg_base.csv", encoding="utf-8")))
gg, gb = gcol(gap[0].keys()), gcol(base[0].keys())
la_c, lo_c = find(base[0].keys(), "lat"), find(base[0].keys(), "lon")
if not (gg and gb and la_c and lo_c):
    raise SystemExit(f"cannot find columns. bg_gap: {list(gap[0].keys())} | bg_base: {list(base[0].keys())}")
cen = {r[gb].strip(): (float(r[la_c]), float(r[lo_c])) for r in base}

rows = [r for r in gap if f(r["pop"]) > 0 and r[gg].strip() in cen]
print("block groups with population and a center:", len(rows))
blat = np.array([cen[r[gg].strip()][0] for r in rows]); blon = np.array([cen[r[gg].strip()][1] for r in rows])

def hav(lat, lon, slat, slon):
    R = 6371008.8
    p1, p2 = np.radians(lat)[:, None], np.radians(slat)[None, :]
    dphi = p2 - p1; dl = np.radians(slon)[None, :] - np.radians(lon)[:, None]
    a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * R * np.arcsin(np.sqrt(a))

A = [(r["name"], float(r["lat"]), float(r["lon"])) for r in csv.DictReader(open("data/processed/cool_places_draft.csv", encoding="utf-8"))
     if "recycled" not in r["name"].lower()]
print("set A sites:", len(A), "(45 expected)")
add = [(r["name"], float(r["lat"]), float(r["lon"])) for r in csv.DictReader(open("data/processed/cool_places_additions.csv", encoding="utf-8"))
       if r["status"] == "ok" and not r["name"].startswith("ARCH")]
add.append(("ARCH proxy (Eighth St Shelter, 501 E 8th St)", 30.26857, -97.73752))
C = A + add
pools = []
for r in json.load(open("data/raw/austin_pool_schedule_xaxa-886r.json", encoding="utf-8")):
    loc = r["location_1"]; pools.append((r["pool_name"], float(loc["latitude"]), float(loc["longitude"])))
P = C + pools
print("set C sites:", len(C), "| set P sites:", len(P))

def nearest(S):
    return hav(blat, blon, np.array([s[1] for s in S]), np.array([s[2] for s in S])).min(axis=1)
dA, dC, dP = nearest(A), nearest(C), nearest(P)
old = np.array([f(r["gapA_m"]) for r in rows])
print("reproduction check, set A vs saved gapA_m: max abs diff %.1f m | median abs diff %.1f m" % (np.abs(dA - old).max(), np.median(np.abs(dA - old))))

heat = {r["geoid"]: float(r["heat_pct"]) for r in csv.DictReader(open("data/processed/bg_exposure.csv", encoding="utf-8"))}
H = np.array([heat.get(r[gg].strip(), np.nan) for r in rows])
pop = np.array([f(r["pop"]) for r in rows]); p65 = np.array([f(r["pop65"]) for r in rows]); m65 = np.array([f(r["pop65_moe"]) for r in rows])
ok = ~np.isnan(H)
print("with heat:", int(ok.sum()))
MI = 1609.344
for label, d in (("A (45 City-dataset sites)", dA), ("C (A + additions + ARCH proxy)", dC), ("P (C + pools and splash pads)", dP)):
    print("\nSET", label)
    print("  gap: median %.2f mi | p90 %.2f mi | residents > 1 mi: %.0f%% | > 2 mi: %.0f%%" %
          (np.median(d) / MI, np.percentile(d, 90) / MI, 100 * pop[d > MI].sum() / pop.sum(), 100 * pop[d > 2 * MI].sum() / pop.sum()))
    hot = ok & (H > 2 / 3); P65 = p65[ok].sum()
    for t in (0.5, 1.0, 2.0):
        far = ok & (d > t * MI); both = hot & far
        hs, fs = p65[hot].sum() / P65, p65[far].sum() / P65
        bs = p65[both].sum() / P65; moe = math.sqrt((m65[both] ** 2).sum()) / P65
        ratio = bs / (hs * fs) if hs * fs > 0 else float("nan")
        print(f"  > {t} mi: hot-and-far {int(p65[both].sum())} residents 65+ = {100*bs:.1f}% (+/- {100*moe:.1f}) in {int(both.sum())} block groups | independence {100*hs*fs:.1f}% | ratio {ratio:.2f}")

with open("data/processed/bg_gap_sets.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["geoid", "gapA_m", "gapC_m", "gapP_m"])
    for r, a, c, p in zip(rows, dA, dC, dP): w.writerow([r[gg].strip(), round(a, 1), round(c, 1), round(p, 1)])
print("\nwrote data/processed/bg_gap_sets.csv")
