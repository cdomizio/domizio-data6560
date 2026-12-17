# Analytical Package README


## Case

Construct an updated 4th down decision chart for an NFL coaching staff, and analyze how it compares to their legacy chart. 

## Files in this folder

- `data/raw/`Week8_fourth_down_pbp.csv` — four seasons of NFL play-by-play (2022-2025) provided by nflverse/nflverse-data play-by-play releases (parquet files
on GitHub; converted to CSV for this course use). - unmodified
- `data/processed/case_8_analysis_EPA.xlsx` — main notebook, produces numbers and figures cited in the memo
- `case_8_decision_memo.pdf` — the memo submitted to the stakeholder

## How to reproduce
- remove instances where quarter time remaining < 120 seconds to exclude extreme scenarios
- remove instances where score differential is outside of a range of +/- 16
- EPA cap at -4 and 4 for punts, accounting for turnovers, touchdowns, and other extreme scenarios
- Football logic guardrails enables, cannot go for it within your own 40 yard line
- Eliminated turnovers from go-for-it scenarios to omit extreme EPA swings


## Data sources

- nflverse/nflverse-data play-by-play releases


## AI use

> AI used to help determine how to handle punt next plays in power query editor
> Also used to frame EPA/scenario analysis


## Collaboration

> I completed this assignment on my own, and did not collaborate with any classmates.
