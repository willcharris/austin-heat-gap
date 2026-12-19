import truststore
truststore.inject_into_ssl()
import csv, sys, collections, pathlib
from pystac_client import Client

ENDPOINTS = {
    "pc": ("https://planetarycomputer.microsoft.com/api/stac/v1", "landsat-c2-l2"),
    "usgs": ("https://landsatlook.usgs.gov/stac-server", "landsat-c2l2-st"),
    "e84": ("https://earth-search.aws.element84.com/v1", "landsat-c2-l2"),
}
BBOX = [-98.05, 30.05, -97.45, 30.60]   # rough Austin extent, unverified
YEARS = range(2013, 2027)
names = sys.argv[1:] or ["pc", "usgs"]
pathlib.Path("data/raw").mkdir(parents=True, exist_ok=True)

def run(name):
    url, coll = ENDPOINTS[name]
    cat = Client.open(url)
    seen, rows, shown = set(), [], False
    for y in YEARS:
        s = cat.search(collections=[coll], bbox=BBOX,
                       datetime=f"{y}-06-01/{y}-08-31", max_items=1000)
        for it in s.items():
            if it.id in seen:
                continue
            seen.add(it.id)
            if not shown:
                print(name, "example id:", it.id)
                print(name, "property keys:", sorted(it.properties))
                shown = True
            if it.id[:4] not in ("LC08", "LC09"):
                continue
            p = it.properties
            cc = p.get("eo:cloud_cover")
            rows.append({"year": y, "id": it.id, "sat": it.id[:4],
                         "datetime": p.get("datetime"),
                         "cloud": cc if cc is not None else 999,
                         "path": p.get("landsat:wrs_path"),
                         "row": p.get("landsat:wrs_row"),
                         "category": p.get("landsat:collection_category")})
    with open(f"data/raw/landsat_items_{name}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["id"])
        w.writeheader(); w.writerows(rows)
    by = collections.defaultdict(list)
    for r in rows:
        by[r["year"]].append(r)
    print(f"\n{name}: year total L8 L9 cc<=20 cc<=10 path/rows utc_hours categories")
    for y in YEARS:
        g = by.get(y, [])
        hrs = sorted({(r["datetime"] or "")[11:13] for r in g})
        print(y, len(g),
              sum(r["sat"] == "LC08" for r in g), sum(r["sat"] == "LC09" for r in g),
              sum(r["cloud"] <= 20 for r in g), sum(r["cloud"] <= 10 for r in g),
              sorted({f'{r["path"]}/{r["row"]}' for r in g}), hrs,
              sorted({str(r["category"]) for r in g}))

for n in names:
    print("=" * 60); print("endpoint:", n)
    try:
        run(n)
    except Exception as e:
        print("FAILED:", repr(e))
