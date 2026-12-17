# Analytical Package README


## Case

Construct a smoothed-value picks curve to help the Fairfield Aviators to determine whether to hold, trade down, or trade up in the upcoming NFL draft. 

## Files in this folder

- `data/raw/historical_draft_outcomes.csv` — NFL draft outcomes between 2000-2020 from footballreference.com - unmodified 
- `data/processed/case_9_analysis.xlsx` — main notebook, produces numbers and figures cited in the memo
- `case_9_decision_memo.pdf` — the memo submitted to the stakeholder
- `expected_av_curve.png` - logarithmic smoothed pick-value curve

## Assumptions and Methodology
- 15% discount on future draft picks, accounted for in sensitivity analysis. Future draft picks are less valuable than present draft picks, 15% is an estimation
that does not break even until 260%
- Only include players drafted in or before 2015 in analysis - generates a robust sample eliminating early career outliers
- Bullet above is explained in the "mature" career-value proxy
- Smoothed by assigning draft picks buckets, plotting the curve, and deriving the logarithmic regression. Accounts for picks made +/- 2 picks around a given draft slot.
-
## How to reproduce
- Load `historical_draft_outcomes.csv` into power query editor
- Filter career-value proxy to "mature"
- Create draft pick buckets, find average AV at each bucket midpoint
- Load as table, and plot pick_bucket_midpoint and average_av
- Take logarithmic regression from plot, find expected_AV for each draft position.
- Calculate AV surplus relative to picking at #15
- Calculate expected AV for each scenario with different future pick discounts
- Find discount value required to make "trade down" and "hold" have an even expected_AV

## Data sources
# The data is drawn from the `nflverse/nflverse-data`
- `draft\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\_picks`


## AI use

> AI used to interpret the AV surplus number
> AI used to help generate pick buckets


## Collaboration

> I completed this assignment on my own, and did not collaborate with any classmates.

