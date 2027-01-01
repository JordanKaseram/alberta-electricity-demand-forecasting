# Demand-only Ridge: 2023 development results

Fixed alpha=10; quarterly expanding refits and daily local-midnight origins. No tuning or 2024 demand used.

| Method | Common scored hours | MAE (MW) | RMSE (MW) | Bias (MW) |
|---|---:|---:|---:|---:|
| seasonal_baseline | 8,760 | 271.01 | 362.02 | 0.81 |
| ridge | 8,760 | 168.72 | 221.80 | -3.37 |

mae_mw reduction on common hours: **37.74%** (positive means improvement).

rmse_mw reduction on common hours: **38.73%** (positive means improvement).

| Quarter | Baseline MAE (MW) | Ridge MAE (MW) |
|---|---:|---:|
| 2023Q1 | 277.61 | 154.48 |
| 2023Q2 | 294.45 | 187.08 |
| 2023Q3 | 326.61 | 197.64 |
| 2023Q4 | 185.82 | 135.57 |

## Limits and next step

These are retrospective development results under an assumed two-hour publication delay, not final-test or operational performance. Historical revision vintages are unavailable.
No feature ablation has isolated the source of improvement. Some individual days can regress even when quarterly averages improve. Inspect the notebook's daily comparisons.
Inspect all slice counts in metrics_2023.csv, especially the single horizon-25 observation. Peak labels are retrospective and never model inputs.
Next: examine regressions and test reduced feature sets with chronological validation. Keep 2024 reserved until choices are frozen.
