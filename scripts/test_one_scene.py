import truststore
truststore.inject_into_ssl()
import csv
import numpy as np
import rasterio
import planetary_computer
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds
from pystac_client import Client

rows = [r for r in csv.DictReader(open("data/raw/landsat_items_pc.csv", encoding="utf-8"))
        if r["datetime"].startswith("2023-07-18")]
item_id = rows[0]["id"]
print("scene:", item_id, "| cloud:", rows[0]["cloud"])

cat = Client.open("https://planetarycomputer.microsoft.com/api/stac/v1",
                  modifier=planetary_computer.sign_inplace)
item = next(cat.search(collections=["landsat-c2-l2"], ids=[item_id]).items())

a, q = item.assets["lwir11"], item.assets["qa_pixel"]
rb = (a.extra_fields.get("raster:bands") or [{}])[0]
print("lwir11 metadata -> scale:", rb.get("scale"), "| offset:", rb.get("offset"),
      "| unit:", rb.get("unit"), "| nodata:", rb.get("nodata"))
print("qa_pixel bitfields:", q.extra_fields.get("classification:bitfields"))
if rb.get("scale") is None:
    raise SystemExit("no scale in metadata; stopping so we do not guess")

bbox = (-98.05, 30.05, -97.45, 30.60)
with rasterio.open(a.href) as src:
    print("CRS:", src.crs, "| size:", src.width, "x", src.height, "| dtype:", src.dtypes[0], "| res:", src.res)
    b = transform_bounds("EPSG:4326", src.crs, *bbox)
    win = from_bounds(*b, transform=src.transform).round_offsets().round_lengths()
    dn = src.read(1, window=win)
with rasterio.open(q.href) as src:
    qa = src.read(1, window=win)
print("window shape:", dn.shape)

valid = dn > 0
kelvin = dn.astype("float64") * rb["scale"] + rb["offset"]
c = kelvin[valid] - 273.15
print(f"valid pixels: {valid.sum()} of {dn.size} ({100*valid.mean():.0f}%)")
print("surface temperature, all valid pixels, deg C: min %.1f | p5 %.1f | median %.1f | p95 %.1f | max %.1f" %
      (c.min(), *np.percentile(c, [5, 50, 95])[0:1], np.percentile(c, 50), np.percentile(c, 95), c.max()))

print("\nQA_PIXEL: share of window pixels with each bit set")
for bit in range(8):
    print(f"  bit {bit}: {100*((qa >> bit) & 1).mean():.1f}%")
bad = (1 << 0) | (1 << 1) | (1 << 2) | (1 << 3) | (1 << 4)
clear = (qa & bad) == 0
print(f"pixels with none of bits 0-4 set (assumed fill, dilated cloud, cirrus, cloud, shadow): {100*clear.mean():.1f}%")
cc = kelvin[valid & clear] - 273.15
print("clear-pixel surface temperature deg C: median %.1f | p5 %.1f | p95 %.1f" %
      (np.percentile(cc, 50), np.percentile(cc, 5), np.percentile(cc, 95)))
