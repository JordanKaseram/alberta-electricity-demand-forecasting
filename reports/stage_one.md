# Stage-one findings

Generated from the verified AESO extract on 2026-12-23. These are development results, not a final test or a machine learning improvement claim.

## Data

The downloaded source contains 48,935 rows and 236 columns. UTC interval starts span 2020-01-01 07:00 through 2025-08-01 05:00, corresponding to local 2020-01-01 00:00 through 2025-07-31 23:00. The requested years are available. Every supplied local timestamp agrees with UTC converted to America/Edmonton.

The 2021–2023 development table contains 26,280 hourly observations with no missing AIL, duplicate UTC timestamps, missing hours, or off-grid intervals. No values trigger the deliberately broad nonpositive/>20,000 MW screen. This does not prove all observations are error-free. Each year has one 23-hour spring day and one 25-hour fall day; repeated local hours are distinct UTC intervals. See `data_quality.json` for dates, all source columns/types, development missingness per source column, and SHA-256 provenance.

2024 values are excluded from development summaries, plots, peak thresholds and evaluation. Only source schema, coverage and timestamp agreement are inspected across the whole extract. Raw data are unchanged and excluded from Git.

## 2023 previous-local-week baseline

365 daily rolling origins; all 8,760 target hours scored. No parameters fitted.

| Slice | Hours | MAE (MW) | RMSE (MW) |
|---|---:|---:|---:|
| Overall | 8,760 | 271.01 | 362.02 |
| Winter | 2,160 | 251.25 | 327.81 |
| Spring | 2,207 | 240.33 | 307.43 |
| Summer | 2,208 | 382.64 | 485.64 |
| Fall | 2,185 | 208.74 | 292.27 |
| Peak demand | 790 | 347.35 | 451.45 |
| Non-peak demand | 7,970 | 263.45 | 351.92 |

Peak is actual AIL >= 10,860.1 MW, the 2021–2022 90th percentile. It is used only for retrospective error slicing. Full horizon metrics and their support are in `baseline_2023_metrics.csv`. Horizon 25 has only one observation and should not drive model decisions. `baseline_2023_predictions.csv` records every origin, source, target, prediction, actual and slice label.

The EDA shows overnight demand troughs, a daytime rise and lower daytime weekend demand. These aggregated associations do not control for holidays, temperature or season. Summer's larger baseline errors are a reason to examine individual misses, not evidence that a particular feature or model will help.

## Validation and limitations

Verified editable package installation and CLI run, executed the complete EDA notebook, passed 10 pytest cases, compiled package/scripts, checked dependency consistency and ran `git diff --check`. Tests use synthetic fixtures to check mechanics, never to generate project results.

The explicit UTC/local headers support hour-beginning semantics, checked against actual timestamp pairs. There is no separate linked file-level timestamp dictionary. AIL units and definition are supported by official AESO references in the source notes. Historical extract revisions and publication latency are unknown: this retrospective backtest assumes previous-week loads are available at issue time. No operational availability guarantee is claimed. DST matching is a documented policy choice; missing sources remain missing rather than being interpolated.

## Next step

Review large 2023 misses and implement a simple Ridge demand-only model with origin-safe calendar, lag and rolling features. Use expanding chronological development folds, preprocessing fitted inside training folds, and the exact same origins/scoring hours as this baseline. Leave 2024 sealed until feature/model choices are frozen. Select weather stations only after checking official hourly coverage, and use future weather only from forecast vintages available at the origin.
