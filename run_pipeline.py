"""Master runner for the Bluestock Mutual Fund Analytics project."""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Order matters: later steps read files written by earlier ones.
ANALYSIS_STEPS = [
    "compute_day4_metrics",
    "build_day4_charts",
    "compute_metrics",
    "compute_day5_cohorts",
    "compute_day6_analytics",
    "detect_anomalies",
    "monte_carlo",
    "portfolio_optimization",
    "risk_model",
    "run_queries",
    "weekly_report",
]


def run_step(args: list[str]) -> None:
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the full pipeline.")
    parser.add_argument("--skip-etl", action="store_true", help="Skip ETL and DB load.")
    parser.add_argument("--with-recommender", action="store_true", help="Run recommender smoke check.")
    args = parser.parse_args()

    if not args.skip_etl:
        run_step(["scripts/etl_pipeline.py"])
    for name in ANALYSIS_STEPS:
        run_step([f"scripts/{name}.py"])
    if args.with_recommender:
        run_step(["scripts/recommender.py", "--risk", "Moderate"])


if __name__ == "__main__":
    main()
