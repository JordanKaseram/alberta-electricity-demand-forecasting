# Demand-only model: features and forecasting rules

## What this experiment asks

Can a simple Ridge regression improve on copying the same local clock hour from the previous week? The first experiment uses demand and calendar information only. It predicts hourly AIL directly in MW, with a single model shared across all horizons. No weather, holiday library, advanced model or hyperparameter search is used.

`notebooks/03_demand_only_model.ipynb` explains and runs the experiment. Reusable code is in `src/alberta_demand/`. Predictions, metrics, fold audits and coefficients are regenerated under `reports/demand_only/`.

## Forecast origin and availability assumption

At 00:00 America/Edmonton, immediately after the preceding day ends, issue predictions for every hourly interval starting on the new local day. A normal day has 24 targets; spring has 23 and fall has 25. Horizon 1 predicts the first interval after the origin. Canonical interval starts are UTC; local time determines calendar features and previous-week matching.

**Assumption: an hourly observation becomes available two elapsed hours after its interval ends.** The feature cutoff is `origin − 2 hours`. An observation is eligible only if `interval_start + 1 hour <= cutoff`.

For an ordinary Tuesday 00:00 origin, the most recent usable interval is Monday 21:00–22:00. The 22:00–23:00 and 23:00–00:00 intervals are excluded. This two-hour delay is a conservative modelling assumption, not a verified AESO publication guarantee. The extract also lacks historical revision vintages; results remain retrospective.

Training labels obey the same availability rule at each quarterly refit. Daily validation features may use earlier validation-period observations as they become available; the fitted model and preprocessing stay fixed until the next quarter. That reflects sequential forecasting, and does not use future outcomes.

## Features passed to Ridge

| Feature | Meaning and construction | Why include it? | Availability |
|------------------|------------------|------------------|------------------|
| `hour` | Target interval's local clock hour, 0–23; encoded as categories | Allows different average demand levels overnight, during business hours and in the evening | Known at origin from the calendar |
| `day_of_week` | Target local weekday; Monday=0 through Sunday=6; categorical | Allows weekly differences such as business-day versus weekend activity | Known at origin |
| `month` | Target local month, 1–12; categorical | Allows broad seasonal differences without assuming month 12 is numerically twelve times month 1 | Known at origin |
| `is_weekend` | 1 for Saturday/Sunday, 0 otherwise; numeric | Adds a shared weekend contrast under Ridge regularization. It overlaps with weekday categories and is not independent information | Known at origin |
| `previous_week_mw` | AIL at the same local clock hour seven calendar dates earlier | Gives the model the seasonal baseline itself as a starting signal; Ridge learns how strongly to weight it | Source interval must end by the cutoff |
| `recent_mean_24h_mw` | Mean over the 24 consecutive UTC hourly intervals ending at the cutoff | Describes the latest available demand level, which may differ from last week | Entire window ends at cutoff |
| `recent_mean_168h_mw` | Mean over the 168 consecutive UTC hourly intervals ending at the cutoff | Describes the recent weekly demand level and provides a slower-moving context | Entire window ends at cutoff |

These are seven raw input columns. One-hot encoding expands calendar columns into binary indicators. Numerical inputs are standardized using means and standard deviations fitted on that fold's training rows only. The model does not receive actual target demand, peak labels, forecast errors, target-date demand aggregates or weather observations.

### What the rolling means do and do not represent

The windows cover **elapsed hours**, not whole local calendar days. Their lengths stay 24 and 168 even on DST transition days. Both summaries are constant across every target hour within a daily forecast, because all predictions share one origin. They are calculated from a regular UTC grid and require every value in the window; a missing value produces a missing feature. There is no interpolation or mean over a shortened window.

No target-relative 24-hour demand lag is used. Such a lag can extend beyond the information available at the origin on a 25-hour target day. Using origin-anchored summaries avoids that problem.

### Previous-week matching and DST

Subtract seven dates from the target's local clock timestamp, then localize the result:

- For an ambiguous fall source hour, select its first occurrence (daylight time).
- For a nonexistent spring source hour, shift forward to 03:00.
- Both repeated fall target 01:00 intervals can use the same source observation.

This exactly matches the baseline policy in notebooks 01 and 02. It is not always equivalent to shifting 168 elapsed hours. Both repeated target hours also share calendar features and daily summaries, so this first model makes the same prediction for them; no fold-specific or UTC-offset feature has been added.

## Missing data and warm-up

No demand is silently filled or removed from the source. A row with missing model inputs is excluded from model training; a validation row with missing inputs receives no Ridge prediction. The seasonal baseline can still exist for that row. Coverage is reported independently, and accuracy comparisons use the intersection of valid outcomes and predictions from both methods. Empty slices retain missing scores rather than fabricated zeros.

Only 2021–2023 demand is loaded for the study. Early January 2021 does not have enough preceding history for every feature, so incomplete warm-up rows are excluded from fitting. A missing actual target value excludes a row from scoring, but not from producing a forecast if its predictors are complete.

## Validation and preprocessing

Ridge uses fixed `alpha=10.0`, chosen as an initial setting before running the experiment. Larger alpha penalizes large coefficients more strongly. This is not a tuned optimum. All one-hot encoding and numerical scaling live inside a scikit-learn Pipeline fitted afresh at each fold:

| Refit origin (local) | Expanding training starts | Latest eligible training interval end (local) | Daily validation origins |
|------------------|------------------|------------------|------------------|
| 2023-01-01 00:00 | 2021-01-01, subject to warm-up | 2022-12-31 22:00 | Jan 1–Mar 31 |
| 2023-04-01 00:00 | 2021-01-01, subject to warm-up | 2023-03-31 22:00 | Apr 1–Jun 30 |
| 2023-07-01 00:00 | 2021-01-01, subject to warm-up | 2023-06-30 22:00 | Jul 1–Sep 30 |
| 2023-10-01 00:00 | 2021-01-01, subject to warm-up | 2023-09-30 22:00 | Oct 1–Dec 31 |

Actual timestamp cutoffs and row counts are saved in `protocol.json`. No random split or within-validation preprocessing fit is performed. If alpha is tuned later, use chronological splits entirely inside the training period; the current 2023 results are development evidence, not a final test.

## Scoring labels and audit fields are not model features

- `actual_mw` is the outcome, used for training when available and for retrospective scoring.
- `peak` labels actual demand \>= the full 2021–2022 90th percentile. This preserves the original baseline's retrospective peak definition. It does not influence predictions or feature construction; it is not an availability claim about the last two training hours.
- `season`, `day_type`, `fold` and `horizon` organize evaluation. Season is DJF/MAM/JJA/SON; horizon is interval position, not necessarily local hour + 1.
- `origin_utc`, `available_through_utc` and `source_utc` make temporal alignment auditable.

Report MAE and RMSE in MW, plus signed bias (prediction minus actual), overall and by fold, horizon, season, peak demand, day type and local hour. The same valid hours are used for both models in every comparison. Horizon 25 has only one 2023 target and cannot support a general performance claim.

## Interpreting the model

Ridge learns an intercept plus a weighted sum of encoded inputs. It can adjust the baseline using recent demand and calendar differences, but this first model has no explicit feature interactions. Its coefficients describe associations, not causes. Numeric coefficients are per one training standard deviation; calendar coefficients are offsets under the full-category encoding and penalty, and should not be treated as independent causal effects. Coefficients can be unstable when inputs are correlated, especially the previous-week and recent-mean features.

2024 is filtered out before feature creation, statistics, fitting and scoring. Keep it reserved until model choices are frozen. Weather and holidays remain later experiments; do not attribute gains to features that have not been tested.