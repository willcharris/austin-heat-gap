import truststore
truststore.inject_into_ssl()
import csv, io, collections, requests

STATIONS = "USW00013958,USW00013904"
url = "https://www.ncei.noaa.gov/access/services/data/v1"
params = {"dataset": "daily-summaries", "dataTypes": "TMAX", "stations": STATIONS,
          "startDate": "2013-06-01", "endDate": "2026-08-31", "format": "csv",
          "includeStationName": "true", "units": "standard"}
r = requests.get(url, params=params, timeout=120)
print("status:", r.status_code)
if r.status_code != 200:
    raise SystemExit(r.text[:400])
tmax, names = collections.defaultdict(dict), {}
for row in csv.DictReader(io.StringIO(r.text)):
    names[row["STATION"]] = row.get("NAME")
    if row.get("TMAX") not in (None, ""):
        tmax[row["STATION"]][row["DATE"]] = float(row["TMAX"])
for s, n in names.items():
    print("station:", s, "|", n, "| days with TMAX:", len(tmax[s]))

scenes = [r for r in csv.DictReader(open("data/raw/landsat_items_pc.csv", encoding="utf-8"))
          if float(r["cloud"]) <= 20]
print("clear scenes (cloud <= 20, Planetary Computer):", len(scenes))

for s in tmax:
    print("\n" + "=" * 60)
    print(s, names.get(s))
    print("year | days>=100F (Jun-Aug) | clear scenes | clear & >=95F | clear & >=100F")
    for y in range(2013, 2027):
        days100 = sum(1 for d, t in tmax[s].items()
                      if d.startswith(str(y)) and d[5:7] in ("06", "07", "08") and t >= 100)
        ys = [x for x in scenes if x["year"] == str(y)]
        t_of = [tmax[s].get(x["datetime"][:10]) for x in ys]
        c95 = sum(1 for t in t_of if t is not None and t >= 95)
        c100 = sum(1 for t in t_of if t is not None and t >= 100)
        miss = sum(1 for t in t_of if t is None)
        print(y, "|", days100, "|", len(ys), "|", c95, "|", c100,
              "| missing TMAX:" + str(miss) if miss else "")
    print("clear scenes on days >= 100F:")
    for x in sorted(scenes, key=lambda z: z["datetime"]):
        t = tmax[s].get(x["datetime"][:10])
        if t is not None and t >= 100:
            print("  ", x["datetime"][:10], x["sat"], "cloud", x["cloud"], "TMAX", t)
