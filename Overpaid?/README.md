# Analytical Package README


## Case

Analyze a decision from a real NFL coaching staff by calculating expected winning percentage of each decision, make a recommendation.  

## Files in this folder

- `data/raw/nba_roster_identification` — provided by the instructor, unmodified
- `data/raw/nba_salaries_frozen` — provided by the instructor, unmodified
- `data/raw/2018_19_advanced_stats` — provides player stats used in analysis. From basketballreference.com
- `data/processed/case_6_analysis.xlsx` — main notebook, produces numbers and figures cited in the memo
- `case_6_decision_memo.pdf` — the memo submitted to the stakeholder

## How to reproduce

- Make names on all 3 sources uniform, remove accents, hyphens, etc.
- Join datasets with Basketball Reference unique player keys
- Remove players who were not paid directly by SAC, or players who have not played at least 75% of SAC's games
- Identify traded players and produce prorated "paid by SAC" salaries for all players
- calculate log of salaries paid by SAC
- calculate slope and intercept using ln_salary and vorp
- Use slop and intercept to calculate expected vorp and residuals
- Plot results

## Data sources

- `https://www.basketball-reference.com/leagues/NBA\\\\\\\_2019\\\\\\\_advanced.html`


## AI use

> AI used to determine contract rating tiers
> Also used to fully understand PER vs VORP


## Collaboration

> I completed this assignment on my own, and did not collaborate with any classmates.
