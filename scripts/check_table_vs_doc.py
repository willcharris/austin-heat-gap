import pandas as pd

t = pd.read_parquet("data/processed/austin_heat_gap.parquet")
t = t[t["pop"] > 0]
hot = lambda c: t[c].fillna(0).astype(int) == 1

expect = {2013: 14437, 2016: 11872, 2017: 10350, 2020: 12823, 2022: 12792, 2023: 13217, 2024: 13376, 2025: 11533}
print("per summer, set A, more than 1 mi (expected from hot_far_by_summer.py)")
for y, e in expect.items():
    got = round(t.loc[hot(f"hot_{y}") & (t["dist_A_mi"] > 1), "pop65"].sum())
    print(f"  {y}: {got:>7,} expected {e:>7,}  {'OK' if got == e else 'DIFF ' + str(got - e)}")
print("average layer, 1 mi (expected 12,517 / 12,458 / 9,202)")
for k, e in (("A", 12517), ("C", 12458), ("P", 9202)):
    got = round(t.loc[hot("hot_avg") & (t[f"dist_{k}_mi"] > 1), "pop65"].sum())
    print(f"  set {k}: {got:>7,} expected {e:>7,}  {'OK' if got == e else 'DIFF ' + str(got - e)}")
print("populated block groups flagged hot per summer:", {y: int(hot(f"hot_{y}").sum()) for y in expect})
