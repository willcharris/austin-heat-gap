import truststore
truststore.inject_into_ssl()
import requests, zipfile, pathlib, shapefile

url = "https://www2.census.gov/geo/tiger/TIGER2023/BG/tl_2023_48_bg.zip"
dest = pathlib.Path("data/raw/tiger_bg_tx")
dest.mkdir(parents=True, exist_ok=True)
zpath = dest / "tl_2023_48_bg.zip"

if not zpath.exists():
    r = requests.get(url, timeout=300)
    print("status:", r.status_code, "| bytes:", len(r.content))
    r.raise_for_status()
    zpath.write_bytes(r.content)
with zipfile.ZipFile(zpath) as z:
    print("zip contents:", z.namelist())
    z.extractall(dest)

sf = shapefile.Reader(str(dest / "tl_2023_48_bg.shp"))
fields = [f[0] for f in sf.fields[1:]]
print("fields:", fields)
ci = fields.index("COUNTYFP")
recs = sf.records()
travis = [r for r in recs if r[ci] == "453"]
print("Texas block groups:", len(recs))
print("Travis County block groups:", len(travis))
