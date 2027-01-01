"""Fixed Ridge experiment: expanding training, quarterly refits, daily origins."""
from pathlib import Path
import json
from importlib.metadata import version
import platform

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .data import TZ, development_only
from .features import (
    CATEGORICAL_FEATURES, NUMERIC_FEATURES, FEATURE_COLUMNS,
    PUBLICATION_DELAY, build_development_table,
)

ALPHA = 10.0  # Fixed before evaluating; no hyperparameter search in this experiment.
FOLDS = [
    ("2023Q1", "2023-01-01", "2023-04-01"),
    ("2023Q2", "2023-04-01", "2023-07-01"),
    ("2023Q3", "2023-07-01", "2023-10-01"),
    ("2023Q4", "2023-10-01", "2024-01-01"),
]
SEASONS = {12:"winter", 1:"winter", 2:"winter", 3:"spring", 4:"spring", 5:"spring", 6:"summer", 7:"summer", 8:"summer", 9:"fall", 10:"fall", 11:"fall"}


def make_pipeline() -> Pipeline:
    preprocessing = ColumnTransformer([
        ("calendar", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES),
        ("numeric", StandardScaler(), NUMERIC_FEATURES),
    ])
    return Pipeline([("preprocess", preprocessing), ("ridge", Ridge(alpha=ALPHA))])


def train_fold(table: pd.DataFrame, start, stop):
    """Fit a fresh pipeline on eligible labels; never refit during prediction."""
    start = pd.Timestamp(start).tz_localize(TZ).tz_convert("UTC")
    stop = pd.Timestamp(stop).tz_localize(TZ).tz_convert("UTC")
    cutoff = start - PUBLICATION_DELAY
    complete = table[FEATURE_COLUMNS].notna().all(axis=1)
    training = table.loc[
        (table.index + pd.Timedelta(hours=1) <= cutoff)
        & complete & table.actual_mw.notna()
    ]
    if training.empty:
        raise ValueError("No complete training rows before the fold cutoff.")
    validation = table.loc[(table.index >= start) & (table.index < stop)].copy()
    pipeline = make_pipeline()
    pipeline.fit(training[FEATURE_COLUMNS], training.actual_mw)
    eligible = validation[FEATURE_COLUMNS].notna().all(axis=1)
    validation["ridge_mw"] = np.nan
    if eligible.any():
        validation.loc[eligible, "ridge_mw"] = pipeline.predict(validation.loc[eligible, FEATURE_COLUMNS])
    audit = {
        "refit_origin_utc": str(start),
        "label_available_through_utc": str(cutoff),
        "latest_training_interval_end_utc": str(training.index.max() + pd.Timedelta(hours=1)),
        "training_rows": len(training),
        "validation_hours": len(validation),
        "ridge_predictions": int(eligible.sum()),
        "excluded_training_rows": int(((table.index < start) & ~table.index.isin(training.index)).sum()),
    }
    return validation, audit, pipeline


def evaluate_predictions(predictions: pd.DataFrame) -> pd.DataFrame:
    """Compare both methods on common valid hours; show each method's coverage."""
    records = []

    def summarize(group, label, rows):
        common = rows[["actual_mw", "previous_week_mw", "ridge_mw"]].notna().all(axis=1)
        for name, column in [("seasonal_baseline", "previous_week_mw"), ("ridge", "ridge_mw")]:
            errors = rows.loc[common, column] - rows.loc[common, "actual_mw"]
            records.append({
                "group": group, "label": str(label), "model": name,
                "expected_hours": len(rows),
                "forecast_hours": int(rows[column].notna().sum()),
                "actual_hours": int(rows.actual_mw.notna().sum()),
                "common_scored_hours": int(common.sum()),
                "mae_mw": float(errors.abs().mean()),
                "rmse_mw": float(np.sqrt((errors**2).mean())),
                "bias_mw": float(errors.mean()),
            })

    summarize("overall", "2023", predictions)
    for group in ["fold", "horizon", "season", "peak", "day_type", "hour"]:
        for label, rows in predictions.groupby(group):
            summarize(group, label, rows)
    return pd.DataFrame(records)


def run_experiment(history: pd.Series):
    history = development_only(history)
    table = build_development_table(history)
    outputs, audits, coefficients = [], [], []
    for fold, start, stop in FOLDS:
        validation, audit, pipeline = train_fold(table, start, stop)
        validation["fold"] = fold
        outputs.append(validation)
        audits.append({"fold": fold, **audit})
        names = pipeline.named_steps["preprocess"].get_feature_names_out()
        coefficients.extend({"fold": fold, "feature": name, "coefficient": float(value)}
                            for name, value in zip(names, pipeline.named_steps["ridge"].coef_))
        coefficients.append({"fold":fold, "feature":"intercept", "coefficient":float(pipeline.named_steps["ridge"].intercept_)})
    predictions = pd.concat(outputs)
    local = predictions.index.tz_convert(TZ)
    predictions["season"] = pd.Series(local.month, index=predictions.index).map(SEASONS)
    predictions["day_type"] = np.where(local.day_of_week < 5, "Weekday", "Weekend")
    # Fixed retrospective slice definition, identical to the original baseline.
    initial_training = history.loc[history.index.tz_convert(TZ).year <= 2022]
    threshold = float(initial_training.quantile(.9))
    if np.isnan(threshold):
        raise ValueError("Initial training data are required for peak labels.")
    predictions["peak"] = np.where(predictions.actual_mw.isna(), "unknown", np.where(predictions.actual_mw >= threshold, "peak", "non_peak"))
    metrics = evaluate_predictions(predictions)
    protocol = {
        "model":"Ridge", "alpha":ALPHA, "tuning":"none; fixed in advance",
        "source_file":history.attrs.get("source_file"),
        "source_sha256":history.attrs.get("source_sha256"),
        "environment":{"python":platform.python_version(), **{name:version(name) for name in ["numpy", "pandas", "scikit-learn"]}},
        "publication_delay_hours":PUBLICATION_DELAY.total_seconds()/3600,
        "feature_columns":FEATURE_COLUMNS,
        "forecast_contract":"Midnight local origin; every interval of next local day; 23/24/25 hours",
        "missing_features":"No imputation; exclude incomplete training rows and report missing predictions",
        "peak_threshold_mw":threshold,
        "peak_definition":"2021–2022 90th percentile; retrospective evaluation label only, never a model feature",
        "folds":audits,
        "holdout":"2024 demand excluded before all features, statistics, fitting and scoring",
    }
    return predictions, metrics, pd.DataFrame(coefficients), protocol


def save_experiment(history: pd.Series, output: str | Path):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    predictions, metrics, coefficients, protocol = run_experiment(history)
    predictions.to_csv(output / "predictions_2023.csv")
    metrics.to_csv(output / "metrics_2023.csv", index=False)
    coefficients.to_csv(output / "coefficients.csv", index=False)
    (output / "protocol.json").write_text(json.dumps(protocol, indent=2) + "\n")
    overall = metrics.loc[metrics.group.eq("overall")].set_index("model")
    baseline, ridge = overall.loc["seasonal_baseline"], overall.loc["ridge"]
    lines = [
        "# Demand-only Ridge: 2023 development results", "",
        "Fixed alpha=10; quarterly expanding refits and daily local-midnight origins. No tuning or 2024 demand used.", "",
        "| Method | Common scored hours | MAE (MW) | RMSE (MW) | Bias (MW) |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, row in overall.iterrows():
        lines.append(f"| {name} | {int(row.common_scored_hours):,} | {row.mae_mw:.2f} | {row.rmse_mw:.2f} | {row.bias_mw:.2f} |")
    for metric in ["mae_mw", "rmse_mw"]:
        reduction = 100*(baseline[metric]-ridge[metric])/baseline[metric]
        lines.extend(["", f"{metric} reduction on common hours: **{reduction:.2f}%** (positive means improvement)."])
    folds = metrics.loc[metrics.group.eq("fold")].pivot(index="label", columns="model", values="mae_mw")
    lines.extend(["", "| Quarter | Baseline MAE (MW) | Ridge MAE (MW) |", "|---|---:|---:|"])
    for fold, row in folds.iterrows():
        lines.append(f"| {fold} | {row.seasonal_baseline:.2f} | {row.ridge:.2f} |")
    lines.extend(["", "## Limits and next step", "",
        "These are retrospective development results under an assumed two-hour publication delay, not final-test or operational performance. Historical revision vintages are unavailable.",
        "No feature ablation has isolated the source of improvement. Some individual days can regress even when quarterly averages improve. Inspect the notebook's daily comparisons.",
        "Inspect all slice counts in metrics_2023.csv, especially the single horizon-25 observation. Peak labels are retrospective and never model inputs.",
        "Next: examine regressions and test reduced feature sets with chronological validation. Keep 2024 reserved until choices are frozen.", ""])
    (output / "summary.md").write_text("\n".join(lines))
    return predictions, metrics, coefficients, protocol
