# Human capital and AI adoption in Europe (Brey and van der Marel, 2024): Table 1 and the two shares in Python

The report is [../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

- `code/brey.py`: the data steps of the authors' script (firm, education and AI tables from Eurostat's export tabs, crosswalks from the
  authors' files) and the six regressions of Table 1, with the shares.
- `code/run_all.py`: runs everything and writes `out/results.txt`, `out/checks.txt` and `out/analysis_cells.csv` (not kept here).
- `code/compare_authors.py`: optional comparison with the authors' log and intermediate files.
- `test/targets.tsv`: the printed values of the paper, with their place. `test/test_must_fail.py`: wrong variants that must fail.
- `log/frozen.txt`: the choices fixed before the first run. `out/choices.tsv`: every choice with its place in the paper.
