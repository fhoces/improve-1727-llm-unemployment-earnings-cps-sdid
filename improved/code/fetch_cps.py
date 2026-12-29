"""Pull the CPS basic monthly earnings records needed, one month at a time, from the Census Bureau API.

Only two variables and only the rows with a weekly earnings value (the outgoing rotation records):
  get=PTIO1OCD & PTERNWA=0:999999
PTERNWA is defined only for the outgoing rotation groups (months in sample 4 and 8); -0.01 and -1 mean no value.
Usage: python3 fetch_cps.py <out folder> [first YYYY-MM] [last YYYY-MM]
Each month goes to <out>/cps_YYYY-MM.csv; a month already saved is not fetched again.
The request written to <out>/requests.tsv shows the key as key=KEY.
"""
import csv, hashlib, os, sys, time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cps_api

PARAMS = [("get", "PTIO1OCD"), ("PTERNWA", "0:999999")]


def months(first, last):
    y, m = map(int, first.split("-"))
    ly, lm = map(int, last.split("-"))
    while (y, m) <= (ly, lm):
        yield y, m
        m += 1
        if m == 13:
            y, m = y + 1, 1


def one(out, y, m):
    path = os.path.join(out, "cps_%04d-%02d.csv" % (y, m))
    if os.path.exists(path):
        return y, m, None, None
    t = time.time()
    h, rows, nbytes = cps_api.get(y, cps_api.MONTHS[m - 1], PARAMS)
    io = h.index("PTIO1OCD")
    ie = h.index("PTERNWA")
    tmp = path + ".part"
    with open(tmp, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["occ_code", "earnweek"])
        for r in rows:
            w.writerow([r[io], r[ie]])
    os.replace(tmp, path)
    return y, m, len(rows), (nbytes, round(time.time() - t))


def main():
    out = sys.argv[1]
    first = sys.argv[2] if len(sys.argv) > 2 else "2010-01"
    last = sys.argv[3] if len(sys.argv) > 3 else "2025-08"
    os.makedirs(out, exist_ok=True)
    todo = list(months(first, last))
    with ThreadPoolExecutor(max_workers=2) as ex:
        for y, m, n, info in ex.map(lambda ym: one(out, *ym), todo):
            if n is not None:
                print("%04d-%02d rows=%d bytes=%d seconds=%d" % (y, m, n, info[0], info[1]), flush=True)
    with open(os.path.join(out, "requests.tsv"), "w") as f:
        f.write("file\trequest\tsha256\n")
        for y, m in todo:
            p = os.path.join(out, "cps_%04d-%02d.csv" % (y, m))
            h = hashlib.sha256(open(p, "rb").read()).hexdigest()
            f.write("%s\t%s\t%s\n" % (os.path.basename(p), cps_api.public_url(y, cps_api.MONTHS[m - 1], PARAMS), h))


if __name__ == "__main__":
    main()
