"""Run the fixed development experiment from a local AESO CSV."""
import argparse
from .data import load_development
from .modeling import save_experiment


def main():
    parser = argparse.ArgumentParser(description="Demand-only Ridge vs seasonal baseline; 2023 development only")
    parser.add_argument("--input", required=True, help="Original local AESO CSV")
    parser.add_argument("--output", default="reports/demand_only")
    args = parser.parse_args()
    _, metrics, _, _ = save_experiment(load_development(args.input), args.output)
    print(metrics.loc[metrics.group.eq("overall")].to_string(index=False))


if __name__ == "__main__":
    main()
