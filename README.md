# Alberta Electricity Demand Forecasting

Forecast Alberta's next local day of hourly electricity demand and evaluate whether machine learning improves on a previous-week seasonal baseline. The study uses 2021–2022 for initial training, 2023 for chronological development, and reserves 2024 for the final test. The current stage adds a simple demand-only Ridge model; no weather or 2024 demand enters the experiment.

## Setup

Run from the repository root with Python 3.11+:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
```

If `.venv` already exists, activate it and install the project. `pyproject.toml` declares compatible dependencies; `requirements-tested.txt` records the exact Python 3.14/macOS environment used for the current results. Those versions may require adjustment on other Python versions or platforms.

Place the unchanged official AESO CSV at `data/raw/aeso_2020_jul2025.csv`, or pass a different local path to the model CLI. See [source notes](docs/data_sources.md) for the exact manual download link. Raw datasets, credentials, environments, caches and generated model files are ignored by Git. Untracking raw data does not remove it from earlier commits.

## Run the notebooks

```sh
python scripts/run_notebook.py
python scripts/run_notebook.py notebooks/02_baseline_review.ipynb
python scripts/run_notebook.py notebooks/03_demand_only_model.ipynb
python -m pytest -q
```

- `01_eda.ipynb`: source timestamp checks, development quality, demand patterns and baseline generation.
- `02_baseline_review.ipynb`: trace predictions, reproduce scores and investigate baseline errors.
- `03_demand_only_model.ipynb`: feature examples, quarterly model fitting, fair baseline comparisons, error slices, gains/regressions and coefficients.

The runner defaults to notebook 01 and sets the working directory automatically. It uses the active environment and starts a local Jupyter kernel; restricted environments may require permission for local communication ports. Alternatively, run all cells in a notebook with the working directory set to `notebooks/` and the project environment selected.

## Run the model without a notebook

```sh
alberta-demand --input data/raw/aeso_2020_jul2025.csv
```

This regenerates `reports/demand_only/predictions_2023.csv`, `metrics_2023.csv`, `coefficients.csv`, `protocol.json` and `summary.md`. The model notebook also generates plots and `daily_comparison.csv`. No fitted models are saved. The original baseline notebook outputs in `reports/` remain separate.

Read [the feature definitions and availability rules](docs/demand_only_features.md) before changing inputs. A fixed Ridge model (`alpha=10`) refits quarterly using expanding available training data, with forecasts issued daily. A two-hour observation publication delay is assumed for predictors and training labels. All preprocessing is fitted on the training fold. Both methods are scored on the same valid hours; coverage is reported. Historical publication/revision vintages are unavailable, so these are retrospective development findings.

## Project layout

- `src/alberta_demand/`: development loading, daily grids, source matching, features, Ridge pipeline, evaluation and CLI.
- `notebooks/`: exploration and explanations; notebooks 01 and 02 preserve their existing calculations, while notebook 03 imports reusable package functions.
- `tests/`: DST, forecast alignment, source availability, missing-feature behavior, training-only preprocessing and holdout isolation.
- `docs/`: source evidence, project plan and feature explanations.
- `data/raw/`: unchanged local extracts; `data/processed/`: reserved for prepared tables. Both dataset locations are ignored.
- `reports/`: reproducible predictions, metrics, plots and experiment metadata.
- `scripts/`: notebook execution helper.

The [model summary](reports/demand_only/summary.md) reports measured 2023 results. Next, examine regressions and test reduced feature sets. Keep 2024 reserved until all model choices are frozen.
