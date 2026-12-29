# Improvement of "The (Short-Term) Effects of Large Language Models on Unemployment and Earnings" (Chen, Kane, Kozlowski, Kunievsky and Evans)

arXiv 2509.15510, version 1, September 2025.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python and R code, written
from the paper by the census project, that computes the paper's main estimate (Figure 6, the average effect of exposure to language models
on weekly earnings, by synthetic difference-in-differences) from public raw files, with tests and checks against the printed numbers.
Everything is in `improved/`. It holds none of the authors' materials and no input data. The exposure data come from Anthropic, the maker
of the model that wrote this code.

## Where to get the original materials

- **The paper**: https://arxiv.org/abs/2509.15510. The authors published no code and no data for it. Section 2 of the report lists the
  places searched.
- **CPS basic monthly records** (public, Census Bureau API, a free key from the Census Bureau): one request a month, January 2010 to
  August 2025, `https://api.census.gov/data/{year}/cps/basic/{month}?get=PTIO1OCD&PTERNWA=0:999999&key=KEY`. The paper uses the same
  survey through IPUMS.
- **Anthropic Economic Index, release of 10 February 2025** (public, Hugging Face dataset Anthropic/EconomicIndex, commit f2c8dc76):
  https://huggingface.co/datasets/Anthropic/EconomicIndex/tree/main/release_2025_02_10, files `onet_task_mappings.csv` and
  `onet_task_statements.csv`.
- **Census Bureau occupation code lists and crosswalks** (public):
  https://www2.census.gov/programs-surveys/demo/guidance/industry-occupation/2010-occ-codes-with-crosswalk-from-2002-2011.xls and
  https://www2.census.gov/programs-surveys/demo/guidance/industry-occupation/2018-occupation-code-list-and-crosswalk.xlsx.
- **CPI-U, all items, not seasonally adjusted** (public, ALFRED, vintage of 19 September 2025):
  https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=CPIAUCNS&vintage_date=2025-09-19.

Every input file with its address, date and sha256 is in `improved/inputs/SOURCES.tsv`.

## Running

Python 3.11 with pandas, numpy, xlrd and openpyxl; R 4.4 with synthdid 0.0.9 and data.table. From `improved/`, with the inputs laid out
as in `inputs/SOURCES.tsv` (folders `cps/`, `aei/`, `xwalk/`, `cpi/` under one inputs folder):

    python3 code/fetch_cps.py <inputs>/cps          # the CPS pull, key read from ~/.config/census/key
    python3 code/run_all.py <inputs> <out>          # the whole chain, about 3 minutes on two cores
    python3 test/run_tests.py                       # made-up numbers, each with a planted error that must fail
    python3 test/check_targets.py <out>             # the printed numbers
    python3 test/check_outputs.py <out>             # the weights and the median split on the output files
