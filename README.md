# Improvement of "The Role of Human-Capital in Artificial Intelligence Adoption" (Brey and van der Marel)

Economics Letters 244 (2024) 111949, https://doi.org/10.1016/j.econlet.2024.111949.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the economy: a Python translation of the
authors' Stata script for Table 1, run on Eurostat's tables, and the step from the coefficients to the two shares the paper reports
(34.5 and 50.2 percent of the differences in AI adoption). Everything is in `improved/`. It holds none of the authors' materials and no
input data.

## Where to get the original materials

- **The paper**: https://doi.org/10.1016/j.econlet.2024.111949 (Economics Letters, Elsevier).
- **The authors' replication files**: "Replication files" beside this article on the research page of the author Björn Brey,
  https://sites.google.com/view/bjoernbrey/research (an archive with a Stata script, a readme, five Excel workbooks and the outputs).
- **The data**: the `Source` folder of that archive holds Eurostat's data browser exports of three public tables, with their extraction
  dates: ISOC_EB_AIN2 (artificial intelligence by NACE Rev. 2 activity, 2021; last update 5 January 2023), EDAT_LFS_9910 (employees by
  educational attainment and NACE Rev. 2 activity, 2012 and 2020; last update 27 September 2022) and INN_CIS12_EDUC (enterprises by
  percentage of employees with university education, 2020; last update 17 November 2022), and the authors' two crosswalks. Eurostat's
  current release of ISOC_EB_AIN2 no longer carries the 2021 indicator E_AI_PANY, so the exports in the archive are the copy to use.
  Checksums are in `improved/inputs/SOURCES.tsv`.

## Running

Python 3.11 with pandas, numpy and openpyxl. Put the five workbooks of the archive's `Source` folder in one folder. From `improved/`:

    python3 code/run_all.py <folder with the five workbooks>
    python3 code/run_all.py <folder> --authors-output <the archive's Output folder>   # adds the comparison with the authors' log and files
    python3 test/test_must_fail.py <folder>

Results go to `out/results.txt` and `out/checks.txt`.
