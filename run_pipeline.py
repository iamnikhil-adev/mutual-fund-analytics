"""Master runner for the Bluestock Mutual Fund Analytics capstone."""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def run_step(args: list[str]) -> None:
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True)

def main() -> None:
    parser = argparse.ArgumentParser(description="Run Bluestock MF capstone pipeline.")
    parser.add_argument("--skip-etl", action="store_true", help="Skip ETL and DB load.")
    parser.add_argument("--with-recommender", action="store_true", help="Run recommender smoke check.")
    args = parser.parse_args()

    if not args.skip_etl:
        run_step(["scripts/etl_pipeline.py"])
    run_step(["scripts/compute_day4_metrics.py"])
    run_step(["scripts/compute_day5_cohorts.py"])
    if args.with_recommender and (ROOT / "scripts/recommender.py").exists():
        run_step(["scripts/recommender.py", "--risk", "Moderate"])

if __name__ == "__main__":
    main()
