# Alberta Electricity Demand Forecasting

Forecast Alberta’s next local day of hourly electricity demand and test whether machine learning improves on a previous-week seasonal baseline. This first stage implements source verification, data quality checks, EDA and the baseline; it does not train machine learning models.

## Reproduce

Run from the repository root with Python 3.11+ (validated here on 3.14):

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
alberta-demand download
alberta-demand run --input data/raw/aeso_2020_jul2025.csv
pytest
python scripts/run_notebook.py
```

If the raw CSV already exists, skip downloading; overwrites are refused. Use `--input /path/to/original.csv` for a manual download. See [source notes](docs/data_sources.md) for exact links and fallback steps. `requirements-tested.txt` records the tested environment; `pyproject.toml` gives compatible dependency ranges. Raw data, processed data, credentials and model artifacts are ignored by Git.

## Design

2021–2022: initial training; 2023: development with daily rolling origins; 2024: reserved final test. The notebook and baseline use only 2021–2023. No random splits. UTC interval starts form the canonical timeline; America/Edmonton defines local days with 23/24/25 hours. Origins occur at the preceding day's midnight boundary and forecasts cover all intervals of the following local day. Previous-week matching uses local calendar dates, with documented spring-gap/fall-fold rules.

Read the [project plan and evaluation contract](docs/project_plan.md) before adding features. Historical revised data cannot establish real-time availability: this is a retrospective baseline with an explicit availability assumption. Future actual weather must never be used as forecast input.

## Files

- `src/alberta_demand/`: download, ingestion, quality checks, forecast alignment, baseline evaluation, CLI.
- `data/raw/`: unchanged official extracts; `data/processed/`: development-only table; both ignored.
- `notebooks/01_demand_eda.ipynb`: training/development patterns and baseline communication.
- `reports/`: source schema/quality JSON, 2023 predictions/metrics, peak definition and plots.
- `tests/`: DST, alignment, missing sources, holdout isolation and future-data invariance.
- `docs/`: source evidence, assumptions, evaluation design and milestones.

See [stage-one results](reports/stage_one.md) for measured results and limitations. Next: freeze the baseline policy, then add simple demand-only models with expanding chronological folds and explicit feature availability checks. Open 2024 only after choices are frozen.

For the exact package versions used here, install `requirements-tested.txt` first, then install the project with `python -m pip install -e '.[dev]'`. The version snapshot is for Python 3.14 on macOS; other supported Python versions may need compatible resolved versions. Notebook execution starts a local Jupyter kernel and may need permission to open local communication ports in restricted environments.
