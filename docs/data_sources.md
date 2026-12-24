# Source verification and data contract

Verified 2026-12-23 against the actual downloaded CSV, not inferred from a generic market report.

- [AESO request page](https://www.aeso.ca/market/market-and-system-reporting/data-requests/hourly-generation-metered-volumes-and-pool-price-and-ail-data-2001-to-july-2025/), link **Hourly Metered Volumes and Pool Price and AIL – 2020 to 2025**.
- [Exact CSV](https://www.aeso.ca/assets/Uploads/data-requests/Hourly_Metered_Volumes_and_Pool_Price_and_AIL_2020-Jul2025.csv).
- [AESO 2020 Long-term Transmission Plan, glossary](https://www.aeso.ca/assets/downloads/AESO-2020-Long-termTransmissionPlan-Final.pdf): AIL includes behind-the-fence consumption, Medicine Hat, and transmission/distribution losses. It is broader than metered grid system load.
- [AESO Supplementary 2022 Forecast Information, p. 2](https://www.aeso.ca/assets/Supplementary-2022-Forecast-Information.pdf): distinguishes AIL from system and net-to-grid load.
- [AESO coincident demand information, p. 3](https://www.aeso.ca/assets/documents/Coincident-Metered-Demand-ID-20155-001T-2015-03-6.pdf): Actual Forecast reports express AIL in MW. Do not confuse MW load with accumulated MWh. Other AESO reports use hour ending; that convention is **not applied to this CSV**.

The downloaded file's headers explicitly identify `Date_Begin_GMT` and `Date_Begin_Local`: hour **beginning**, not ending. Parse GMT as UTC and require every supplied local timestamp to equal that UTC instant converted to `America/Edmonton`. Observed winter and summer offsets and repeated fall hours verify prevailing Mountain time rather than fixed MST. Never localize the ambiguous local column by guesswork or subtract an hour. There is no separate timestamp dictionary linked on the request page; semantics here are supported by the explicit field names and full-row UTC/local consistency check, not a claimed external file specification.

`ACTUAL_AIL` is the target; other columns are generation asset identifiers, pool prices, forecasts and interties. Their units are not needed for this foundation and are not assumed. The source page describes generation metered volumes for generators greater than 5 MW and says April–July 2025 volumes are not finalized; that note does not establish publication latency or revision history for AIL. Do not use other actual columns as future predictors.

`reports/data_quality.json` lists actual column names and inferred pandas types, raw timestamp coverage, selected-column units, development missingness, UTC duplicates, expected-grid gaps/off-grid records, repeated local wall hours, short/long local days and suspicious demand rows. A broad <=0 or >20,000 MW rule flags obvious concerns without removing them; it is not exhaustive anomaly detection. Non-numeric target values become missing and are flagged; bytes remain unchanged. Full raw data remain local and ignored by Git. SHA-256 identifies the exact extract.

## Download and manual fallback

From repository root: `alberta-demand download`. The downloader refuses overwrites, validates the required headers, writes atomically after validation, and never fabricates replacement data. Network policies may require approving internet access.

If access fails: open the AESO request page above, click the **2020 to 2025** link, save the CSV unchanged as `data/raw/aeso_2020_jul2025.csv` (do not open and resave with Excel). Then run `alberta-demand run --input data/raw/aeso_2020_jul2025.csv`. Any other local path is accepted through `--input`. HTML error pages, missing required columns, malformed timestamps and inconsistent UTC/local timestamps fail visibly. Duplicates are reported, then evaluation refuses them rather than silently deduplicating.

## Weather later

[ECCC historical search](https://climate.weather.gc.ca/historical_data/search_historic_data_e.html) and [official hourly API](https://api.weather.gc.ca/collections/climate-hourly/) are planned sources. No stations selected, coverage claims made or weather observations used yet. Check Edmonton and Calgary hourly temperature station coverage across the full study period before selection; preserve station identifiers, metadata, flags, units and timezone conventions.
