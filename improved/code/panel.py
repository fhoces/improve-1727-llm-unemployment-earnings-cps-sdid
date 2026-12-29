"""Step 2: occupation-by-month panel of mean real weekly earnings from the CPS outgoing rotation records.

CPS occupation codes are brought to Census 2010 codes (frozen choice C5) and earnings to January 2010 dollars (C7, C8).
"""
import glob, os
from collections import Counter
import pandas as pd


def _sheet_pairs(xls_path, sheet, old_col, new_col, header_row=3):
    d = pd.read_excel(xls_path, sheet_name=sheet, header=None, dtype=str)
    d.columns = [str(c).strip() for c in d.iloc[header_row]]
    d = d.iloc[header_row + 1:][[old_col, new_col]].apply(lambda s: s.str.strip())
    # The sheets list a code once and leave its cell blank on the rows that follow for the same code
    # (one 2010 code split into several 2018 codes, and the reverse). A blank cell on a row whose other
    # side holds a code means the code above. Rows with no code on either side are titles only.
    # A row with an old code and no new code that is followed by rows with a new code and no old code is the
    # head of a split: its new codes are on those rows, so it is not paired with the new code above
    # (second check, 29 December 2026: the earlier reader paired 2002 code 1000 with 2010 code 0950).
    def ok(x):
        return isinstance(x, str) and len(x) == 4 and x.isdigit()

    rows = [(o, n) for o, n in d.itertuples(index=False, name=None) if ok(o) or ok(n)]
    pairs, last_old, last_new = [], None, None
    for i, (o, n) in enumerate(rows):
        o_ok, n_ok = ok(o), ok(n)
        if o_ok and not n_ok and i + 1 < len(rows) and not ok(rows[i + 1][0]) and ok(rows[i + 1][1]):
            last_old, last_new = o, None  # head of a split
            continue
        o = o if o_ok else last_old
        n = n if n_ok else last_new
        if o is not None and n is not None:
            pairs.append((o, n))
        last_old, last_new = o, n
    return pairs


def one_to_one(pairs, from_is_first=True):
    """pairs: (a, b) rows. Map each 'from' code to the 'to' code it shares most rows with; ties to the lowest code."""
    cnt = {}
    for a, b in pairs:
        f, t = (a, b) if from_is_first else (b, a)
        cnt.setdefault(f, Counter())[t] += 1
    out = {}
    for f, c in cnt.items():
        top = max(c.values())
        out[f] = min(t for t, n in c.items() if n == top)
    return out


def code_maps(census2010_xls, census2018_xlsx):
    p0210 = _sheet_pairs(census2010_xls, "2002to2010xwalk", "2002 Census code", "2010 Census Code")
    p1018 = _sheet_pairs(census2018_xlsx, "2010 to 2018 Crosswalk ", "2010 Census Code", "2018 Census Code")
    map02 = one_to_one(p0210, from_is_first=True)      # 2002 code -> 2010 code
    map18 = one_to_one(p1018, from_is_first=False)     # 2018 code -> 2010 code
    return map02, map18


def vintage(year):
    return "2002" if year == 2010 else ("2010" if year <= 2019 else "2018")


def cpi_factors(cpi_csv, base="2010-01"):
    c = pd.read_csv(cpi_csv)
    c.columns = ["date", "cpi"]
    c["ym"] = c["date"].str[:7]
    c["cpi"] = pd.to_numeric(c["cpi"], errors="coerce")
    b = float(c.loc[c["ym"] == base, "cpi"].iloc[0])
    return dict(zip(c["ym"], b / c["cpi"]))  # multiply nominal by this to get base-month dollars


def build(cps_dir, census2010_xls, census2018_xlsx, cpi_csv, cfg):
    map02, map18 = code_maps(census2010_xls, census2018_xlsx)
    fac = cpi_factors(cpi_csv, cfg["price_base"])
    files = sorted(glob.glob(os.path.join(cps_dir, "cps_*.csv")))
    if len(files) == 0:
        raise SystemExit("no CPS month files in %s (run code/fetch_cps.py first)" % cps_dir)
    cells, diag = [], {"records": 0, "dropped_no_code_map": 0, "dropped_codes": Counter(), "months": 0}
    for f in files:
        ym = os.path.basename(f)[4:11]
        y = int(ym[:4])
        d = pd.read_csv(f, dtype={"occ_code": str})
        d["occ_code"] = d["occ_code"].str.zfill(4)
        d = d[d["earnweek"] >= 0]
        if cfg["topcode"] == "cap_2884.61":  # diagnostic only (C8)
            d["earnweek"] = d["earnweek"].clip(upper=2884.61)
        v = vintage(y)
        if v == "2010":
            d["occ2010"] = d["occ_code"]
        else:
            m = map02 if v == "2002" else map18
            d["occ2010"] = d["occ_code"].map(m)
        bad = d["occ2010"].isna()
        diag["dropped_no_code_map"] += int(bad.sum())
        diag["dropped_codes"].update(d.loc[bad, "occ_code"].tolist())
        d = d[~bad]
        d["real"] = d["earnweek"] * fac[ym]
        g = d.groupby("occ2010")["real"].agg(["mean", "size"]).reset_index()
        g["ym"] = ym
        cells.append(g)
        diag["records"] += len(d)
        diag["months"] += 1
    p = pd.concat(cells, ignore_index=True).rename(columns={"mean": "y", "size": "n"})
    diag["dropped_codes"] = dict(diag["dropped_codes"].most_common(15))
    diag["occupations"] = int(p["occ2010"].nunique())
    return p[["occ2010", "ym", "y", "n"]], diag
