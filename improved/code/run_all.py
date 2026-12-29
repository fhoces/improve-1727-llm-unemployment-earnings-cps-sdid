"""Run the whole chain for Figure 6 of arXiv 2509.15510.

Usage: python3 -I code/run_all.py <inputs folder> [<out folder>] [--topcode cap_2884.61]
<inputs> must hold: cps/cps_YYYY-MM.csv (from code/fetch_cps.py), aei/onet_task_mappings.csv, aei/onet_task_statements.csv,
xwalk/census2010occ.xls, xwalk/2018-occupation-code-list-and-crosswalk.xlsx, cpi/CPIAUCNS_vintage_2025-09-19.csv.
"""
import json, os, subprocess, sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import exposure, panel  # noqa: E402


def settings():
    s = json.load(open(os.path.join(HERE, "settings.json")))
    return {k: v["value"] for k, v in s.items()}


def need(path):
    if not os.path.exists(path):
        raise SystemExit("missing input: %s" % path)
    return path


def split_median(expo, rule):
    med = float(np.median(expo["exposure"]))
    if rule == "strictly_above_median":
        treated = (expo["exposure"] > med).astype(int)
    else:
        raise ValueError(rule)
    return med, treated


def weighted_mean(est, w):
    return float(np.sum(est * w) / np.sum(w))


def bootstrap_se(est, w, reps, seed):
    rng = np.random.default_rng(seed)
    n = len(est)
    vals = np.empty(reps)
    for r in range(reps):
        i = rng.integers(0, n, n)
        vals[r] = weighted_mean(est[i], w[i])
    return float(np.std(vals, ddof=1))


def twfe(p, treated_set, post0, tol=1e-10, maxit=5000):
    """OLS of y on W with occupation and month fixed effects, weights n, SE clustered by occupation (C14)."""
    d = p.copy()
    d["W"] = ((d["ym"] >= post0) & d["occ2010"].isin(treated_set)).astype(float)
    w = d["n"].to_numpy(float)
    oi = d["occ2010"].astype("category").cat.codes.to_numpy()
    ti = d["ym"].astype("category").cat.codes.to_numpy()

    def demean(x):
        x = x.copy()
        for _ in range(maxit):
            old = x.copy()
            for idx in (oi, ti):
                s = np.bincount(idx, w * x) / np.bincount(idx, w)
                x = x - s[idx]
            if np.max(np.abs(x - old)) < tol:
                break
        return x

    yt, xt = demean(d["y"].to_numpy(float)), demean(d["W"].to_numpy())
    beta = np.sum(w * xt * yt) / np.sum(w * xt * xt)
    e = yt - beta * xt
    G = len(np.unique(oi))
    N = len(d)
    K = 1 + G + len(np.unique(ti)) - 1
    sc = np.bincount(oi, w * xt * e)
    V = np.sum(sc ** 2) / np.sum(w * xt * xt) ** 2 * (G / (G - 1)) * ((N - 1) / (N - K))
    return float(beta), float(np.sqrt(V))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        raise SystemExit(__doc__)
    inp = args[0]
    out = args[1] if len(args) > 1 else os.path.join(os.path.dirname(HERE), "out")
    cfg = settings()
    if "--topcode" in sys.argv:
        cfg["topcode"] = sys.argv[sys.argv.index("--topcode") + 1]
    os.makedirs(out, exist_ok=True)

    # 1. exposure
    expo, ed = exposure.build(need(os.path.join(inp, "aei", "onet_task_statements.csv")),
                              need(os.path.join(inp, "aei", "onet_task_mappings.csv")),
                              need(os.path.join(inp, "xwalk", "census2010occ.xls")), cfg)
    med, expo["treated"] = split_median(expo, cfg["treated_rule"])
    expo.to_csv(os.path.join(out, "exposure_by_census2010.csv"), index=False)

    # 2. panel
    p, pd_ = panel.build(need(os.path.join(inp, "cps")), os.path.join(inp, "xwalk", "census2010occ.xls"),
                         need(os.path.join(inp, "xwalk", "2018-occupation-code-list-and-crosswalk.xlsx")),
                         need(os.path.join(inp, "cpi", "CPIAUCNS_vintage_2025-09-19.csv")), cfg)
    p = p[(p["ym"] >= cfg["first_month"]) & (p["ym"] <= cfg["last_month"])]
    p.to_csv(os.path.join(out, "panel_occ_month.csv"), index=False)
    groups = expo[["census2010", "treated"]].rename(columns={"census2010": "occ2010"})
    groups.to_csv(os.path.join(out, "groups.csv"), index=False)
    in_panel = set(p["occ2010"])

    # 3. SDiD per treated occupation (R)
    unit_csv = os.path.join(out, "sdid_by_occupation.csv")
    subprocess.run(["Rscript", os.path.join(HERE, "sdid_by_unit.R"), os.path.join(out, "panel_occ_month.csv"),
                    os.path.join(out, "groups.csv"), cfg["first_post_month"], unit_csv], check=True)
    u = pd.read_csv(unit_csv, dtype={"occ2010": str})
    ok = u.dropna(subset=["estimate"])
    est, w = ok["estimate"].to_numpy(float), ok["n_obs"].to_numpy(float)
    if cfg["unit_weights"] != "records_in_panel":
        raise ValueError(cfg["unit_weights"])
    att = weighted_mean(est, w)
    se = bootstrap_se(est, w, int(cfg["bootstrap_reps"]), int(cfg["bootstrap_seed"]))

    # side: naive DiD of Table 2
    b, bse = twfe(p, set(groups.loc[groups["treated"] == 1, "occ2010"]), cfg["first_post_month"])

    top = expo.sort_values(["exposure", "n_tasks"], ascending=[False, False]).head(10)
    res = {
        "settings": cfg,
        "exposure": {"median": med, "codes": len(expo), "treated": int(expo["treated"].sum()),
                     "share_zero": float((expo["exposure"] == 0).mean()), **{k: v for k, v in ed.items()}},
        "top10_exposure": top[["census2010", "title", "exposure", "n_tasks"]].values.tolist(),
        "panel": {**pd_, "cells": len(p), "codes_with_exposure_in_panel": len(in_panel & set(expo["census2010"]))},
        "sdid": {"treated_codes": int(expo["treated"].sum()), "treated_in_panel": len(u), "with_estimate": len(ok),
                 "weighted_mean": att, "boot_se": se, "unweighted_mean": float(est.mean()),
                 "median_unit_estimate": float(np.median(est)), "share_positive": float((est > 0).mean())},
        "twfe_table2": {"beta": b, "se_clustered": bse},
    }
    json.dump(res, open(os.path.join(out, "results.json"), "w"), indent=1, default=str)
    print(json.dumps({"weighted_mean": att, "boot_se": se, "median_exposure": med, "twfe": b,
                      "with_estimate": len(ok)}, indent=1))


if __name__ == "__main__":
    main()
