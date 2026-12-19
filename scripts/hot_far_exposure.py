import csv, math
import numpy as np
from collections import defaultdict

def f(x):
    return float(x) if x not in ("", None) else float("nan")

gap = list(csv.DictReader(open("data/processed/bg_gap.csv", encoding="utf-8")))
gcol = next(c for c in gap[0].keys() if "geoid" in c.lower())
ll = {r["geoid"]: (float(r["lat"]), float(r["lon"]))
      for r in csv.DictReader(open("data/processed/heat_2023-07-18.csv", encoding="utf-8"))}

acc = defaultdict(list)
for r in csv.DictReader(open("data/processed/heat_summer.csv", encoding="utf-8")):
    v = f(r["pct_mean"])
    if not math.isnan(v): acc[r["geoid"]].append(v)
avg = {g: float(np.mean(v)) for g, v in acc.items()}
ids = sorted(avg, key=lambda g: avg[g])
rank = {g: i / (len(ids) - 1) for i, g in enumerate(ids)}   # re-ranked so the hottest third is exactly a third

rows = []
for r in gap:
    g = r[gcol].strip()
    if f(r["pop"]) > 0 and g in rank:
        rows.append(dict(g=g, county=r["county"], pop=f(r["pop"]), p65=f(r["pop65"]), m65=f(r["pop65_moe"]),
                         gap=f(r["gapA_m"]) / 1609.344, heat=rank[g]))
print("block groups with population and heat:", len(rows), "(of 597 with population)")

def run(sub, label, thresholds=(0.5, 1.0, 2.0)):
    print("\n" + label)
    P = sum(r["p65"] for r in sub); T = sum(r["pop"] for r in sub)
    hot = [r for r in sub if r["heat"] > 2 / 3]
    print(f"  65+ residents: {int(P)} | in hottest third: {100*sum(r['p65'] for r in hot)/P:.1f}%")
    for t in thresholds:
        far = [r for r in sub if r["gap"] > t]
        both = [r for r in hot if r["gap"] > t]
        hs = sum(r["p65"] for r in hot) / P; fs = sum(r["p65"] for r in far) / P
        bs = sum(r["p65"] for r in both) / P; moe = math.sqrt(sum(r["m65"] ** 2 for r in both)) / P
        ts = sum(r["pop"] for r in both) / T
        print(f"  > {t} mi: far {100*fs:.1f}% of 65+ | hot-and-far {100*bs:.1f}% (+/- {100*moe:.1f}) of 65+, "
              f"{int(sum(r['p65'] for r in both))} people in {len(both)} block groups | independence {100*hs*fs:.1f}% | "
              f"observed/independent {bs/(hs*fs):.2f} | all residents hot-and-far {100*ts:.1f}%")
    return [r for r in hot if r["gap"] > 1.0]

top = run(rows, "ALL CITY BLOCK GROUPS")
run([r for r in rows if r["county"] == "453"], "TRAVIS COUNTY ONLY")

top.sort(key=lambda r: -r["p65"])
print("\nTOP 10 block groups by 65+ residents, hot third and > 1 mi")
for r in top[:10]:
    la, lo = ll.get(r["g"], (float("nan"),) * 2)
    print(f"  {r['g']}  65+ {int(r['p65'])} (+/- {int(r['m65'])})  heat pct {r['heat']:.2f}  gap {r['gap']:.2f} mi  lat {la:.4f} lon {lo:.4f}")

with open("data/processed/bg_exposure.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["geoid", "heat_pct", "gap_mi", "pop", "pop65", "hot", "far1mi"])
    for r in rows:
        w.writerow([r["g"], round(r["heat"], 4), round(r["gap"], 3), int(r["pop"]), int(r["p65"]),
                    int(r["heat"] > 2 / 3), int(r["gap"] > 1.0)])
print("\nwrote data/processed/bg_exposure.csv")
