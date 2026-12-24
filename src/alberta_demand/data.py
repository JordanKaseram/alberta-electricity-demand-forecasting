"""Read the verified AESO wide CSV; preserve raw bytes and all suspect rows."""
from pathlib import Path
import hashlib
import json
import urllib.request
import pandas as pd

SOURCE = "https://www.aeso.ca/market/market-and-system-reporting/data-requests/hourly-generation-metered-volumes-and-pool-price-and-ail-data-2001-to-july-2025/"
DOWNLOAD = "https://www.aeso.ca/assets/Uploads/data-requests/Hourly_Metered_Volumes_and_Pool_Price_and_AIL_2020-Jul2025.csv"
TZ = "America/Edmonton"
COLUMNS = ["Date_Begin_GMT", "Date_Begin_Local", "ACTUAL_AIL"]

def download(path):
    path = Path(path)
    if path.exists():
        raise FileExistsError(f"Will not overwrite raw data: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".download")
    try:
        urllib.request.urlretrieve(DOWNLOAD, temporary)
        _, frame = ingest(temporary)  # Validate schema and UTC/local timestamp agreement.
        if frame.empty:
            raise ValueError("Downloaded CSV has no observations")
        temporary.rename(path)
    finally:
        temporary.unlink(missing_ok=True)
    return path

def read_raw(path):
    raw = pd.read_csv(path)
    missing = set(COLUMNS) - set(raw.columns)
    if missing:
        raise ValueError(f"Missing verified AESO columns: {sorted(missing)}")
    return raw

def ingest(path):
    raw = read_raw(path)
    utc = pd.to_datetime(raw[COLUMNS[0]], format="%Y-%m-%d %H:%M", utc=True, errors="raise")
    local = pd.to_datetime(raw[COLUMNS[1]], format="%Y-%m-%d %H:%M", errors="raise")
    if utc.isna().any() or local.isna().any():
        raise ValueError("Missing timestamps")
    expected = utc.dt.tz_convert(TZ).dt.tz_localize(None)
    if not expected.equals(local):
        raise ValueError("Source local timestamps disagree with UTC converted to America/Edmonton")
    demand = pd.to_numeric(raw.ACTUAL_AIL, errors="coerce")
    frame = pd.DataFrame({"timestamp_utc": utc, "demand_mw": demand})
    return raw, frame.set_index("timestamp_utc").sort_index()

def quality(path, raw, frame):
    # Inspect metadata for the full source; demand diagnostics stop before holdout.
    local = frame.index.tz_convert(TZ)
    dev = frame[(local.year >= 2021) & (local.year <= 2023)]
    idx = dev.index
    expected = pd.date_range("2021-01-01", "2024-01-01", freq="h", tz=TZ, inclusive="left").tz_convert("UTC")
    daily = pd.Series(1, index=idx.tz_convert(TZ)).resample("D").sum()
    suspicious = dev[dev.demand_mw.isna() | (dev.demand_mw <= 0) | (dev.demand_mw > 20000)]
    report = {
        "source": SOURCE, "download": DOWNLOAD,
        "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
        "source_rows": len(raw), "source_columns": {c: str(t) for c,t in raw.dtypes.items()},
        "source_timestamp_coverage_utc": [str(frame.index.min()), str(frame.index.max())],
        "units": {"ACTUAL_AIL": "MW (hourly load)", "Date_Begin_GMT": "UTC hour beginning", "Date_Begin_Local": "Mountain prevailing local hour beginning"},
        "scope": "2021–2023 only; 2024 values excluded from quality statistics, EDA and evaluation",
        "missing_values": dev.isna().sum().to_dict(),
        "development_source_missing_values": raw.loc[pd.to_datetime(raw.Date_Begin_Local).dt.year.between(2021, 2023)].isna().sum().to_dict(),
        "duplicate_utc_timestamps": int(idx.duplicated().sum()),
        "missing_expected_hours": [str(t) for t in expected.difference(idx)],
        "off_grid_hours": [str(t) for t in idx.difference(expected)],
        "irregular_adjacent_intervals": int((idx.to_series().diff().dropna() != pd.Timedelta(hours=1)).sum()),
        "local_repeated_wall_hours": int(idx.tz_convert(TZ).tz_localize(None).duplicated().sum()),
        "non_24_hour_days": {str(k.date()): int(v) for k,v in daily.items() if v != 24},
        "suspicious_rule": "missing/non-numeric, <=0 MW, or >20000 MW; broad screening bounds, not physical limits; no removal",
        "suspicious_rows": [{"timestamp_utc": str(i), "demand_mw": None if pd.isna(r.demand_mw) else float(r.demand_mw)} for i,r in suspicious.iterrows()],
    }
    return report
