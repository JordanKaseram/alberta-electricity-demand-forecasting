# alberta-electricity-demand-forecasting
Forecasting Alberta’s hourly electricity demand using historical AESO data, weather features, and machine learning, with time series validation and comparisons against seasonal baselines.

## Run the development notebook

From the repository root, activate the existing environment and execute the notebook:

```sh
source .venv/bin/activate
python scripts/run_notebook.py
python -m pytest -q
```

The runner requires pandas, numpy, matplotlib, nbformat, nbclient and ipykernel; tests require pytest. For a new environment, install them with `python -m pip install pandas numpy matplotlib nbformat nbclient ipykernel pytest`.

Alternatively, open `notebooks/01_eda.ipynb`, select the project environment, and run all cells with the working directory set to `notebooks/`. The notebook verifies UTC/local timestamp agreement, checks development data quality, preserves suspicious observations, and generates `reports/baseline_2023_predictions.csv` before analyzing baseline errors. It also saves metrics by horizon, season and peak-demand label. Analyses use 2021–2023; 2024 demand remains excluded. The baseline assumes previous-week observations were available at the forecast origin because historical publication vintages are unavailable.

The raw CSV stays local under `data/raw/` and is excluded from future Git commits. Removing it from tracking does not remove it from earlier commits.
