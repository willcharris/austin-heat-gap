import csv, statistics, itertools
import numpy as np
from collections import defaultdict

def f(x):
    return float(x) if x not in ("", None) else float("nan")
def ranks(a): return np.argsort(np.argsort(a))
def spear(a, b):
    m = ~np.isnan(a) & ~np.isnan(b)
    return float(np.corrcoef(ranks(a[m]), ranks(b[m]))[0, 1])

gap = list(csv.DictReader(open("data/processed/bg_gap.csv", encoding="utf-8")))
gcol = next(c for c in gap[0].keys() if "geoid" in c.lower())
pop = [r for r in gap if f(r["pop"]) > 0]
n = max(1, len(pop) // 10)
ranked = sorted(pop, key=lambda r: -f(r["gapA_m"]))
top = {r[gcol].strip() for r in ranked[:n]}
rest = {r[gcol].strip() for r in ranked[n:]}
gapv = {r[gcol].strip(): f(r["gapA_m"]) for r in pop}
print(f"top decile: {len(top)} block groups | rest: {len(rest)}")

heat = defaultdict(dict); nsc = {}
for r in csv.DictReader(open("data/processed/heat_summer.csv", encoding="utf-8")):
    heat[r["year"]][r["geoid"]] = f(r["pct_mean"]); nsc[r["year"]] = r["n_scenes"]

def line(label, h, k):
    t = np.array([h[g] for g in top if g in h]); t = t[~np.isnan(t)]
    s = np.array([h[g] for g in rest if g in h]); s = s[~np.isnan(s)]
    ids = [g for g in gapv if g in h and not np.isnan(h[g])]
    rho = spear(np.array([gapv[g] for g in ids]), np.array([h[g] for g in ids]))
    print(f"{label:>8} scenes {k:>2} | top-decile median heat pct {np.median(t):.2f} | rest {np.median(s):.2f} | "
          f"top in cool third {100*(t<0.33).mean():.0f}%, middle {100*((t>=0.33)&(t<=0.67)).mean():.0f}%, hot {100*(t>0.67).mean():.0f}% | rho(gap, heat) {rho:.2f}")

print("\nHEAT CLAUSE (disproof item 1 triggers in a summer if the top-decile median is above 0.67)")
for y in sorted(heat): line(y, heat[y], nsc[y])
allids = set().union(*[set(h) for h in heat.values()])
avg = {g: float(np.nanmean([heat[y].get(g, np.nan) for y in heat])) for g in allids}
line("all yrs", avg, "-")

print("\nWHICH SCENES DISAGREE (kept scenes, median Spearman with the other kept scenes)")
sc = defaultdict(dict)
for r in csv.DictReader(open("data/processed/heat_scenes_long.csv", encoding="utf-8")):
    if r["kept"] == "1":
        sc[r["date"]][r["geoid"]] = f(r["pct"])
ids = sorted(next(iter(sc.values())))
vec = {d: np.array([sc[d].get(g, np.nan) for g in ids]) for d in sc}
out = []
for d in vec:
    out.append((statistics.median(spear(vec[d], vec[e]) for e in vec if e != d), d))
for m, d in sorted(out)[:6]:
    print(f"  {d}: median correlation with the other scenes {m:.2f}")
print("  best-agreeing:", ", ".join(f"{d} {m:.2f}" for m, d in sorted(out)[-3:]))
