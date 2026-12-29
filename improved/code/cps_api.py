"""Small helper for the Census Bureau API (CPS basic monthly).

The key is read at run time from ~/.config/census/key (or the file named by CENSUS_KEY_FILE).
It is never printed, logged or written: every message that could hold it goes through mask().
"""
import json, os, time, urllib.request, urllib.parse, urllib.error

BASE = "https://api.census.gov/data/{year}/cps/basic/{mon}"
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def _key():
    path = os.environ.get("CENSUS_KEY_FILE", os.path.expanduser("~/.config/census/key"))
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return f.read().strip() or None


def mask(text, key):
    return text.replace(key, "KEY") if key else text


def public_url(year, mon, params):
    """The request as it may be written in a file: the key is shown as key=KEY."""
    q = urllib.parse.urlencode(params, safe=",:*")
    return BASE.format(year=year, mon=mon) + "?" + q + "&key=KEY"


def get(year, mon, params, tries=4):
    """Return (header, rows, nbytes). params is a list of (name, value) pairs."""
    key = _key()
    q = urllib.parse.urlencode(list(params) + ([("key", key)] if key else []), safe=",:*")
    url = BASE.format(year=year, mon=mon) + "?" + q
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "census-project-script/1.0"})
            with urllib.request.urlopen(req, timeout=300) as r:
                raw = r.read()
            data = json.loads(raw)
            return data[0], data[1:], len(raw)
        except urllib.error.HTTPError as e:
            if e.code == 204:  # no rows
                return None, [], 0
            last = "HTTP %s" % e.code
        except Exception as e:  # network trouble: retry
            last = mask(repr(e), key)
        time.sleep(5 * (i + 1))
    raise RuntimeError(mask("request failed for %s %s: %s" % (year, mon, last), key))
