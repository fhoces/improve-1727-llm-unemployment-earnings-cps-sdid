"""Compare our outputs with the numbers the paper prints (targets live here, never in code/).
Usage: python3 -I test/check_targets.py <out folder>   -> writes <out>/checks.txt
"""
import json, os, sys
import pandas as pd

out = sys.argv[1]
r = json.load(open(os.path.join(out, "results.json")))
TARGETS = {
    "Figure 6 weighted mean (main)": (89.34, r["sdid"]["weighted_mean"], "band"),
    "Figure 6 Boot SE (side)": (10.5, r["sdid"]["boot_se"], "band+round1"),
    "Table 2 naive DiD, earnings (side)": (95.653, r["twfe_table2"]["beta"], "band"),
    "Figure A1 median exposure (gate)": (0.125, r["exposure"]["median"], "band+round3"),
}
TABLE1 = {"Miscellaneous media and communication workers", "Computer programmers", "Writers and authors", "Web developers",
          "Software developers, applications and systems software", "Information security analysts"}
lines = []
for name, (t, ours, rule) in TARGETS.items():
    ok = abs(ours - t) <= 0.04 * abs(t) and (ours > 0) == (t > 0)
    if rule == "band+round1":
        ok = ok and round(ours, 1) == t
    if rule == "band+round3":
        ok = ok and round(ours, 3) == t
    lines.append("%s\tpaper %s\tours %.4f\t%+.1f%%\t%s" % (name, t, ours, 100 * (ours - t) / t, "PASSED" if ok else "FAILED"))
expo = pd.read_csv(os.path.join(out, "exposure_by_census2010.csv"), dtype={"census2010": str})
top6 = set(expo.sort_values(["exposure", "n_tasks"], ascending=[False, False]).head(6)["title"])
lines.append("Table 1 six most exposed (gate)\tpaper %s\tours %s\tshared %d of 6\t%s" % (
    sorted(TABLE1), sorted(top6), len(TABLE1 & top6), "PASSED" if top6 == TABLE1 else "FAILED"))
open(os.path.join(out, "checks.txt"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
