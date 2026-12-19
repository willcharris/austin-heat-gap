import csv, re

def key(i):
    m = re.search(r"(\d{6})_(\d{8})", i)
    return f"{i[:4]}_{m.group(1)}_{m.group(2)}" if m else i

sets = {}
for n in ("pc", "usgs", "e84"):
    try:
        with open(f"data/raw/landsat_items_{n}.csv", encoding="utf-8") as f:
            sets[n] = {key(r["id"]): r for r in csv.DictReader(f)}
    except FileNotFoundError:
        print("missing", n)

allk = set().union(*[set(s) for s in sets.values()])
print({n: len(s) for n, s in sets.items()}, "union:", len(allk))
for k in sorted(allk, key=lambda x: x.split("_")[2]):
    present = [n for n in sets if k in sets[n]]
    if len(present) != len(sets):
        r = next(sets[n][k] for n in present)
        print(k, "only in:", present, "| cloud", r["cloud"], "| cat", r["category"])
