# Improvement report: human capital and AI adoption in Europe, re-run in Python from Eurostat's tables

| | |
|---|---|
| Study | The Role of Human-Capital in Artificial Intelligence Adoption |
| Authors | Björn Brey and Erik van der Marel, 2024 |
| Version used | Published version, Economics Letters 244 (2024) 111949, https://doi.org/10.1016/j.econlet.2024.111949 |
| Census score before | 4 of 7: licensed software. The authors' data and code are public on the page of the author Björn Brey, and the code is written for Stata, which is paid software |
| Census score after | 7 of 7: the chain runs in free software from Eurostat's published tables, and both shares fall within 4 percent of the printed values; marks "34.41 and 50.12 against 34.5 and 50.2: inside the band, not equal at the printed digit" and "Eurostat values from the agency's exports in the authors' archive" |
| Date | 26 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 5.81 dollars at API list prices: 3.02 for the searches, the code and its checks and 2.79 for the second check and this repository |

## 1. Summary
The authors published their data and a Stata script, but Stata is paid software, and the last step from the regression coefficients to the shares of 34.5 and 50.2 percent is in the text only. This repository translates the script into Python, reads the values from Eurostat's own export tabs in the authors' workbooks, and writes the last step from the text. It gives 34.41 percent (paper 34.5) and 50.12 percent (paper 50.2), and it reproduces every cell of the authors' Table 1 and their own log.

## 2. What the authors published
- The article states that data are available on request.
- The author Björn Brey's research page links "Replication files" beside this article: an archive with one Stata script, a readme, five Excel workbooks (three Eurostat data exports and two crosswalks) and the outputs (intermediate data files, tables, figures and a log). Downloaded on 24 December 2026.
- Searched on 24 December 2026 (census intake): the publisher's page (no supplement), the IDEAS/RePEc record, GitHub (three queries), Zenodo (two), Hugging Face (one), and three web searches: nothing more. OSF and Harvard Dataverse refused the script; openICPSR returned a server error.
- Searched again on 26 December 2026: GitHub (two queries) and the DataCite index: nothing.

## 3. What was improved
A Python translation of the part of the authors' script that builds Table 1 (folder `improved/code`). It reads the three Eurostat tables from the "Sheet 1" tab of each workbook. That tab is Eurostat's data browser export, with its dataset code, update date and extraction date. The authors' own reshaped tabs are not used for values. The industry and country crosswalks are read from the authors' files.

The script then estimates the six columns of Table 1. It drops singleton groups as the authors' estimator does (none are found) and uses the same robust errors. It also stores the generated variables in single precision, as Stata does.

The step from the coefficients to the shares is written from Section 3.2 of the paper: the coefficient times the mean of the human-capital measure, divided by the mean of AI adoption, over the cells of the regression. The paper gives the example 0.084 × 26.7 / 6.5 = 34.5 percent. This step is in no script of the authors.

## 4. How it was checked
- Main numbers: 34.41 percent against 34.5, and 50.12 percent against 50.2. Both are within 4 percent. Five wrong variants (the coefficients of columns 1, 3, 4 and 6, and the 50.2 share with the AI mean of the larger sample) all fall outside the bands, so the band alone decides the match.
- Gates: 267 and 88 cells as printed; coefficients 0.0836 (0.0421) and 0.1237 (0.0620), which round to the printed 0.084 (0.042) and 0.124 (0.062); means 26.68 and 6.48 percent, which round to the printed 26.7 and 6.5.
- Every other cell of Table 1 rounds to the printed value except one. For firms with more than 10 percent university staff (column 6), the result is -0.0735 against -0.074 printed. The authors' own log prints -0.0734788, the same as ours. Their table file prints it as -0.0735, and the table in their log as -0.073. The printed -0.074 looks like -0.0735 rounded a second time.
- The authors' log: the four means and all six regressions (coefficients, errors, number of cells, R-squared) agree with ours to every digit printed.
- The authors' intermediate files: the firm table (101 cells) and the education table (370 cells) agree cell by cell, with no difference.
- Eurostat's export tab and the authors' reshaped tab hold the same AI values in all 324 cells.
- Single against double precision: the two shares differ by less than 0.000005.
- Wrong variants that must fail, and do: the coefficient without fixed effects (76.4 percent); AI values shuffled across cells; education of 2020 in place of 2012 (29.8 percent); only the class "75 percent or over" counted as "more than half"; and a target moved by 10 percent. One planned test did not fail: leaving out the authors' filling of missing education values with zero does not change Table 1, because none of the 267 cells uses a filled value.
- A run from a clean copy gave identical outputs.
- A second check by a new agent (26 December 2026) computed the two shares again with its own code from the same tables and got 34.41 and 50.12. It ran this repository from a clean copy (same outputs) and planted an error that the checks caught.
- The shares alone are a weak check: multiplying the human-capital measure or AI adoption by a constant leaves them unchanged. The coefficients and means of Table 1, checked above, carry that part.
- One more reading of "explains", the coefficient times the standard deviation of the measure over mean AI adoption, gives 51.2 percent for column 5, inside its band. The same reading gives 25.5 percent for column 2, outside its band, and the paper names the means, so it is not the paper's measure.

## 5. What it does not do
- It does not rebuild Table 2, the Annex tables or the figures.
- The Eurostat tables are the exports in the authors' archive (2022 and 2023 releases). Eurostat's current release no longer carries the 2021 indicator used for AI adoption under the same code, so the values could not be compared with a fresh download.
- The industry crosswalks are the authors' choices. They are not checked against an official correspondence.
- The shares are the authors' back-of-the-envelope reading of the coefficients. Other readings give smaller numbers: the share of the variance of AI adoption that the human-capital term accounts for is 5.6 percent (column 2) and 30.8 percent (column 5). These are diagnostics, not the paper's measure.

## 6. Choices the paper does not state
All choices, with their place in the paper, are in `improved/out/choices.tsv`. The ones that matter:
- The shares use unrounded coefficients and means. The printed 34.5 comes from the rounded inputs (0.084 × 26.7 / 6.5). The printed 50.2 fits the rounded coefficient 0.124 with unrounded means (50.24). With unrounded inputs throughout, the shares are 34.41 and 50.12.
- For the 50.2 share, the mean of AI adoption is taken over the 88 cells of column 5 (7.02 percent), not the 6.5 percent of the larger sample. With 6.5 percent the share would be 54.3.
- Missing values, the dropping of the EU aggregate, and the crosswalks follow the authors' script.

## 7. How to get the data
The repository holds no data. Download the replication archive from the author Björn Brey's research page (https://sites.google.com/view/bjoernbrey/research, "Replication files" beside this article). Put the five workbooks of its `Source` folder in one folder. These are the Eurostat exports of ISOC_EB_AIN2 (AI use by industry, 2021), EDAT_LFS_9910 (employees by education and industry, 2012 and 2020) and INN_CIS12_EDUC (enterprises by share of university-educated staff, 2020), and the authors' two crosswalks. `improved/inputs/SOURCES.tsv` lists each file with its checksum.

## 8. How to run it
Python 3.11 with pandas 2.2, numpy 1.26 and openpyxl 3.1. No Stata. From the folder `improved/`:
```
python3 code/run_all.py <folder with the five workbooks>
python3 code/run_all.py <folder> --authors-output <the archive's Output folder>   # adds the comparison with the authors' log and files
python3 test/test_must_fail.py <folder>
```
Results go to `out/results.txt` and `out/checks.txt`. The run also writes `out/analysis_cells.csv`, the table of country and industry cells; it repeats Eurostat's values and is not kept in this repository.

## 9. Files
- `improved/code/brey.py`: the translation (data steps and regressions).
- `improved/code/run_all.py`: runs everything, writes results and checks.
- `improved/code/compare_authors.py`: compares with the authors' log and intermediate files (optional).
- `improved/test/targets.tsv`: the printed values of the paper, with their place.
- `improved/test/test_must_fail.py`: the wrong variants.
- `improved/log/frozen.txt`: the choices fixed before the first run.
- `improved/out/`: results, checks and choices.
- `improved/inputs/SOURCES.tsv`: the five workbooks with their checksums (the workbooks themselves are not here).
