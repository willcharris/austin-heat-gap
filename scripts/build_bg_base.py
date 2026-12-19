import truststore
truststore.inject_into_ssl()
import os, csv, math, statistics, requests

key = os.environ.get("CENSUS_API_KEY")
if not key:
    raise SystemExit("CENSUS_API_KEY is not set in this terminal")

BASE = "https://api.census.gov/data/2023/acs/acs5"
idset = {l.strip() for l in open("data/processed/austin_block_group_ids.txt") if l.strip()}
print("target block groups:", len(idset))

m65 = [f"B01001_{i:03d}" for i in list(range(20, 26)) + list(range(44, 50))]
nov = ["B25044_003", "B25044_010"]
vars_ = ["B01001_001", "B25044_001"] + m65 + nov
get = ["NAME"] + [v + "E" for v in vars_] + [v + "M" for v in vars_]

sentinel = 0
def num(x, moe=False):
    global sentinel
    if x is None:
        return None
    v = float(x)
    if v < 0:
        sentinel += 1
        return 0.0 if moe else None
    return v

rows = {}
for county in ("453", "491"):
    r = requests.get(BASE, params={"get": ",".join(get), "for": "block group:*",
                                   "in": f"state:48 county:{county}", "key": key}, timeout=120)
    print("county", county, "status:", r.status_code)
    data = r.json()
    h = data[0]
    for row in data[1:]:
        d = dict(zip(h, row))
        geoid = d["state"] + d["county"] + d["tract"] + d["block group"]
        if geoid in idset:
            rows[geoid] = d
print("pulled:", len(rows), "| missing from ACS:", len(idset - set(rows)))

def agg(d, names):
    e = [num(d[n + "E"]) for n in names]
    m = [num(d[n + "M"], True) for n in names]
    if any(x is None for x in e):
        return None, None
    return sum(e), math.sqrt(sum(x * x for x in m))

cen = {}
with open("data/raw/CenPop2020_Mean_BG48.txt", encoding="utf-8-sig") as f:
    for c in csv.DictReader(f):
        cen[c["STATEFP"] + c["COUNTYFP"] + c["TRACTCE"] + c["BLKGRPCE"]] = c
print("missing from population centers:", len(idset - set(cen)))

out, stats = [], {"p65": [], "nov": []}
for g, d in sorted(rows.items()):
    pop, pop_m = agg(d, ["B01001_001"])
    hh, hh_m = agg(d, ["B25044_001"])
    p65, p65_m = agg(d, m65)
    nv, nv_m = agg(d, nov)
    c = cen.get(g, {})
    out.append({"GEOID": g, "county": d["county"], "pop": pop, "pop65": p65, "pop65_moe": p65_m,
                "share65": (p65 / pop) if pop else None,
                "hh": hh, "nov": nv, "nov_moe": nv_m,
                "share_nov": (nv / hh) if hh else None,
                "cen_lat": c.get("LATITUDE"), "cen_lon": c.get("LONGITUDE"),
                "cen_pop2020": c.get("POPULATION")})
    if p65: stats["p65"].append((p65, p65_m))
    if nv: stats["nov"].append((nv, nv_m))

with open("data/processed/bg_base.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
    w.writeheader(); w.writerows(out)

print("saved data/processed/bg_base.csv rows:", len(out))
print("sentinel codes seen:", sentinel)
print("zero total population:", sum(1 for o in out if not o["pop"]))
print("zero households:", sum(1 for o in out if not o["hh"]))
print("total ACS population:", int(sum(o["pop"] or 0 for o in out)))
for k, lab in (("p65", "65+ count"), ("nov", "no-vehicle households")):
    s = stats[k]
    noisy = sum(1 for e, m in s if m >= e)
    print(f"{lab}: block groups with estimate>0: {len(s)} | median estimate {statistics.median(e for e, m in s):.0f}"
          f" | median MOE {statistics.median(m for e, m in s):.0f} | MOE >= estimate in {noisy} ({100*noisy/len(s):.0f}%)")
