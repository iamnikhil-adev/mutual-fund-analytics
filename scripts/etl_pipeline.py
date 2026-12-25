"""Unified ETL pipeline entrypoint for Bluestock Mutual Fund Analytics.

Runs ingestion -> cleaning -> SQLite load sequentially using pathlib.Path
with structured logging and error handling.
"""

from pathlib import Path
import subprocess
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "scripts"

PIPELINE_STEPS = [
    ("Ingestion", SCRIPTS_DIR / "data_ingestion.py"),
    ("Clean NAV", SCRIPTS_DIR / "clean_nav.py"),
    ("Clean Performance", SCRIPTS_DIR / "clean_performance.py"),
    ("Clean Transactions", SCRIPTS_DIR / "clean_transactions.py"),
    ("Clean Reference Data", SCRIPTS_DIR / "clean_reference_data.py"),
    ("Load SQLite DB", SCRIPTS_DIR / "load_db.py"),
]


def run_step(name: str, script_path: Path) -> None:
    """Execute a single ETL script and raise on failure."""
    if not script_path.exists():
        raise FileNotFoundError(f"Missing pipeline script for '{name}': {script_path}")

    print(f"\n=== [{name}] Running {script_path.relative_to(ROOT_DIR)} ===")
    subprocess.run(
        [sys.executable, str(script_path)],
        cwd=str(ROOT_DIR),
        check=True,
    )
    print(f"=== [{name}] Completed successfully ===")


def main() -> None:
    """Run the full ETL pipeline from raw ingestion to SQLite load."""
    try:
        for name, script_path in PIPELINE_STEPS:
            run_step(name, script_path)
        print("\nETL pipeline completed successfully.")
    except (FileNotFoundError, subprocess.CalledProcessError) as exc:
        print(f"\nETL pipeline failed: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
