import truststore
truststore.inject_into_ssl()
import requests
from pystac_client import Client

TARGETS = {
    "pc":   ("https://planetarycomputer.microsoft.com/api/stac/v1", "landsat-c2-l2",
             "LC08_L2SP_027039_20130831_02_T1"),
    "e84":  ("https://earth-search.aws.element84.com/v1", "landsat-c2-l2",
             "LC08_L2SP_027039_20130831_02_T1"),
    "usgs": ("https://landsatlook.usgs.gov/stac-server", "landsat-c2l2-st",
             "LC08_L2SP_027039_20130831_20200912_02_T1_ST"),
}
KEYS = ("lwir11", "st_b10", "surface_temperature", "qa_pixel", "pixel_qa")

for name, (url, coll, item_id) in TARGETS.items():
    print("=" * 60); print(name, item_id)
    try:
        cat = Client.open(url)
        items = list(cat.search(collections=[coll], ids=[item_id]).items())
        if not items:
            print("item not found"); continue
        it = items[0]
        if name == "pc":
            try:
                import planetary_computer
                it = planetary_computer.sign(it)
            except Exception as e:
                print("signing failed:", repr(e))
        print("asset keys:", sorted(it.assets))
        print("storage:schemes:", it.properties.get("storage:schemes"))
        for k in sorted(it.assets):
            if not any(s in k.lower() for s in KEYS):
                continue
            a = it.assets[k]
            href = a.href
            print(f"- {k}: {href[:110]}")
            if href.startswith("http"):
                try:
                    r = requests.get(href, headers={"Range": "bytes=0-1023"}, timeout=30)
                    print("   ranged GET status:", r.status_code, "| bytes:", len(r.content),
                          "| type:", r.headers.get("content-type"))
                except Exception as e:
                    print("   GET failed:", repr(e))
            else:
                print("   non-http href (needs credentials or an S3 client):", href[:20])
    except Exception as e:
        print("FAILED:", repr(e))
