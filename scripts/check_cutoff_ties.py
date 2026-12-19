import pandas as pd

t = pd.read_parquet("data/processed/austin_heat_gap.parquet")
t["geoid"] = t["geoid"].astype(str)
pop = t.set_index("geoid")
hs = pd.read_csv("data/processed/heat_summer.csv", dtype={"geoid": str})
ids = sorted(pop.index[pop["pop"] > 0])

for y in [2013, 2016, 2017, 2020, 2022, 2023, 2024, 2025]:
    v = hs[hs.year == y].set_index("geoid")["pct_mean"].reindex(ids)
    s = v.sort_values(ascending=False, kind="mergesort")
    a, b = s.iloc[198], s.iloc[199]
    straddle = a == b
    print(f"{y}: rank 199 = {a}, rank 200 = {b} -> {'TIE AT CUTOFF' if straddle else 'no tie at cutoff'}")
    if straddle:
        for g in s[s == a].index:
            print(f"     {g} pop65={pop.loc[g, 'pop65']:.0f} distA={pop.loc[g, 'dist_A_mi']:.2f} mi")
