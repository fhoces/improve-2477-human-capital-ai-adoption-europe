"""Python translation of the Table 1 part of the authors' Stata do-file (EU_AI_Analysis.do),
built from Eurostat's own export tabs ("Sheet 1") of the three data workbooks.

Values come only from the "Sheet 1" tabs. The authors' crosswalks (Crosswalk_NACE.xlsx,
Crosswalk_Countries.xlsx, and the Original -> ExpBrkDwn pairs of the AIdata tab) are read from
their files, never typed here.
"""
import os
import re
import sys

import numpy as np
import openpyxl
import pandas as pd

FIRM_CLASSES = ["Zero percent", "From 1 to 4 percent", "From 5 to 9 percent", "From 10 to 24 percent",
                "From 25 to 49 percent", "From 50 to 74 percent", "75 percent or over"]
EDU_LEVELS = {  # Eurostat ISCED11 labels -> short names used here
    "Less than primary, primary and lower secondary education (levels 0-2)": "Primary",
    "Upper secondary, post-secondary non-tertiary and tertiary education (levels 3-8)": "SecTer",
    "Upper secondary and post-secondary non-tertiary education (levels 3 and 4)": "Sec",
}


def need(path):
    if not os.path.exists(path):
        sys.exit(f"STOP: input missing: {os.path.basename(path)}")
    return path


def rows(path, sheet):
    wb = openpyxl.load_workbook(need(path), read_only=True, data_only=True)
    if sheet not in wb.sheetnames:
        sys.exit(f"STOP: sheet {sheet!r} missing in {os.path.basename(path)}")
    out = [list(r) for r in wb[sheet].iter_rows(values_only=True)]
    wb.close()
    return out


def destring(v):
    """Stata `destring, force`: numbers stay, anything else (':' etc.) becomes missing."""
    if v is None:
        return np.nan
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip()
    try:
        return float(s)
    except ValueError:
        return np.nan


def s(v):
    return "" if v is None else str(v)


def header_index(rs, first_cell_prefix):
    for i, r in enumerate(rs):
        if s(r[0]).startswith(first_cell_prefix):
            return i
    sys.exit(f"STOP: header {first_cell_prefix!r} not found")


def data_block(rs, start):
    """Rows from start until the first fully empty row (Eurostat footer follows)."""
    out = []
    for r in rs[start:]:
        if all(x is None or s(x) == "" for x in r):
            break
        out.append(r)
    return out


def norm(h):
    return re.sub(r"[^A-Za-z0-9_]", "", s(h))


# ---------------------------------------------------------------- crosswalks (authors' files)
def crosswalks(inp):
    p = os.path.join(inp, "Crosswalk_NACE.xlsx")
    r2 = rows(p, "Nace2")[:72]  # Stata: cellrange(A1:D72) firstrow
    hdr = [norm(h) for h in r2[0][:4]]
    if hdr != ["NACE_AI", "NACE_AI_LABEL", "NACE_R2Codes", "NACE_R2Labels"]:
        sys.exit(f"STOP: unexpected Nace2 header {hdr}")
    nace2 = pd.DataFrame([[s(x) for x in r[:4]] for r in r2[1:]], columns=hdr)
    if nace2.NACE_R2Codes.duplicated().any():
        sys.exit("STOP: Nace2 crosswalk not unique in NACE_R2Codes (Stata merge m:1 would fail)")

    r1 = rows(p, "Nace1")
    hdr1 = [norm(h) for h in r1[0][:3]]
    if hdr1 != ["NACE_AI", "NACE_AI_LABEL", "NACECodes"]:
        sys.exit(f"STOP: unexpected Nace1 header {hdr1}")
    nace1 = pd.DataFrame([[s(x) for x in r[:3]] for r in r1[1:]], columns=hdr1)
    nace1 = nace1[nace1.NACECodes != ""]  # keep if NACECodes!=""

    rc = rows(os.path.join(inp, "Crosswalk_Countries.xlsx"), "Sheet 1")
    hdrc = [norm(h) for h in rc[0][:2]]
    if hdrc != ["ExpCountry", "GEOLabels"]:
        sys.exit(f"STOP: unexpected country crosswalk header {hdrc}")
    ctry = pd.DataFrame([[s(x) for x in r[:2]] for r in rc[1:] if r[0] is not None], columns=hdrc)

    # AI industries: pairs Original -> ExpBrkDwn from the authors' AIdata tab (a crosswalk, not values)
    ra = rows(os.path.join(inp, "Eurostat_AI.xlsx"), "AIdata")
    hdra = [s(h) for h in ra[0][:3]]
    if hdra != ["ExpCountry", "ExpBrkDwn", "Original"]:
        sys.exit(f"STOP: unexpected AIdata header {hdra}")
    pairs = {(s(r[2]), s(r[1])) for r in ra[1:]
             if r[0] is not None and re.fullmatch(r"[A-Z]{2}|EU27_2020", s(r[0]))}
    ai_map = {}
    for orig, brk in pairs:
        if orig in ai_map and ai_map[orig] != brk:
            sys.exit(f"STOP: AI industry {orig} maps to two codes")
        ai_map[orig] = brk
    return nace2, nace1, ctry, ai_map


# ---------------------------------------------------------------- firm file (INN_CIS12_EDUC, 2020)
def firm_table(inp, nace2, ctry):
    rs = rows(os.path.join(inp, "Enterprises_by_university_employment_All_NACE.xlsx"), "Sheet 1")
    h = header_index(rs, "PERCENT (Labels)")
    labels = rs[h]
    cols = {}
    for c in FIRM_CLASSES:
        idx = [j for j, x in enumerate(labels) if s(x) == c]
        if len(idx) != 1:
            sys.exit(f"STOP: firm class {c!r} not found once")
        cols[c] = idx[0]
    if not s(rs[h + 1][0]).startswith("GEO (Labels)") or not s(rs[h + 1][1]).startswith("NACE_R2 (Codes)"):
        sys.exit("STOP: firm sheet layout changed")
    rec = []
    for r in data_block(rs, h + 2):
        rec.append([s(r[0]), s(r[1])] + [destring(r[cols[c]]) for c in FIRM_CLASSES])
    d = pd.DataFrame(rec, columns=["GEOLabels", "NACE_R2Codes"] + FIRM_CLASSES)
    n_raw = len(d)
    d = d[~d[FIRM_CLASSES].isna().all(axis=1)].copy()          # drop if all missing
    d[FIRM_CLASSES] = d[FIRM_CLASSES].fillna(0.0)               # mvencode mv(0)
    d = d.merge(nace2[["NACE_R2Codes", "NACE_AI", "NACE_AI_LABEL"]], on="NACE_R2Codes", how="inner")
    unknown = set(d.GEOLabels) - set(ctry.GEOLabels)
    if unknown:                                                # assert merge_COUNTRY!=1
        sys.exit(f"STOP: firm countries not in crosswalk: {sorted(unknown)}")
    d = d.merge(ctry, on="GEOLabels", how="inner")              # drop if merge_COUNTRY==2
    g = d.groupby(["ExpCountry", "NACE_AI", "NACE_AI_LABEL"], as_index=False)[FIRM_CLASSES].sum()
    g = g[g.NACE_AI != ""].rename(columns={"NACE_AI": "ExpBrkDwn"}).drop(columns="NACE_AI_LABEL")
    if g.duplicated(["ExpCountry", "ExpBrkDwn"]).any():
        sys.exit("STOP: firm table not unique by country x industry")
    return g.reset_index(drop=True), n_raw


# ---------------------------------------------------------------- education file (EDAT_LFS_9910)
def edu_table(inp, nace1):
    rs = rows(os.path.join(inp, "Employees_by_Education_2012_20.xlsx"), "Sheet 1")
    t = header_index(rs, "TIME")
    years, labs = rs[t], rs[t + 1]
    cur, cols = None, {}
    for j in range(len(labs)):
        if s(years[j]) in ("2012", "2020"):
            cur = s(years[j])
        if cur and s(labs[j]) in EDU_LEVELS:
            key = EDU_LEVELS[s(labs[j])] + cur
            if key in cols:
                sys.exit(f"STOP: education column {key} found twice")
            cols[key] = j
    want = [a + y for y in ("2012", "2020") for a in ("Primary", "SecTer", "Sec")]
    if sorted(cols) != sorted(want):
        sys.exit(f"STOP: education columns found {sorted(cols)}")
    if not s(rs[t + 2][0]).startswith("GEO (Codes)") or not s(rs[t + 2][2]).startswith("NACE_R2 (Codes)"):
        sys.exit("STOP: education sheet layout changed")
    rec = [[s(r[0]), s(r[2])] + [destring(r[cols[k]]) for k in want] for r in data_block(rs, t + 3)]
    d = pd.DataFrame(rec, columns=["ExpCountry", "NACECodes"] + want)
    v12, v20 = want[:3], want[3:]
    d = d[~(d[v12].isna().all(axis=1) | d[v20].isna().all(axis=1))].copy()
    d[want] = d[want].fillna(0.0)
    m = d.merge(nace1, on="NACECodes", how="outer", indicator=True)
    if (m._merge != "both").any():                              # assert merge_NACE==3
        bad = m[m._merge != "both"][["NACECodes", "_merge"]].drop_duplicates()
        sys.exit(f"STOP: education NACE codes do not all match: {bad.values.tolist()}")
    g = m.groupby(["ExpCountry", "NACE_AI", "NACE_AI_LABEL"], as_index=False)[want].mean()
    g[want] = g[want] / 100.0
    g.loc[g.Primary2012 == 0, "Primary2012"] = 1 - g.SecTer2012
    g.loc[g.Primary2020 == 0, "Primary2020"] = 1 - g.SecTer2020
    g = g[g.NACE_AI != ""].rename(columns={"NACE_AI": "ExpBrkDwn"}).drop(columns="NACE_AI_LABEL")
    if g.duplicated(["ExpCountry", "ExpBrkDwn"]).any():
        sys.exit("STOP: education table not unique by country x industry")
    return g.reset_index(drop=True)


# ---------------------------------------------------------------- AI file (ISOC_EB_AIN2, 2021)
def ai_table(inp, ai_map):
    rs = rows(os.path.join(inp, "Eurostat_AI.xlsx"), "Sheet 1")
    h = header_index(rs, "INDIC_IS (Codes)")
    idx = [j for j, x in enumerate(rs[h]) if s(x) == "E_AI_PANY"]
    if len(idx) != 1:
        sys.exit("STOP: E_AI_PANY not found once in the AI sheet")
    j = idx[0]
    if not s(rs[h + 1][0]).startswith("GEO (Codes)"):
        sys.exit("STOP: AI sheet layout changed")
    rec = [[s(r[0]), s(r[1]), destring(r[j])] for r in data_block(rs, h + 2)]
    d = pd.DataFrame(rec, columns=["ExpCountry", "Original", "E_AI_PANY"])
    miss = set(d.Original) - set(ai_map)
    if miss:
        sys.exit(f"STOP: AI industries without a code: {sorted(miss)}")
    d["ExpBrkDwn"] = d.Original.map(ai_map)
    if d.duplicated(["ExpCountry", "ExpBrkDwn"]).any():
        sys.exit("STOP: AI table not unique by country x industry")
    return d


def build(inp, single=True):
    """Return the analysis table (one row per country x industry) as in the do-file before Table 1."""
    nace2, nace1, ctry, ai_map = crosswalks(inp)
    firm, n_firm_raw = firm_table(inp, nace2, ctry)
    edu = edu_table(inp, nace1)
    ai = ai_table(inp, ai_map)
    f32 = (lambda x: x.astype(np.float32).astype(np.float64)) if single else (lambda x: x)
    df = ai.merge(firm, on=["ExpCountry", "ExpBrkDwn"], how="outer")
    df = df.merge(edu, on=["ExpCountry", "ExpBrkDwn"], how="outer")
    df["AI"] = f32(df.E_AI_PANY / 100.0)
    tot = df[FIRM_CLASSES].sum(axis=1, min_count=7)
    tot = tot.where(tot != 0)  # Stata: x/0 is missing
    df["Firms50"] = f32((df["From 50 to 74 percent"] + df["75 percent or over"]) / tot)
    df["Firms25"] = f32((df["From 25 to 49 percent"] + df["From 50 to 74 percent"] + df["75 percent or over"]) / tot)
    df["Firms10"] = f32((df["From 10 to 24 percent"] + df["From 25 to 49 percent"] + df["From 50 to 74 percent"]
                         + df["75 percent or over"]) / tot)
    df["Tertiary2012"] = f32(df.SecTer2012 - df.Sec2012)
    df["Secondary2012"] = df.Sec2012  # SecondaryL_3_42012 is the imported (double) variable
    df = df[df.ExpCountry != "EU27_2020"].reset_index(drop=True)
    info = dict(firm_cells=len(firm), firm_rows_raw=n_firm_raw, edu_cells=len(edu), ai_cells=len(ai))
    return df, dict(firm=firm, edu=edu, ai=ai), info


# ---------------------------------------------------------------- estimation
def drop_singletons(d, fes):
    d = d.copy()
    while True:
        keep = np.ones(len(d), bool)
        for fe in fes:
            cnt = d.groupby(fe)[fe].transform("size")
            keep &= (cnt > 1).values
        if keep.all():
            return d
        d = d[keep]


def ols(df, y, xs, fe=False):
    d = df.dropna(subset=[y] + xs)
    n_before = len(d)
    if fe:
        d = drop_singletons(d, ["ExpCountry", "ExpBrkDwn"])
    X = d[xs].to_numpy(float)
    parts = [X, np.ones((len(d), 1))]
    if fe:
        parts.append(pd.get_dummies(d.ExpCountry, drop_first=True).to_numpy(float))
        parts.append(pd.get_dummies(d.ExpBrkDwn, drop_first=True).to_numpy(float))
    Z = np.hstack(parts)
    Y = d[y].to_numpy(float)
    beta, *_ = np.linalg.lstsq(Z, Y, rcond=None)
    e = Y - Z @ beta
    n, k = Z.shape[0], np.linalg.matrix_rank(Z)
    ZtZi = np.linalg.pinv(Z.T @ Z)
    V = ZtZi @ (Z.T * e ** 2) @ Z @ ZtZi * n / (n - k)  # HC1
    r2 = 1 - (e @ e) / ((Y - Y.mean()) @ (Y - Y.mean()))
    return dict(b=beta[:len(xs)], se=np.sqrt(np.diag(V))[:len(xs)], n=n, n_before_singletons=n_before, r2=r2,
                sample=d)


def table1(df):
    spec = [
        (1, ["Tertiary2012"], False), (2, ["Tertiary2012"], True), (3, ["Tertiary2012", "Secondary2012"], True),
        (4, ["Firms50"], False), (5, ["Firms50"], True), (6, ["Firms50", "Firms25", "Firms10"], True),
    ]
    return {c: ols(df, "AI", xs, fe) | dict(xs=xs) for c, xs, fe in spec}


def share(res, x):
    smp = res["sample"]
    return res["b"][0] * smp[x].mean() / smp["AI"].mean()
