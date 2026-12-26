"""Compare our intermediate results with the authors' Output/ files (log, .dta), and our Sheet 1 reading
with the authors' reshaped tabs. Read-only; nothing here feeds the main numbers."""
import os
import re

import numpy as np
import pandas as pd

import brey

TOL = 5e-6  # "agree at five decimals" = less than 0.000005 apart


def log_text(folder):
    p = brey.need(os.path.join(folder, "Log_file.log"))
    return open(p, encoding="latin-1").read().replace("\r", "")


def log_sum(txt, cmd_start):
    i = txt.index(cmd_start)
    block = txt[i:i + 800].split("\n")
    out = {}
    for ln in block[1:]:
        m = re.match(r"\s*(\S+)\s*\|\s+(\d+)\s+([-.\d]+)\s+([-.\d]+)\s+([-.\d]+)\s+([-.\d]+)", ln)
        if m:
            out[m.group(1)] = (int(m.group(2)), float(m.group(3)))
        if ln.startswith(". ") and out:
            break
    return out


def log_reg(txt, tag):
    i = txt.index(f". eststo {tag}:")
    j = txt.index("Absorbed degrees", i) if "reghdfe" in txt[i:i + 200] else txt.index(". estadd", i)
    block = txt[i:j]
    n = int(re.search(r"Number of obs\s+=\s+(\d+)", block).group(1))
    r2 = float(re.search(r"R-squared\s+=\s+([.\d]+)", block).group(1))
    coefs = {}
    for m in re.finditer(r"^\s*(\S+)\s*\|\s+(-?[.\d]+)\s+([.\d]+)\s", block, re.M):
        coefs[m.group(1)] = (float(m.group(2)), float(m.group(3)))
    return n, r2, coefs


def compare(folder, inputs, parts, res, means, chk):
    lines = ["AUTHORS' INTERMEDIATE OUTPUTS (free targets, compared after the run)"]
    txt = log_text(folder)
    m_t, m_a, m_f, m_a5 = means
    s1 = log_sum(txt, ". sum AI_adoption_main TertiaryL_5_82012")
    s2 = log_sum(txt, ". sum AI_adoption_main Share_firms50tertiary")
    for name, ours, (n, theirs), nn in (("log mean AI (267)", m_a, s1["AI_adoptio~n"], len(res[2]["sample"])),
                                        ("log mean tertiary (267)", m_t, s1["Tertia~82012"], len(res[2]["sample"])),
                                        ("log mean AI (88)", m_a5, s2["AI_adoptio~n"], len(res[5]["sample"])),
                                        ("log mean firms>50% (88)", m_f, s2["S~50tertiary"], len(res[5]["sample"]))):
        chk(name, f"{ours:.7f} N={nn}", f"{theirs} N={n}", abs(ours - theirs) < TOL and n == nn, "intermediate")
    names = {1: ["TertiaryL_5_82012"], 2: ["TertiaryL_5_82012"], 3: ["TertiaryL_5_82012", "SecondaryL_3_42012"],
             4: ["Share_firms50tertiary"], 5: ["Share_firms50tertiary"],
             6: ["Share_firms50tertiary", "Share_firms25tertiary", "Share_firms10tertiary"]}
    for c in range(1, 7):
        n, r2, coefs = log_reg(txt, f"temp{c}")
        r = res[c]
        ok = n == r["n"] and abs(r2 - r["r2"]) < 5e-5
        for i, v in enumerate(names[c]):
            b, se = coefs[v]
            ok &= abs(b - r["b"][i]) < TOL and abs(se - r["se"][i]) < TOL
            lines.append(f"  col {c} {v}: ours {r['b'][i]:.7f} ({r['se'][i]:.7f})  log {b} ({se})")
        chk(f"log regression col {c}", f"N={r['n']} R2={r['r2']:.4f}", f"N={n} R2={r2}", ok,
            "intermediate: N, R2 at 4 decimals, every coefficient and SE less than 0.000005 apart")

    # cell-by-cell tables
    for fname, ours, cols, key in (
            ("Eurostat_Tertiary_Education_Firm2021.dta", parts["firm"],
             dict(zip(brey.FIRM_CLASSES, ["Zeropercent", "From1to4percent", "From5to9percent", "From10to24percent",
                                          "From25to49percent", "From50to74percent", "percentorover"])), "firm"),
            ("Eurostat_Education.dta", parts["edu"],
             {"Primary2012": "PrimaryL_1_22012", "SecTer2012": "SecondaryTertiaryL_3_82012", "Sec2012": "SecondaryL_3_42012",
              "Primary2020": "PrimaryL_1_22020", "SecTer2020": "SecondaryTertiaryL_3_82020", "Sec2020": "SecondaryL_3_42020"},
             "education")):
        th = pd.read_stata(brey.need(os.path.join(folder, fname)), convert_categoricals=False)
        m = ours.merge(th, on=["ExpCountry", "ExpBrkDwn"], how="outer", indicator=True)
        only = (m._merge != "both").sum()
        diff = max(float(np.nanmax(np.abs(m[o].to_numpy(float) - m[t].to_numpy(float)))) for o, t in cols.items())
        chk(f"{key} table cell by cell", f"{len(ours)} cells", f"{len(th)} cells",
            only == 0 and diff < TOL, f"intermediate: cells in one only {only}; largest difference {diff:.2e}")

    # Sheet 1 (Eurostat export) against the authors' reshaped tabs
    ai = parts["ai"]
    ra = brey.rows(os.path.join(inputs, "Eurostat_AI.xlsx"), "AIdata")
    j = [k for k, x in enumerate(ra[0]) if brey.s(x) == "E_AI_PANY"][0]
    theirs = {(brey.s(r[0]), brey.s(r[1])): brey.destring(r[j]) for r in ra[1:] if r[0] is not None}
    bad = 0
    for r in ai.itertuples():
        t = theirs.get((r.ExpCountry, r.ExpBrkDwn), "absent")
        if t == "absent" or not ((np.isnan(t) and np.isnan(r.E_AI_PANY)) or t == r.E_AI_PANY):
            bad += 1
    chk("AI Sheet 1 vs authors' AIdata tab (E_AI_PANY)", f"{len(ai)} cells", "same values", bad == 0,
        f"intermediate: cells that differ {bad}")
    return lines
