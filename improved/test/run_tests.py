"""Tests on made-up numbers (frozen T1 to T6). Each test also runs a planted error that must fail.
Usage: python3 -I test/run_tests.py
"""
import os, subprocess, sys, tempfile
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "code"))
import exposure, panel, run_all  # noqa: E402

results = []


def check(name, good, planted):
    results.append((name, bool(good), not bool(planted)))
    print("%-34s correct=%s  planted error caught=%s" % (name, bool(good), not bool(planted)))


# T1 SDiD wrapper on a made-up panel with a constant effect of 50 after month 2022-12
months = pd.period_range("2021-01", "2023-06", freq="M").astype(str)
rng = np.random.default_rng(0)
rows = []
for j in range(12):
    a, s = rng.normal(500, 50), rng.normal(0, 1)
    for t, m in enumerate(months):
        rows.append(("C%02d" % j, m, a + 2 * t + s * np.sin(t / 3), 10))
cmean = {m: np.mean([r[2] for r in rows if r[1] == m]) for m in months}
for j in range(2):
    a = 650 + 20 * j
    for t, m in enumerate(months):
        base = cmean[m] - 500 + a
        rows.append(("T%d" % j, m, base + (50 if m >= "2022-12" else 0), 10))
P = pd.DataFrame(rows, columns=["occ2010", "ym", "y", "n"])
G = pd.DataFrame({"occ2010": sorted(P["occ2010"].unique())})
G["treated"] = G["occ2010"].str.startswith("T").astype(int)
td = tempfile.mkdtemp()
P.to_csv(os.path.join(td, "p.csv"), index=False)
G.to_csv(os.path.join(td, "g.csv"), index=False)


def sdid(post0, panel_csv="p.csv"):
    out = os.path.join(td, "u.csv")
    subprocess.run(["Rscript", os.path.join(ROOT, "code", "sdid_by_unit.R"), os.path.join(td, panel_csv),
                    os.path.join(td, "g.csv"), post0, out], check=True, capture_output=True)
    return pd.read_csv(out)


u = sdid("2022-12")
u_bad = sdid("2022-11")  # planted: post window one month early
check("T1 SDiD returns planted effect", np.allclose(u["estimate"], 50, atol=0.5),
      np.allclose(u_bad["estimate"], 50, atol=0.5))

# T6 balanced donors: drop one month of one control; it must leave the donor pool
P6 = P[~((P["occ2010"] == "C00") & (P["ym"] == "2021-05"))]
P6.to_csv(os.path.join(td, "p6.csv"), index=False)
u6 = sdid("2022-12", "p6.csv")
check("T6 control with a gap excluded", (u6["n_donors"] == 11).all(), (u6["n_donors"] == 12).all())

# T2 deflator base
cpi = pd.DataFrame({"observation_date": ["2010-01-01", "2010-02-01", "2025-08-01"], "v": [200.0, 201.0, 300.0]})
cpi.to_csv(os.path.join(td, "cpi.csv"), index=False)
f = panel.cpi_factors(os.path.join(td, "cpi.csv"), "2010-01")
fb = panel.cpi_factors(os.path.join(td, "cpi.csv"), "2025-08")
check("T2 deflator base January 2010", abs(f["2010-01"] - 1) < 1e-12 and abs(f["2025-08"] - 200 / 300) < 1e-12,
      abs(fb["2010-01"] - 1) < 1e-12 and abs(fb["2025-08"] - 200 / 300) < 1e-12)

# T3 strict median split with ties
ex = pd.DataFrame({"exposure": [0, 0, 0, 0.1, 0.1, 0.1, 0.1, 0.3, 0.5]})
med, tr = run_all.split_median(ex, "strictly_above_median")
planted = (ex["exposure"] >= med).astype(int)
check("T3 strictly above the median", med == 0.1 and tr.sum() == 2, planted.sum() == 2)

# T4 weighted mean
e, w = np.array([100.0, -20.0, 40.0]), np.array([10.0, 1.0, 1.0])
check("T4 weighted by records", abs(run_all.weighted_mean(e, w) - 85.0) < 1e-9, abs(e.mean() - 85.0) < 1e-9)

# T5 code chain on a made-up Census list
cl = pd.DataFrame({"title": ["a", "b", "c", "d"], "census": ["2850", "1020", "0050", "1010"],
                   "soc": ["27-3043", "15-113X", "11-2020", "15-1131"]})
m = exposure.soc_to_census(["27-3043", "15-1132", "15-1133", "11-2021", "15-1131"], cl)
exact_only = {s: (cl.loc[cl["soc"] == s, "census"].iloc[0] if (cl["soc"] == s).any() else None)
              for s in ["27-3043", "15-1132", "15-1133", "11-2021", "15-1131"]}
want = {"27-3043": "2850", "15-1132": "1020", "15-1133": "1020", "11-2021": "0050", "15-1131": "1010"}
check("T5 SOC to Census 2010 chain", m == want, exact_only == want)

# C5 one-to-one rule: most rows, ties to the lowest code
mp = panel.one_to_one([("A", "0100"), ("A", "0200"), ("A", "0200"), ("B", "0300"), ("B", "0110")])
check("C5 most rows, ties lowest", mp == {"A": "0200", "B": "0110"}, mp == {"A": "0100", "B": "0300"})

# C5b sheet layout: a blank code cell on a row whose other side has a code means the code above
sheet = pd.DataFrame([["t", None, None, None], [None, None, None, None], [None, None, None, None],
                      ["SOC", "2010 Census Code", "x", "2018 Census Code"],
                      ["15-113X", "1020", "a", None], [None, None, "b", "1021"], [None, None, "c", "1022"],
                      [None, None, "title only", None], ["15-1131", "1010", "d", "1010"]])
xp = os.path.join(td, "sheet.xlsx")
sheet.to_excel(xp, sheet_name="S", header=False, index=False)
pairs = panel._sheet_pairs(xp, "S", "2010 Census Code", "2018 Census Code")
def planted_reader(path):  # the first run's reader: drops rows with a blank cell
    d = pd.read_excel(path, sheet_name="S", header=None, dtype=str)
    d.columns = [str(c) for c in d.iloc[3]]
    d = d.iloc[4:][["2010 Census Code", "2018 Census Code"]].dropna()
    return list(d.itertuples(index=False, name=None))
want5 = [("1010", "1010"), ("1020", "1021"), ("1020", "1022")]
check("C5b continuation rows read", sorted(pairs) == want5, sorted(planted_reader(xp)) == want5)

# C5c head of a split after a coded row: it must not be paired with the new code above (second check)
sheet2 = pd.DataFrame([["t", None, None, None], [None, None, None, None], [None, None, None, None],
                       ["SOC", "2010 Census Code", "x", "2018 Census Code"],
                       ["15-1131", "1010", "d", "1010"], ["15-113X", "1020", "a", None], [None, None, "b", "1021"],
                       [None, None, "c", "1022"], ["15-1134", "1030", "e", None], ["15-1199", "1107", "f", "1108"]])
xp2 = os.path.join(td, "sheet2.xlsx")
sheet2.to_excel(xp2, sheet_name="S", header=False, index=False)
pairs2 = panel._sheet_pairs(xp2, "S", "2010 Census Code", "2018 Census Code")
def planted_fill_all(path):  # planted: every blank code cell takes the code above, heads of splits too
    d = pd.read_excel(path, sheet_name="S", header=None, dtype=str).iloc[4:, [1, 3]]
    out, lo, ln = [], None, None
    for o, n in d.itertuples(index=False, name=None):
        o = o if isinstance(o, str) else lo
        n = n if isinstance(n, str) else ln
        out.append((o, n)); lo, ln = o, n
    return out
want6 = [("1010", "1010"), ("1020", "1021"), ("1020", "1022"), ("1030", "1022"), ("1107", "1108")]
check("C5c head of a split not paired above", sorted(pairs2) == want6, sorted(planted_fill_all(xp2)) == want6)

# T7 code vintage of the CPS month: 2010 -> 2002 codes, 2011 to 2019 -> 2010 codes, 2020 on -> 2018 codes
want7 = {2010: "2002", 2011: "2010", 2019: "2010", 2020: "2018", 2025: "2018"}
got7 = {y: panel.vintage(y) for y in want7}
planted7 = {y: ("2002" if y == 2010 else ("2010" if y <= 2020 else "2018")) for y in want7}
check("T7 code vintage by year", got7 == want7, planted7 == want7)

bad = [r for r in results if not (r[1] and r[2])]
print("ALL PASSED" if not bad else "FAILED: %s" % [r[0] for r in bad])
sys.exit(1 if bad else 0)
