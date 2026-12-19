import csv, math
import numpy as np
from collections import defaultdict

def f(x):
    return float(x) if x not in ("", None) else float("nan")
def ranks(a): return np.argsort(np.argsort(a))
def spear(a, b):
    m = ~np.isnan(a) & ~np.isnan(b)
    return float(np.corrcoef(ranks(a[m]), ranks(b[m]))[0, 1])

heat = defaultdict(dict)
for r in csv.DictReader(open("data/processed/heat_summer.csv", encoding="utf-8")):
    heat[r["year"]][r["geoid"]] = f(r["pct_mean"])
years = sorted(heat)
ids = sorted(heat[years[0]])
vec = {y: np.array([heat[y].get(g, np.nan) for g in ids]) for y in years}
print("eligible summers:", years)

def third(v):
    r = ranks(np.where(np.isnan(v), -1, v)); k = len(v)
    return r >= (2 * k) // 3   # hottest third by rank

print("\nHINDCAST: predict each summer's heat ranking from earlier summers")
print("  baseline = previous eligible summer | candidate = mean of all earlier eligible summers")
wins = 0; tb = []; tc = []
for i, y in enumerate(years):
    if i < 2: continue
    base = vec[years[i - 1]]
    cand = np.nanmean(np.vstack([vec[z] for z in years[:i]]), axis=0)
    sb, sc = spear(base, vec[y]), spear(cand, vec[y])
    m = ~np.isnan(vec[y]) & ~np.isnan(base) & ~np.isnan(cand)
    truth = third(vec[y][m]); hb = third(base[m]); hc = third(cand[m])
    ab, ac = (hb == truth).mean(), (hc == truth).mean()
    tb.append(sb); tc.append(sc); wins += sc > sb
    print(f"  {y} (n earlier {i}): Spearman baseline ({years[i-1]}) {sb:.2f} | candidate {sc:.2f} | "
          f"hot-third agreement baseline {100*ab:.0f}% candidate {100*ac:.0f}%  -> {'candidate' if sc > sb else 'baseline'} wins")
print(f"\ncandidate wins {wins} of {len(tb)} | mean Spearman baseline {np.mean(tb):.3f} vs candidate {np.mean(tc):.3f}")
