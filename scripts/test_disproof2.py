import csv, math, statistics

rows = list(csv.DictReader(open("data/processed/bg_gap.csv", encoding="utf-8")))
def f(x):
    return float(x) if x not in ("", None) else 0.0
bgs = [r for r in rows if f(r["pop"]) > 0]

def pooled(g):
    pop = sum(f(r["pop"]) for r in g); hh = sum(f(r["hh"]) for r in g)
    p65 = sum(f(r["pop65"]) for r in g); p65m = math.sqrt(sum(f(r["pop65_moe"]) ** 2 for r in g))
    nv = sum(f(r["nov"]) for r in g); nvm = math.sqrt(sum(f(r["nov_moe"]) ** 2 for r in g))
    return pop, hh, 100 * p65 / pop, 100 * p65m / pop, 100 * nv / hh, 100 * nvm / hh

def show(label, g):
    pop, hh, s65, m65, snv, mnv = pooled(g)
    med65 = statistics.median(100 * f(r["share65"]) for r in g)
    medn = statistics.median(100 * f(r["share_nov"]) for r in g if f(r["hh"]) > 0)
    print(f"  {label}: {len(g)} block groups, pop {int(pop)}, households {int(hh)}")
    print(f"     65+ share: pooled {s65:.1f}% (+/- {m65:.1f}) | median block group {med65:.1f}%")
    print(f"     no-vehicle households: pooled {snv:.1f}% (+/- {mnv:.1f}) | median block group {medn:.1f}%")

def report(title, g):
    print("=" * 60); print(title)
    n = max(1, len(g) // 10)
    ranked = sorted(g, key=lambda r: -f(r["gapA_m"]))
    top, rest = ranked[:n], ranked[n:]
    mi = 1609.344
    print(f"  top decile gap: {min(f(r['gapA_m']) for r in top)/mi:.2f} to {max(f(r['gapA_m']) for r in top)/mi:.2f} mi")
    print("  Williamson block groups in top decile:", sum(1 for r in top if r["county"] == "491"))
    print("  median population per top-decile block group:", int(statistics.median(f(r["pop"]) for r in top)))
    show("TOP DECILE by gap", top)
    show("REST", rest)
    show("ALL", g)

report("All city block groups with population", bgs)
report("Travis County only", [r for r in bgs if r["county"] == "453"])
