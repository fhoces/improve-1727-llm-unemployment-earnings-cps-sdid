# Improvement report: short-term effects of large language models on earnings

| | |
|---|---|
| Study | The (Short-Term) Effects of Large Language Models on Unemployment and Earnings |
| Authors | Danqing Chen, Carina Kane, Austin Kozlowski, Nadav Kunievsky and James A. Evans, 2025 |
| Version used | arXiv 2509.15510, version 1 (19 September 2025), https://arxiv.org/abs/2509.15510 |
| Census score before | 2 of 6: method described in detail (sources, exposure measure and estimator stated step by step); no code or data published by the authors |
| Census score after | 4 of 6: the chain runs from public raw files and the main number misses; mark "main number missed by 10 percent" |
| Date | 29 December 2026 |
| Done by | Claude Opus, under the census project's improvement protocol |
| Cost | 7.65 dollars at API list prices: 4.12 for the searches, the code and its checks and 3.53 for the second check and this repository |

## 1. Summary
The authors published no code and no data, so their estimate of the effect of language models on weekly earnings could not be run. This improvement rebuilds the whole chain from public raw files: the monthly Current Population Survey records from the Census Bureau, the public task data of the Anthropic Economic Index, the Census Bureau's occupation code lists and the consumer price index. It gives an average effect of 80.10 dollars a week (January 2010 dollars) against the 89.34 printed in Figure 6, a miss of 10 percent, so the new score is 4.

## 2. What the authors published
The paper only. Searched on 29 December 2026: the arXiv page (version 1 only, no code or data link), GitHub repository search (no result), DataCite by title (no result). The census project's earlier search (25 December 2026) found no deposit on arXiv, GitHub, Zenodo, Hugging Face, the authors' pages or the Knowledge Lab pages; OSF and Harvard Dataverse refused the script and openICPSR returned an error.

## 3. What was improved
Code of ours, written from the paper, that computes Figure 6 from raw public files (folder `code/`).
- Exposure (section 2 of the paper): for each Census 2010 occupation, the share of its O*NET tasks that have any associated prompt in the task data of Handa and others (2025). The exposure data come from Anthropic, the maker of the model that wrote this code.
- Earnings panel: weekly earnings of the outgoing rotation records of the CPS, January 2010 to August 2025, pulled month by month from the Census Bureau API, brought to Census 2010 occupation codes and to January 2010 dollars, averaged by occupation and month without weights.
- Estimate: one synthetic difference-in-differences estimate for each occupation above the median exposure, against the occupations at or below it that are observed in every month it is observed, then the average weighted by its number of records, with a bootstrap standard error (1,000 repetitions).
- Side check: the naive difference-in-differences of Table 2.

## 4. How it was checked
All choices left open by the paper were written down with their reasons before any number was computed.

| Check | Paper | Ours | Result |
|---|---|---|---|
| Figure 6, weighted mean (main) | 89.34 | 80.10 | miss (-10.3 percent) |
| Figure 6, bootstrap standard error | 10.5 | 16.86 | miss |
| Table 2, naive DiD on weekly earnings | 95.653 | 85.67 | miss (-10.4 percent) |
| Figure A1, median exposure | 0.125 | 0.1250 | match |
| Table 1, six most exposed occupations | six names | two of the six | miss |

The match rule: within 4 percent and the same sign. 237 of the 253 treated occupations in the survey received an estimate (the others lack a month before or after the release).
The first run read the Census crosswalk sheets wrongly: it dropped the rows where a code is listed once for several following rows. This left 5.5 percent of the records without an occupation (software developers from 2020 on, for example). It gave 70.36. The reading was corrected without changing any written choice, and gave 79.72. A second check by another agent, which first computed the number with its own code, found that the corrected reading still paired a code that heads a split with the code of the row above it. In 2010 this sent six older codes to a wrong 2010 code (computer scientists and systems analysts to financial specialists, for example), about 2 percent of the records of that year. With this fixed, again without changing a written choice, the result is 80.10. The second check's own code gave 80.11, with the same estimate for 224 of the 237 occupations; the other 13 differ by one donor, because that code left out three occupations of low exposure. The results of all runs are kept in the folder `log/`.
Tests on made-up numbers (folder `test/`) check the estimator, the price base, the median split, the weights, the code chains, the donor rule and the crosswalk reading. Each has a planted error that must fail, and all do. A further script checks the wiring on the output files: the weights of the average and the median split. A second run from a clean copy gave identical files.

Diagnostics after the result, which do not change the score:
- Top code. In April 2024 the CPS replaced the fixed top code of 2,884.61 dollars by higher values. The paper states the change and describes no correction, so the result uses the values as published. When the later values are capped at the earlier top code, the average effect is -18.05 dollars (standard error 4.61), and the Table 2 check is -35.02.
- Exposure release. With the Economic Index release of March 2025 (the newer model), the eight most exposed occupations include all six names of Table 1, but the median becomes 0.1145 instead of 0.125. The release of February 2025, used here, gives the printed median exactly.

## 5. What it does not do
It does not rebuild Figure 5 (unemployment), the event studies of Figures 3 and 4, the descriptive Figures 1 and 2, or the appendix variants (augmentation, automation, continuous exposure). It does not use IPUMS: the same CPS items come from the Census Bureau API, and the occupation codes of 2010 and of 2020 on are brought to 2010 codes with the Census Bureau's crosswalks, which may differ from the harmonized codes of IPUMS. It is not the authors' code, and it does not show why the number misses.

## 6. Choices the paper does not state
Fourteen choices are listed in `out/choices.tsv`, with the frozen note in `log/frozen.txt`. The ones that matter most:
- Release of the exposure data: February 2025, the release of the cited paper.
- Codes of other vintages: each 2002 or 2018 Census code takes the 2010 code it shares most rows with in the Census crosswalk.
- Price index: CPI-U, all items, not seasonally adjusted, January 2010 = 1 (release of 19 September 2025).
- Top code after April 2024: values as published.
- First treated month: December 2022, because ChatGPT was released on 30 November 2022, after the November survey week.
- Estimator: the R package synthdid with its defaults. Weights: number of records of each treated occupation. Bootstrap: resampling of the treated occupations' estimates.

## 7. How to get the data
All inputs are public and free. The repository holds no data.
- CPS basic monthly: Census Bureau API, one request a month, `https://api.census.gov/data/{year}/cps/basic/{month}?get=PTIO1OCD&PTERNWA=0:999999&key=KEY` (a free key from the Census Bureau). `code/fetch_cps.py` pulls all 188 months (about 30 MB).
- Anthropic Economic Index, release of 10 February 2025: Hugging Face dataset Anthropic/EconomicIndex, folder release_2025_02_10 (files onet_task_mappings.csv and onet_task_statements.csv).
- Census Bureau occupation code lists with crosswalks (2010 list with the 2002 to 2010 crosswalk; 2018 list with the 2010 to 2018 crosswalk): www2.census.gov, guidance on industry and occupation.
- CPI-U not seasonally adjusted (CPIAUCNS): ALFRED, vintage of 19 September 2025.
The paper's footnote links a Bureau of Labor Statistics page with the 2010 codes, which refuses scripts; the Census Bureau list holds the same codes.

## 8. How to run it
From the folder `improved/`. Python 3.11 with pandas, numpy, xlrd and openpyxl; R 4.4 with synthdid 0.0.9 and data.table.
1. Put the Census key in `~/.config/census/key`, then `python3 code/fetch_cps.py <inputs>/cps`.
2. `python3 code/run_all.py <inputs> <out>` (about 5 minutes on two cores).
3. `python3 test/run_tests.py`, `python3 test/check_targets.py <out>` and `python3 test/check_outputs.py <out>`.

## 9. Files
- `code/`: fetch_cps.py and cps_api.py (the pull), exposure.py, panel.py, sdid_by_unit.R, run_all.py, settings.json (each open choice with its place in the paper).
- `test/`: run_tests.py (made-up numbers, planted errors), check_targets.py (the printed numbers), check_outputs.py (the weights and the median split on the output files).
- `out/`: checks.txt, choices.tsv, diagnostics.txt, results.json, the estimate of each treated occupation (sdid_by_occupation.csv), the exposure of each occupation (exposure_by_census2010.csv) and the treated set (groups.csv).
- `inputs/SOURCES.tsv`: every input file with its address, date and sha256.
- `log/frozen.txt`: the note written before any result, with dated lines added after it; `log/tests.txt`: the output of the tests.

## Note of 29 December 2026: the 10 percent match rule

On 29 December 2026 the project lead changed the census project's match rule: a re-run number matches when it is within 10 percent of the printed number and in the same direction. The condition that it also round to the printed digits was dropped, and a printed bound is compared as the printed number. The rules for a match stated in this file are those in force when it was written (within 4 percent, and in some cases rounding to the printed digits). Under the new rule the level of this study, 4 of 6, does not change.
