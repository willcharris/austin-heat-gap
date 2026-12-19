import csv
import numpy as np
from collections import defaultdict

def f(x):
    return float(x) if x not in ("", None) else float("nan")

gap = list(csv.DictReader(open("data/processed/bg_gap.csv", encoding="utf-8")))
gc = next(c for c in gap[0].keys() if "geoid" in c.lower())
gd = {r[gc].strip(): r for r in gap}
sets = {r["geoid"]: r for r in csv.DictReader(open("data/processed/bg_gap_sets.csv", encoding="utf-8"))}
ids = sorted(g for g in sets if g in gd)
p65 = np.array([f(gd[g]["pop65"]) for g in ids])
MI = 1609.344
D = {"A": np.array([float(sets[g]["gapA_m"]) for g in ids]), "P": np.array([float(sets[g]["gapP_m"]) for g in ids])}

heat = defaultdict(dict)
for r in csv.DictReader(open("data/processed/heat_summer.csv", encoding="utf-8")):
    heat[r["year"]][r["geoid"]] = f(r["pct_mean"])
years = sorted(heat)
vec = {y: np.array([heat[y].get(g, np.nan) for g in ids]) for y in years}

def hot_third(v):
    ok = ~np.isnan(v); idx = np.where(ok)[0]
    rk = np.empty(len(idx)); rk[np.argsort(v[idx])] = np.arange(len(idx))
    flag = np.zeros(len(v), dtype=bool); flag[idx] = (rk / (len(idx) - 1)) > 2 / 3
    return flag

def run(setname):
    far = D[setname] > MI
    rows = []
    print(f"\nSET {setname}: predicting the 65+ count that is hot and more than 1 mi from a site")
    print(f"{'target':>7} {'actual':>7} | {'baseline':>8} {'err':>6} {'overlap':>7} | {'average':>8} {'err':>6} {'overlap':>7}")
    for i, y in enumerate(years):
        if i < 2: continue
        act = hot_third(vec[y]) & far
        base = hot_third(vec[years[i - 1]]) & far
        cand = hot_third(np.nanmean(np.vstack([vec[z] for z in years[:i]]), axis=0)) & far
        a, b, c = p65[act].sum(), p65[base].sum(), p65[cand].sum()
        jb = p65[base & act].sum() / p65[base | act].sum(); jc = p65[cand & act].sum() / p65[cand | act].sum()
        rows.append((y, abs(b - a), abs(c - a), jb, jc))
        print(f"{y:>7} {int(a):>7} | {int(b):>8} {int(abs(b-a)):>6} {jb:>7.2f} | {int(c):>8} {int(abs(c-a)):>6} {jc:>7.2f}")
    for label, sub in (("all 6 targets (2017-2025)", rows), ("5 targets from 2020", [r for r in rows if r[0] >= "2020"])):
        eb, ec = np.mean([r[1] for r in sub]), np.mean([r[2] for r in sub])
        jb, jc = np.mean([r[3] for r in sub]), np.mean([r[4] for r in sub])
        wins_e = sum(r[2] < r[1] for r in sub); wins_j = sum(r[4] > r[3] for r in sub)
        print(f"  {label}: mean abs count error baseline {eb:.0f} vs average {ec:.0f} (average wins {wins_e}/{len(sub)}) | "
              f"mean overlap baseline {jb:.2f} vs average {jc:.2f} (average wins {wins_j}/{len(sub)})")

run("A"); run("P")
