"""Run everything: python3 code/run_all.py <inputs folder> [--out <out folder>] [--authors-output <folder>]

<inputs folder> holds the five workbooks of the authors' Source/ folder.
--authors-output (optional) is the authors' Output/ folder; it is only read to compare intermediate
results (never used to compute anything).
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import brey  # noqa: E402

BAND = 0.04


def load_targets():
    t = pd.read_csv(os.path.join(HERE, "..", "test", "targets.tsv"), sep="\t")
    return {r.name: (float(r.value), int(r.digits), r.place_in_paper) for r in t.itertuples()}


def rounds_to(x, target, digits):
    return round(round(x, digits) - target, 9) == 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs")
    ap.add_argument("--out", default=os.path.join(HERE, "..", "out"))
    ap.add_argument("--authors-output", default=None)
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    T = load_targets()
    lines, checks = [], []

    def chk(name, ours, target, ok, note=""):
        checks.append(f"{'PASS' if ok else 'FAIL'}\t{name}\tours={ours}\ttarget={target}\t{note}")
        return ok

    df, parts, info = brey.build(a.inputs, single=True)
    dfd, _, _ = brey.build(a.inputs, single=False)
    res, resd = brey.table1(df), brey.table1(dfd)

    # ---- Table 1
    lines.append("TABLE 1 (ours, single precision as in Stata storage)")
    for c, r in res.items():
        cells = "  ".join(f"{x}={b:.4f} ({s:.4f})" for x, b, s in zip(r["xs"], r["b"], r["se"]))
        lines.append(f"  col {c}: {cells}  N={r['n']} (before singleton drop {r['n_before_singletons']})  R2={r['r2']:.4f}")
    for c, r in res.items():
        chk(f"N col {c}", r["n"], int(T[f"n_col{c}"][0]), r["n"] == int(T[f"n_col{c}"][0]), "gate")
    names = {1: [""], 2: [""], 3: ["", "_sec"], 4: [""], 5: [""], 6: ["", "_25", "_10"]}
    for c, r in res.items():
        for i, suf in enumerate(names[c]):
            for kind, val in (("b", r["b"][i]), ("se", r["se"][i])):
                key = f"{kind}_col{c}{suf}"
                if key in T:
                    tv, dg, _ = T[key]
                    chk(key, f"{val:.5f}", tv, rounds_to(val, tv, dg), "gate" if c in (2, 5) else "secondary")
        tv, dg, _ = T[f"r2_col{c}"]
        chk(f"r2_col{c}", f"{r['r2']:.5f}", tv, rounds_to(r["r2"], tv, dg), "secondary")

    # ---- means and shares
    s2, s5 = res[2]["sample"], res[5]["sample"]
    m_t, m_a = s2.Tertiary2012.mean(), s2.AI.mean()
    m_f, m_a5 = s5.Firms50.mean(), s5.AI.mean()
    chk("mean tertiary (N 267)", f"{m_t:.5f}", T["mean_tertiary_267"][0], rounds_to(m_t, T["mean_tertiary_267"][0], 3), "gate")
    chk("mean AI (N 267)", f"{m_a:.5f}", T["mean_ai_267"][0], rounds_to(m_a, T["mean_ai_267"][0], 3), "gate")
    sh2 = brey.share(res[2], "Tertiary2012")
    sh5 = brey.share(res[5], "Firms50")
    lines.append("")
    lines.append(f"MEANS: tertiary 2012 {m_t:.5f}, AI {m_a:.5f} (N {len(s2)}); firms >50% {m_f:.5f}, AI {m_a5:.5f} (N {len(s5)})")
    lines.append(f"MAIN: share col 2 = {sh2:.5f} (paper 0.345); share col 5 = {sh5:.5f} (paper 0.502)")

    # wrong variants (frozen list)
    wrong = {
        "col1 coefficient, 34.5 formula": brey.share(res[1], "Tertiary2012"),
        "col3 coefficient, 34.5 formula": brey.share(res[3], "Tertiary2012"),
        "col4 coefficient, 50.2 formula": brey.share(res[4], "Firms50"),
        "col6 coefficient, 50.2 formula": brey.share(res[6], "Firms50"),
        "col5 with AI mean of the 267 sample": res[5]["b"][0] * m_f / m_a,
    }
    lines.append("WRONG VARIANTS (frozen list):")
    in_band = {"share_col2": False, "share_col5": False}
    for k, v in wrong.items():
        tgt = "share_col2" if "34.5" in k else "share_col5"
        tv = T[tgt][0]
        inside = abs(v / tv - 1) <= BAND
        in_band[tgt] |= inside
        lines.append(f"  {k}: {v:.4f}  {'INSIDE' if inside else 'outside'} the band of {tv}")
    for tgt, val in (("share_col2", sh2), ("share_col5", sh5)):
        tv = T[tgt][0]
        ok = abs(val / tv - 1) <= BAND and val > 0
        need_round = in_band[tgt]
        if need_round:
            ok = ok and rounds_to(val, tv, 3)
        chk(f"MAIN {tgt}", f"{val:.5f}", tv, ok,
            f"band 4% [{tv*(1-BAND):.4f}, {tv*(1+BAND):.4f}]; rounding required: {need_round}; rounds to printed: {rounds_to(val, tv, 3)}")

    # precision: single vs double
    sh2d, sh5d = brey.share(resd[2], "Tertiary2012"), brey.share(resd[5], "Firms50")
    chk("single vs double, share col 2", f"{sh2:.8f} vs {sh2d:.8f}", "< 0.000005 apart", abs(sh2 - sh2d) < 5e-6, "precision")
    chk("single vs double, share col 5", f"{sh5:.8f} vs {sh5d:.8f}", "< 0.000005 apart", abs(sh5 - sh5d) < 5e-6, "precision")

    # diagnostics (not the headline)
    lines.append("DIAGNOSTICS (other readings of 'explains', not the headline):")
    lines.append(f"  (a) printed rounded inputs: 0.084*26.7/6.5 = {0.084*26.7/6.5:.4f}; "
                 f"col 5 with rounded coef and our rounded means: {round(res[5]['b'][0],3)*round(m_f,3)/round(m_a5,3):.4f}")
    lines.append(f"  (a2) printed coefficients (0.084, 0.124) with our unrounded means: col 2 {0.084*m_t/m_a:.4f}, col 5 {0.124*m_f/m_a5:.4f}")
    lines.append(f"  (b) col 5 with AI mean of 267 sample: {wrong['col5 with AI mean of the 267 sample']:.4f}")
    for c, x in ((2, "Tertiary2012"), (5, "Firms50")):
        smp, b = res[c]["sample"], res[c]["b"][0]
        vs = b ** 2 * smp[x].var() / smp.AI.var()
        fr = b * (smp[x].max() - smp[x].min()) / (smp.AI.max() - smp.AI.min())
        lines.append(f"  col {c}: (c) variance share {vs:.4f}; (d) ratio of fitted ranges {fr:.4f}")
    lines.append(f"  (e) double precision: col 2 {sh2d:.6f}, col 5 {sh5d:.6f}")
    lines.append(f"INFO: {info}")

    # ---- authors' intermediate outputs (optional)
    if a.authors_output:
        import compare_authors
        lines.append("")
        lines += compare_authors.compare(a.authors_output, a.inputs, parts, res, (m_t, m_a, m_f, m_a5), chk)

    with open(os.path.join(a.out, "results.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    with open(os.path.join(a.out, "checks.txt"), "w") as f:
        f.write("\n".join(checks) + "\n")
    keep = ["ExpCountry", "ExpBrkDwn", "AI", "Tertiary2012", "Secondary2012", "Firms50", "Firms25", "Firms10"]
    df[keep].sort_values(["ExpCountry", "ExpBrkDwn"]).to_csv(os.path.join(a.out, "analysis_cells.csv"), index=False,
                                                              float_format="%.8g")
    print("\n".join(lines))
    print("\n".join(checks))
    nfail = sum(c.startswith("FAIL") for c in checks)
    print(f"{len(checks)} checks, {nfail} failed")
    return sh2, sh5


if __name__ == "__main__":
    main()
