# Source verification and data contract

Verified 2026-12-23 against the actual downloaded CSV, not inferred from a generic market report.

- [AESO request page](https://www.aeso.ca/market/market-and-system-reporting/data-requests/hourly-generation-metered-volumes-and-pool-price-and-ail-data-2001-to-july-2025/), link **Hourly Metered Volumes and Pool Price and AIL – 2020 to 2025**.
- [Exact CSV](https://www.aeso.ca/assets/Uploads/data-requests/Hourly_Metered_Volumes_and_Pool_Price_and_AIL_2020-Jul2025.csv).
- [AESO 2020 Long-term Transmission Plan, glossary](https://www.aeso.ca/assets/downloads/AESO-2020-Long-termTransmissionPlan-Final.pdf): AIL includes behind-the-fence consumption, Medicine Hat, and transmission/distribution losses. It is broader than metered grid system load.
- [AESO Supplementary 2022 Forecast Information, p. 2](https://www.aeso.ca/assets/Supplementary-2022-Forecast-Information.pdf): distinguishes AIL from system and net-to-grid load.
- [AESO coincident demand information, p. 3](https://www.aeso.ca/assets/documents/Coincident-Metered-Demand-ID-20155-001T-2015-03-6.pdf): Actual Forecast reports express AIL in MW. Do not confuse MW load with accumulated MWh. Other AESO reports use hour ending; that convention is **not applied to this CSV**.

The downloaded file's headers explicitly identify `Date_Begin_GMT` and `Date_Begin_Local`: hour **beginning**, not ending. Parse GMT as UTC and require every supplied local timestamp to equal that UTC instant converted to `America/Edmonton`. Observed winter and summer offsets and repeated fall hours verify prevailing Mountain time rather than fixed MST. Never localize the ambiguous local column by guesswork or subtract an hour. There is no separate timestamp dictionary linked on the request page; semantics here are supported by the explicit field names and full-row UTC/local consistency check, not a claimed external file specification.

`ACTUAL_AIL` is the target; other columns are generation asset identifiers, pool prices, forecasts and interties. Their units are not needed for this foundation and are not assumed. The source page describes generation metered volumes for generators greater than 5 MW and says April–July 2025 volumes are not finalized; that note does not establish publication latency or revision history for AIL. Do not use other actual columns as future predictors.

Notebook 01 checks development missingness, UTC duplicates, expected-grid gaps, repeated local hours, local day lengths and suspicious demand without deleting observations. The earlier standalone `reports/data_quality.json` generator is not present on this branch. The demand-only package independently checks development timestamp consistency, duplicates, hourly alignment and numeric demand. Missing observations remain missing; its recent means require complete UTC windows.

## Download and manual fallback

Open the AESO request page above, click **Hourly Metered Volumes and Pool Price and AIL – 2020 to 2025**, and save the original CSV as `data/raw/aeso_2020_jul2025.csv`. Do not open and resave it with Excel. This branch uses local files rather than a download command. Never fabricate data if source access fails.

After installing the package with `python -m pip install -e '.[dev]'`, run `alberta-demand --input data/raw/aeso_2020_jul2025.csv`. Any original local path can be supplied through `--input`. Missing columns, malformed timestamps, conflicting development UTC/local timestamps, non-numeric demand and duplicate development timestamps fail visibly. The loader excludes 2024 demand before feature engineering, training or evaluation. `reports/demand_only/protocol.json` records the source-file SHA-256 and the experiment environment; hashing raw bytes is provenance, not holdout analysis.

## Weather later

[ECCC historical search](https://climate.weather.gc.ca/historical_data/search_historic_data_e.html) and [official hourly API](https://api.weather.gc.ca/collections/climate-hourly/) are planned sources. No stations selected, coverage claims made or weather observations used yet. Check Edmonton and Calgary hourly temperature station coverage across the full study period before selection; preserve station identifiers, metadata, flags, units and timezone conventions.
