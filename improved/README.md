# Code written from the paper for Figure 6 of arXiv 2509.15510

The report, with the results, the checks and every choice: [../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

- `code/`: the pull of the CPS records (`fetch_cps.py`, `cps_api.py`), the exposure by Census 2010 occupation (`exposure.py`), the
  occupation by month panel of real weekly earnings (`panel.py`), one synthetic difference-in-differences estimate per treated occupation
  (`sdid_by_unit.R`), and the whole chain with the weighted average, its bootstrap and the naive difference-in-differences (`run_all.py`).
  Each open choice is in `settings.json` with its place in the paper.
- `test/`: tests on made-up numbers, the checks against the printed numbers and the checks on the output files.
- `out/`: our results (estimates by occupation, the exposure of each occupation, the checks, the choices, the diagnostics).
- `log/`: the note written before any result (`frozen.txt`), the output of the tests, and the results of the earlier runs and of the
  top-code diagnostic.
