import csv, math, statistics

def hav(lat1, lon1, lat2, lon2):
    p = math.pi / 180
    a = (math.sin((lat2 - lat1) * p / 2) ** 2 +
         math.cos(lat1 * p) * math.cos(lat2 * p) * math.sin((lon2 - lon1) * p / 2) ** 2)
    return 2 * 6371000 * math.asin(math.sqrt(a))

sites = list(csv.DictReader(open("data/processed/cool_places_draft.csv", encoding="utf-8")))
DROP_A = {"Recycled Reads Bookstore"}
FLAG = {"Austin History Center - John Henry Faulk Building", "Virginia L. Brown Recreation Center",
        "Turner-Roberts Recreation Center", "St. John Branch"}
setA = [s for s in sites if s["name"] not in DROP_A]
setB = [s for s in setA if s["name"] not in FLAG]
print("sites:", len(sites), "| set A:", len(setA), "| set B:", len(setB))

bgs = list(csv.DictReader(open("data/processed/bg_base.csv", encoding="utf-8")))

def nearest(lat, lon, sset):
    best = min(sset, key=lambda s: hav(lat, lon, float(s["lat"]), float(s["lon"])))
    return hav(lat, lon, float(best["lat"]), float(best["lon"])), best["name"]

out = []
for b in bgs:
    lat, lon = float(b["cen_lat"]), float(b["cen_lon"])
    da, na = nearest(lat, lon, setA)
    db, nb = nearest(lat, lon, setB)
    out.append({**b, "gapA_m": round(da), "nearestA": na, "gapB_m": round(db), "nearestB": nb})

with open("data/processed/bg_gap.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
    w.writeheader(); w.writerows(out)

pop = [o for o in out if float(o["pop"] or 0) > 0]
mi = 1609.344
print("block groups with population:", len(pop))
for lab, key in (("A", "gapA_m"), ("B", "gapB_m")):
    g = [o[key] / mi for o in pop]
    q = statistics.quantiles(g, n=10)
    tp = sum(float(o["pop"]) for o in pop)
    print(f"set {lab}: median {statistics.median(g):.2f} mi | p75 {statistics.quantiles(g, n=4)[2]:.2f} | p90 {q[8]:.2f} | max {max(g):.2f}")
    for thr in (1, 2, 3):
        pp = sum(float(o["pop"]) for o in pop if o[key] / mi > thr)
        print(f"   more than {thr} mi: {sum(1 for x in g if x > thr)} block groups, {100*pp/tp:.0f}% of population")

ga = [o["gapA_m"] for o in pop]; gb = [o["gapB_m"] for o in pop]
print("rank correlation set A vs set B:", round(statistics.correlation(ga, gb, method="ranked"), 3))
top = lambda key: {o["GEOID"] for o in sorted(pop, key=lambda o: -o[key])[:len(pop) // 10]}
ta, tb = top("gapA_m"), top("gapB_m")
print("top-decile overlap A vs B:", len(ta & tb), "of", len(ta))

p65 = [o for o in pop if o["share65"]]
print("rank corr, gapA vs share 65+:", round(statistics.correlation([o["gapA_m"] for o in p65], [float(o["share65"]) for o in p65], method="ranked"), 3))
nv = [o for o in pop if o["share_nov"]]
print("rank corr, gapA vs share no-vehicle (noisy):", round(statistics.correlation([o["gapA_m"] for o in nv], [float(o["share_nov"]) for o in nv], method="ranked"), 3))

print("\n10 farthest block groups (set A): GEOID | county | miles | share65 | share_nov | nearest")
for o in sorted(pop, key=lambda o: -o["gapA_m"])[:10]:
    s65 = float(o["share65"]) if o["share65"] else float("nan")
    snv = float(o["share_nov"]) if o["share_nov"] else float("nan")
    print(o["GEOID"], o["county"], f'{o["gapA_m"]/mi:.2f}', f"{s65:.2f}", f"{snv:.2f}", o["nearestA"])
print("saved data/processed/bg_gap.csv")
