"""Usage: python -m foodweb --config configs/default.json --output results/main"""
import argparse
from pathlib import Path
from .experiments import load_config, run
from .plots import make_figures, write_report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/default.json")
    parser.add_argument("--output", default="results/main")
    args = parser.parse_args()
    out = Path(args.output)
    if out.exists() and any(out.iterdir()):
        parser.error("Output directory is nonempty; choose a new path to preserve previous results")
    cfg = load_config(args.config)
    results, baselines = run(cfg, out)
    make_figures(out, results, baselines)
    write_report(out, results, baselines)
    print(f"Saved {len(results)} analysis rows to {out}")
    if results.empty:
        raise SystemExit("No accepted baseline: inspect baselines.csv; no resilience inference possible")
    if (baselines.reason == 'numerical_or_model_failure').any():
        raise SystemExit("Some candidates failed integration: inspect baselines.csv before interpreting results")
    import pandas as pd
    checks = pd.read_csv(out / "numerical_checks.csv")
    if not checks.empty and not checks.passed.all():
        raise SystemExit("Numerical sensitivity check failed: inspect numerical_checks.csv")


if __name__ == "__main__":
    main()
