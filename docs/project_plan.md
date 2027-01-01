# Project plan

**Question:** Does machine learning improve next-local-day Alberta Internal Load forecasts over copying the same local hours of the previous week? Any improvement must be demonstrated on chronological development data, then checked on the untouched final test.

1. **Foundation:** verify source semantics; immutable raw data, ingestion, quality report, training/development EDA, daily rolling-origin seasonal baseline, focused tests and reproducible commands.
2. **Demand-only modelling:** use 2021–2022 as initial training; develop simple linear/Ridge and a modest tree model with expanding chronological folds through 2023. Compare identical origins and scored hours. Fit imputers/scalers within each training fold. Document feature availability per horizon before implementation.
3. **Weather:** inspect official ECCC hourly collection and Edmonton/Calgary station inventories and continuity before choosing stations. Archive station IDs, coordinates, units, missingness and changes. Historical observations can support lagged weather features or a clearly labelled oracle analysis, never masquerade as next-day forecasts. Obtain archived forecast vintages for operational future-weather features.
4. **Final evaluation:** freeze all choices and commit the protocol before opening 2024 values. Refit using data through 2023 and run once on 2024; record MAE/RMSE, horizon, season and peak performance, coverage and limitations.

Deliverables: source notes, data contract and quality report; EDA notebook; reproducible baseline and later modelling code; comparison figures, model card and an interview-ready explanation of errors and limitations. No cloud, dashboard or deployment in this stage.

## Forecast contract

Issue at the boundary at 00:00 America/Edmonton immediately after the preceding day ends. Predict hourly average load for every interval starting on the next local calendar day: normally 24 intervals, 23 in spring and 25 in fall. Origin equals the first target interval start; horizon 1 predicts [origin, origin+1 hour), horizon 25 exists only on fall-back days. This is a next-local-day contract, not a fixed 24 elapsed hours. Store interval starts in UTC; derive local calendar labels only for matching and reporting.

Only completed source intervals (start + 1 hour <= origin) may be used, subject to publication latency. This extract has no availability/revision vintages: the baseline is a retrospective backtest assuming previous-week AIL is available by issue time, not proof of production performance. It uses no last-hour observations. Before lag/rolling features, define a realistic availability delay; a target-relative lag must be complete at origin for *all* 23–25 horizons. For example, a 24-hour lag can be unsafe on a 25-hour day. Prefer origin-anchored windows with explicit interval-end cutoffs and test future-value perturbations.

## Baseline and evaluation

Daily origins throughout Jan–Dec 2023; source history starts Jan 2021. No model fitting or random split. Match target local date minus seven calendar days and the same clock hour. If source is ambiguous, choose its first (daylight) occurrence. If source falls in a spring gap, shift it forward to 03:00. Both fall target 01:00 intervals may share the same source. These are explicit baseline policy choices, not imputed observations. Missing source demand remains unscored and coverage is reported.

MAE and RMSE use equally weighted hourly errors, without daily averaging. Report horizons 1–25 (25 has very little support), meteorological seasons DJF/MAM/JJA/SON, and peak versus non-peak. Peak means actual demand at or above the **2021–2022 90th percentile**, fixed before 2023; it is an evaluation label only. Also examine calendar peak hours in later model comparisons. Compare methods on a common valid sample and report any missing forecasts.

2024 remains excluded from demand diagnostics, EDA, threshold selection and scores. Full-source schema and timestamp bounds are inspected to verify availability, and timestamp consistency is checked; raw 2024 values are present in the official file but never used for development decisions.

## Demand-only experiment implemented

The initial Ridge experiment is now implemented in `src/alberta_demand/` and `notebooks/03_demand_only_model.ipynb`. It uses fixed alpha=10 with quarterly expanding refits, daily origins and an assumed two-hour publication delay for both predictor observations and training labels. Complete origin-anchored 24/168 elapsed-hour means supplement the previous-week baseline and calendar inputs. [Feature definitions](demand_only_features.md) explain every input, cutoff, missing-data rule and audit field. No hyperparameter tuning or 2024 evaluation has been performed. Use measured results in `reports/demand_only/summary.md`; no improvement was assumed in the plan.
