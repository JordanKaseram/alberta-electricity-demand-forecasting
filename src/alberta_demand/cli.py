import argparse
import json
from pathlib import Path
from .data import download, ingest, quality
from .baseline import evaluate

def main():
    parser = argparse.ArgumentParser(description="AESO foundation pipeline; analysis restricted to 2021–2023")
    sub = parser.add_subparsers(dest="command", required=True)
    d = sub.add_parser("download")
    d.add_argument("--output", default="data/raw/aeso_2020_jul2025.csv")
    r = sub.add_parser("run")
    r.add_argument("--input", required=True, type=Path)
    args = parser.parse_args()
    if args.command == "download":
        print(download(args.output)); return
    raw, frame = ingest(args.input)
    Path("reports").mkdir(exist_ok=True)
    Path("data/processed").mkdir(parents=True, exist_ok=True)
    report = quality(args.input, raw, frame)
    Path("reports/data_quality.json").write_text(json.dumps(report, indent=2))
    local = frame.index.tz_convert("America/Edmonton")
    frame[(local.year >= 2021) & (local.year <= 2023)].to_csv("data/processed/development.csv")
    predictions, metrics, threshold = evaluate(frame)
    predictions.to_csv("reports/baseline_2023_predictions.csv", index=False)
    metrics.to_csv("reports/baseline_2023_metrics.csv", index=False)
    Path("reports/peak_definition.json").write_text(json.dumps({"training_90th_percentile_mw":threshold},indent=2))
    print(metrics[metrics.group == "overall"].to_string(index=False))

if __name__ == "__main__":
    main()
