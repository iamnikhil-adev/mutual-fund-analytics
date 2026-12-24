"""Ingest raw mutual fund CSV datasets and validate AMFI scheme codes."""

from pathlib import Path
import pandas as pd


def load_all_datasets(data_dir: Path = Path("data/raw")) -> dict[str, pd.DataFrame]:
    """Load all CSV datasets from data_dir and print basic diagnostics."""
    files = sorted(data_dir.glob("*.csv"))
    datasets = {}
    for path in files:
        name = path.name
        df = pd.read_csv(path)
        datasets[name] = df
        print("=" * 80)
        print(f"FILE: {name}")
        print(f"SHAPE: {df.shape}")
        print(f"DTYPES:\n{df.dtypes}")
        nulls = df.isnull().sum()
        if (nulls > 0).any():
            print(f"NULLS:\n{nulls[nulls > 0]}")
        print(f"DUPLICATES: {df.duplicated().sum()}")
        print(f"HEAD:\n{df.head(3)}\n")
    return datasets


def validate_amfi_codes(datasets: dict[str, pd.DataFrame]) -> None:
    """Confirm every AMFI code in fund_master exists in nav_history."""
    fm_key = next(k for k in datasets if "01_fund_master.csv" in k)
    nav_key = next(k for k in datasets if "02_nav_history.csv" in k)

    fm_codes = set(datasets[fm_key]["amfi_code"])
    nav_codes = set(datasets[nav_key]["amfi_code"])

    missing_in_nav = fm_codes - nav_codes
    extra_in_nav = nav_codes - fm_codes

    print("=" * 80)
    print("AMFI CODE VALIDATION")
    print(f"fund_master unique codes: {len(fm_codes)}")
    print(f"nav_history unique codes: {len(nav_codes)}")
    print(f"Missing in nav_history: {missing_in_nav}")
    print(f"Extra in nav_history: {extra_in_nav}")


if __name__ == "__main__":
    loaded = load_all_datasets()
    validate_amfi_codes(loaded)
