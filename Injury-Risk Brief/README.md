# Analytical Package README


## Case

Assess durability risk for Marcus Steele

## Files in this folder

- `data/raw/pitcher_comparable_seasons.csv` — unmodified, provided by course
- `data/raw/subject_pitcher_history.csv` — unmodified, provided by course
- `case_11_analysis.xlsx` — main workbook, produces final numbers used in decision memo
- `case_11_decision_memo.pdf` - final decision memo

## How to reproduce
- Import data into Excel using Power Query. Remove comment rows, promote headers, assign data types
- Create binary column indicating whether a pitcher recorded at least 150 IP and 25 GS in the following MLB season
- Define 2 cohorts using age range and current season IP
- Perform sensitivity analysis using next season IP thresholds of 120, 150 and 180
- Compare cohort availability rates, evaluate sensitivity to workload thresholds, and acknowledge survivorship bias and limitations in identifying injury causes.
- Reconcile cohort counts and availability calculations against the Power Query data, confirming sample sizes of 357 and 246 and primary availability rates of 70.3% and 74.8%.

## AI use

> Microsoft Copilot assisted with cohort definitions, Power Query formulas, Excel calculations, and interpretation. Results were checked against the supplied datasets using Excel.


## Collaboration

> I completed this assignment on my own, and did not collaborate with any classmates.

