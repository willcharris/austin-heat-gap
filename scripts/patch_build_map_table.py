import shutil

p = "scripts/build_map_table.py"
shutil.copy(p, p + ".bak")
src = open(p, encoding="utf-8").read()
marker = "def stat(hot, av, d, thr):"
assert src.count(marker) == 1, "marker not found exactly once"

block = '''# --- hot third: rank only populated block groups; tied values share an average rank ---
def rerank_pop(v):
    ok = ~np.isnan(v) & (popz > 0)
    o = np.full(len(v), np.nan)
    r = pd.Series(v[ok]).rank(method="average").to_numpy() - 1
    o[ok] = r / (ok.sum() - 1)
    return o
raw = {y: np.where(popz > 0, raw[y], np.nan) for y in years}
H = {y: rerank_pop(raw[y]) for y in years}
avail = {y: ~np.isnan(raw[y]) for y in years}
HOT = {y: (H[y] > 2 / 3) & avail[y] for y in years}
avg_raw = np.nanmean(np.vstack([raw[y] for y in years]), axis=0)
heat_avg = rerank_pop(avg_raw); hot_avg = (heat_avg > 2 / 3) & ~np.isnan(heat_avg)
hot_k = np.sum([HOT[y] for y in years], axis=0); n_av = np.sum([avail[y] for y in years], axis=0)
pred = {}
for i, y in enumerate(years):
    if i >= 2:
        c = rerank_pop(np.nanmean(np.vstack([raw[z] for z in years[:i]]), axis=0)); pred[y] = (c > 2 / 3) & ~np.isnan(c)
'''
open(p, "w", encoding="utf-8").write(src.replace(marker, block + "\n" + marker))
print("patched; backup at", p + ".bak")
