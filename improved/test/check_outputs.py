"""Checks of the wiring on the output files of one run (no printed target here): the weighted mean uses the
records of each treated occupation over its panel, and the treated set is the codes strictly above the median.
Usage: python3 -I test/check_outputs.py <out folder>   (exit 1 on a failure)
"""
import json, os, sys
import numpy as np
import pandas as pd

out = sys.argv[1]
r = json.load(open(os.path.join(out, "results.json")))
u = pd.read_csv(os.path.join(out, "sdid_by_occupation.csv"), dtype={"occ2010": str})
p = pd.read_csv(os.path.join(out, "panel_occ_month.csv"), dtype={"occ2010": str, "ym": str})
e = pd.read_csv(os.path.join(out, "exposure_by_census2010.csv"), dtype={"census2010": str})
fails = []
n_by_occ = p.groupby("occ2010")["n"].sum()
if not (u.set_index("occ2010")["n_obs"] == n_by_occ.reindex(u["occ2010"]).values).all():
    fails.append("n_obs is not the records of the occupation over its panel months")
ok = u.dropna(subset=["estimate"])
wm = float(np.sum(ok["estimate"] * ok["n_obs"]) / ok["n_obs"].sum())
if abs(wm - r["sdid"]["weighted_mean"]) > 1e-9:
    fails.append("weighted mean %.6f is not the records-weighted mean of the unit estimates %.6f" % (r["sdid"]["weighted_mean"], wm))
med = float(np.median(e["exposure"]))
if not ((e["exposure"] > med).astype(int) == e["treated"]).all() or abs(med - r["exposure"]["median"]) > 1e-12:
    fails.append("treated set is not the codes strictly above the median")
if set(u["occ2010"]) != set(e.loc[e["treated"] == 1, "census2010"]) & set(p["occ2010"]):
    fails.append("SDiD units are not the treated codes found in the panel")
print("OUTPUT CHECKS PASSED" if not fails else "OUTPUT CHECKS FAILED: " + "; ".join(fails))
sys.exit(1 if fails else 0)
