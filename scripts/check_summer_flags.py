import pandas as pd

t = pd.read_parquet("data/processed/austin_heat_gap.parquet")
t["geoid"] = t["geoid"].astype(str)
hs = pd.read_csv("data/processed/heat_summer.csv", dtype={"geoid": str})

for y in [2013, 2016, 2017, 2020, 2022, 2023, 2024, 2025]:
    pm_all = hs[hs["year"] == y].set_index("geoid")["pct_mean"]
    d = t[t["pop"] > 0].set_index("geoid").join(pm_all.rename("pm"))
    d = d[d["pm"].notna()]
    n = len(d)
    k = round(n / 3)
    ref = d["pm"].rank(method="first", ascending=False) <= k
    tab = d[f"hot_{y}"] == 1
    diff = d[ref != tab]
    print(f"{y}: n={n} k={k} table_hot={int(tab.sum())} ref_hot={int(ref.sum())} differ={len(diff)}")
    for g, r in diff.iterrows():
        print(f"   {g} pm={r['pm']:.5f} pop65={r['pop65']:.0f} table={bool(tab[g])} ref={bool(ref[g])}")
    zr = pm_all.rank(method="first", ascending=False)
    zz = [(g, round(float(pm_all[g]), 4), int(zr[g])) for g in t[t["pop"] == 0]["geoid"] if g in pm_all.index]
    print("   zero-pop block groups (geoid, pm, rank of 601):", zz)
