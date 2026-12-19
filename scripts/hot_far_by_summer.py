import csv, math
import numpy as np
from collections import defaultdict

def f(x):
    return float(x) if x not in ("", None) else float("nan")

gap = list(csv.DictReader(open("data/processed/bg_gap.csv", encoding="utf-8")))
gc = next(c for c in gap[0].keys() if "geoid" in c.lower())
gd = {r[gc].strip(): r for r in gap}
sets = {r["geoid"]: r for r in csv.DictReader(open("data/processed/bg_gap_sets.csv", encoding="utf-8"))}
ids = sorted(g for g in sets if g in gd)
p65 = np.array([f(gd[g]["pop65"]) for g in ids]); m65 = np.array([f(gd[g]["pop65_moe"]) for g in ids])
MI = 1609.344
D = {k: np.array([float(sets[g][c]) for g in ids]) for k, c in (("A", "gapA_m"), ("C", "gapC_m"), ("P", "gapP_m"))}

heat = defaultdict(dict); nsc = {}
for r in csv.DictReader(open("data/processed/heat_summer.csv", encoding="utf-8")):
    heat[r["year"]][r["geoid"]] = f(r["pct_mean"]); nsc[r["year"]] = r["n_scenes"]
years = sorted(heat)

hotflag = {}; avail = {}
for y in years:
    v = np.array([heat[y].get(g, np.nan) for g in ids]); ok = ~np.isnan(v)
    pct = np.full(len(ids), np.nan)
    idx = np.where(ok)[0]; rk = np.empty(len(idx)); rk[np.argsort(v[idx])] = np.arange(len(idx))
    pct[idx] = rk / (len(idx) - 1)
    hotflag[y] = ok & (pct > 2 / 3); avail[y] = ok

print("65+ residents hot (summer's own hottest third) and more than 1 mi from a site")
print(f"{'summer':>7} {'scenes':>6} | " + " | ".join(f"set {k}: people (share, +/-)" for k in "ACP"))
res = {k: [] for k in "ACP"}
for y in years:
    cells = []
    for k in "ACP":
        both = hotflag[y] & (D[k] > MI); P65 = p65[avail[y]].sum()
        n = p65[both].sum(); share = n / P65; moe = math.sqrt((m65[both] ** 2).sum()) / P65
        res[k].append(n); cells.append(f"{int(n):>6} ({100*share:.1f}%, {100*moe:.1f})")
    print(f"{y:>7} {nsc[y]:>6} | " + " | ".join(cells))
for k, ref in (("A", 12517), ("C", 12458), ("P", 9202)):
    a = np.array(res[k])
    print(f"set {k}: per-summer min {int(a.min())} | median {int(np.median(a))} | max {int(a.max())} | vs average-layer {ref}: worst deviation {100*np.max(np.abs(a-ref))/ref:.0f}%")

K = np.sum([hotflag[y] for y in years], axis=0); N = np.sum([avail[y] for y in years], axis=0)
print("\nBLOCK GROUPS BY NUMBER OF SUMMERS IN THE HOT THIRD (of", len(years), "summers)")
print("  k:", {int(k): int((K == k).sum()) for k in range(len(years) + 1)})
print("\n65+ RESIDENTS > 1 mi AND hot in at least k summers")
for k in (1, 4, 6, 8):
    cells = []
    for s in "ACP":
        both = (K >= k) & (D[s] > MI)
        cells.append(f"set {s} {int(p65[both].sum())} ({int(both.sum())} bgs)")
    print(f"  k >= {k}: " + " | ".join(cells))
