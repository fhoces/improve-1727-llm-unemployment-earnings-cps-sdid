"""Step 1: LLM exposure by Census 2010 occupation code (the paper, section 2, "LLM Exposure").

Exposure of an occupation = share of its O*NET tasks that have any associated prompt in Handa et al. (2025)
(Anthropic Economic Index, release of 10 February 2025, file onet_task_mappings.csv).
Chain: O*NET-SOC 2010 code (the task file's taxonomy) -> SOC 2010 (first 7 characters) -> Census 2010 code
(Census Bureau 2010 occupation code list with its SOC codes, the list the paper's footnote 1 points to).
"""
import re
import pandas as pd


def census2010_list(xls):
    v = pd.read_excel(xls, sheet_name="2010OccCodeList", header=None, dtype=str).iloc[:, 1:4]
    v.columns = ["title", "census", "soc"]
    v = v.dropna(subset=["census", "soc"])
    v["census"] = v["census"].str.strip()
    v["soc"] = v["soc"].str.strip()
    v["title"] = v["title"].str.strip()
    v = v[v["census"].str.fullmatch(r"\d{4}")]
    v = v[~v["census"].str.startswith("98")]  # military codes: not in the CPS civilian files
    return v.reset_index(drop=True)


def _pattern(soc):
    """Census list SOC entry -> (regex, specificity). 'X' is any digit; trailing zeros mark a group."""
    s = soc.replace(" ", "")
    if "X" in s:
        body = s.replace("X", r"\d")
        return re.compile("^" + body + "$"), s.count("X")
    m = re.fullmatch(r"(\d\d-\d{4})", s)
    if not m:
        return None, None
    tail = len(s) - len(s.rstrip("0"))
    if tail == 0:
        return re.compile("^" + re.escape(s) + "$"), 0
    prefix = s[: len(s) - tail]
    return re.compile("^" + re.escape(prefix) + r"\d{%d}$" % tail), tail


def soc_to_census(soc_codes, clist):
    pats = [(r.census, *_pattern(r.soc)) for r in clist.itertuples()]
    out = {}
    for s in soc_codes:
        best = None
        for census, rx, spec in pats:
            if rx is not None and rx.match(s):
                if best is None or spec < best[1]:
                    best = (census, spec)
        out[s] = best[0] if best else None
    return out


def build(task_statements_csv, task_mappings_csv, census_xls, cfg):
    ts = pd.read_csv(task_statements_csv, dtype=str)
    tm = pd.read_csv(task_mappings_csv)
    if cfg["prompt_threshold"] == "any":
        used = set(tm.loc[tm["pct"] > 0, "task_name"].str.strip().str.lower())
    else:
        raise ValueError("unknown prompt_threshold")
    ts["soc2010"] = ts["O*NET-SOC Code"].str[:7]
    ts["key"] = ts["Task"].str.strip().str.lower()
    ts["has_prompt"] = ts["key"].isin(used)
    clist = census2010_list(census_xls)
    mp = soc_to_census(sorted(ts["soc2010"].unique()), clist)
    ts["census2010"] = ts["soc2010"].map(mp)
    unmatched_soc = sorted(s for s, c in mp.items() if c is None)
    t = ts.dropna(subset=["census2010"]).drop_duplicates(["census2010", "O*NET-SOC Code", "Task ID"])
    g = t.groupby("census2010").agg(n_tasks=("Task ID", "size"), n_with_prompt=("has_prompt", "sum")).reset_index()
    g["exposure"] = g["n_with_prompt"] / g["n_tasks"]
    g = g.merge(clist[["census", "title"]].rename(columns={"census": "census2010"}), on="census2010", how="left")
    diag = {
        "tasks_in_statements": len(ts),
        "task_texts_with_prompt_in_mappings": len(used),
        "task_texts_matched": int(ts.loc[ts["has_prompt"], "key"].nunique()),
        "soc2010_codes": len(mp),
        "soc2010_unmatched": unmatched_soc,
        "census_codes_with_exposure": len(g),
        "census_codes_in_list": len(clist),
    }
    return g.sort_values("census2010").reset_index(drop=True), diag
