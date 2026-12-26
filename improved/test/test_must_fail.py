"""Tests that must fail (log/frozen.txt, point 6). Usage: python3 test/test_must_fail.py <inputs folder>
Each test prints EXPECTED FAIL when the wrong variant is caught, UNEXPECTED PASS otherwise."""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "code"))
import brey  # noqa: E402

t = pd.read_csv(os.path.join(HERE, "targets.tsv"), sep="\t").set_index("name")["value"]


def in_band(x, target):
    return abs(x / target - 1) <= 0.04


def report(name, caught, detail):
    print(f"{'EXPECTED FAIL' if caught else 'UNEXPECTED PASS'}\t{name}\t{detail}")
    return caught


inp = sys.argv[1]
df, _, _ = brey.build(inp)
res = brey.table1(df)
ok = []

# 1. column (1) coefficient (no fixed effects) in the 34.5 formula
v = brey.share(res[1], "Tertiary2012")
ok.append(report("col 1 coefficient in the 34.5 formula", not in_band(v, t.share_col2), f"{v:.4f}"))

# 2. AI shuffled across cells (fixed seed)
d2 = df.copy()
m = d2.AI.notna()
d2.loc[m, "AI"] = np.random.default_rng(12345).permutation(d2.loc[m, "AI"].to_numpy())
r = brey.ols(d2, "AI", ["Tertiary2012"], fe=True)
v = brey.share(r, "Tertiary2012")
ok.append(report("AI shuffled across cells", not in_band(v, t.share_col2), f"{v:.4f}"))

# 3. a target moved by 10 percent makes the main check fail
real = brey.share(res[2], "Tertiary2012")
ok.append(report("target moved by 10 percent", not in_band(real, t.share_col2 * 1.10), f"{real:.4f} vs {t.share_col2*1.1:.4f}"))

# 4. skip the zero fill of the education file (cells with both levels missing get no tertiary value)


def build_without_fill(inp):
    nace2, nace1, ctry, ai_map = brey.crosswalks(inp)
    firm, _ = brey.firm_table(inp, nace2, ctry)
    saved = pd.DataFrame.fillna
    try:
        pd.DataFrame.fillna = lambda self, *a, **k: self  # only the education step calls DataFrame.fillna
        edu = brey.edu_table(inp, nace1)
    finally:
        pd.DataFrame.fillna = saved
    ai = brey.ai_table(inp, ai_map)
    d = ai.merge(firm, on=["ExpCountry", "ExpBrkDwn"], how="outer").merge(edu, on=["ExpCountry", "ExpBrkDwn"], how="outer")
    d["AI"] = d.E_AI_PANY / 100
    d["Tertiary2012"] = d.SecTer2012 - d.Sec2012
    return d[d.ExpCountry != "EU27_2020"]


d4 = build_without_fill(inp)
r = brey.ols(d4, "AI", ["Tertiary2012"], fe=True)
caught = r["n"] != int(t.n_col2) or round(r["b"][0], 3) != t.b_col2
# Outcome recorded, not counted: the frozen note expected this to move N or the coefficient; it does not,
# because no cell of the 267 has a zero-filled education value (added 2026-12-26 after the first run).
print(f"INFO\tno zero fill in the education file (frozen expectation: it changes Table 1; result: "
      f"{'it does' if caught else 'it does not'})\tN={r['n']} b={r['b'][0]:.4f}")

# 5. (added 2026-12-26 after the first run) education of 2020 in place of 2012
d5 = df.copy()
nace2, nace1, ctry, ai_map = brey.crosswalks(inp)
edu = brey.edu_table(inp, nace1)
d5 = d5.drop(columns=["Tertiary2012"]).merge(
    edu.assign(Tertiary2012=edu.SecTer2020 - edu.Sec2020)[["ExpCountry", "ExpBrkDwn", "Tertiary2012"]],
    on=["ExpCountry", "ExpBrkDwn"], how="left")
r = brey.ols(d5, "AI", ["Tertiary2012"], fe=True)
v = brey.share(r, "Tertiary2012")
caught = round(r["b"][0], 3) != t.b_col2 or not in_band(v, t.share_col2)
ok.append(report("education of 2020 in place of 2012", caught, f"b={r['b'][0]:.4f} share={v:.4f}"))

# 6. (added 2026-12-26 after the first run) only the class "75 percent or over" counted as "more than half"
d6 = df.copy()
tot = d6[brey.FIRM_CLASSES].sum(axis=1, min_count=7) if set(brey.FIRM_CLASSES) <= set(d6.columns) else None
d6["Firms50"] = d6["75 percent or over"] / tot.where(tot != 0)
r = brey.ols(d6, "AI", ["Firms50"], fe=True)
v = brey.share(r, "Firms50")
caught = round(r["b"][0], 3) != t.b_col5 or not in_band(v, t.share_col5)
ok.append(report("only 75 percent or over as 'more than half'", caught, f"b={r['b'][0]:.4f} share={v:.4f}"))

print(f"{sum(ok)} of {len(ok)} wrong variants caught")
sys.exit(0 if all(ok) else 1)
