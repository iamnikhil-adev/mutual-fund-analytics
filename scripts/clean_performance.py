"""Clean and validate scheme performance metrics into data/processed/clean_performance.csv."""

from pathlib import Path

import pandas as pd

from cleaning_log import log_cleaning

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
OUTPUT_FILE = PROCESSED_DIR / "clean_performance.csv"


def find_performance_file() -> Path:
    matches = sorted(RAW_DIR.glob("*07_scheme_performance*.csv"))
    if not matches:
        raise FileNotFoundError(f"Could not find 07_scheme_performance CSV in {RAW_DIR}")
    return matches[0]


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(find_performance_file())
    df = raw.copy()

    # Standardise IDs and text columns
    df["amfi_code"] = df["amfi_code"].astype(str).str.strip()
    text_cols = ["scheme_name", "fund_house", "category", "plan", "risk_grade"]
    for col in text_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    # Validate numeric columns
    numeric_cols = [
        "return_1yr_pct",
        "return_3yr_pct",
        "return_5yr_pct",
        "benchmark_3yr_pct",
        "alpha",
        "beta",
        "sharpe_ratio",
        "sortino_ratio",
        "std_dev_ann_pct",
        "max_drawdown_pct",
        "expense_ratio_pct",
        "aum_crore",
        "morningstar_rating",
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Drop duplicates on amfi_code
    df = df.drop_duplicates(subset=["amfi_code"], keep="last").reset_index(drop=True)

    # Flag negative Sharpe ratios
    df["is_negative_sharpe"] = df["sharpe_ratio"] < 0
    neg_sharpe_count = int(df["is_negative_sharpe"].sum())

    # Check expense_ratio_pct range (0.1% - 2.5%)
    df["expense_ratio_flag"] = ~df["expense_ratio_pct"].between(0.1, 2.5)
    out_of_range = df[df["expense_ratio_flag"]]

    # Export
    df.to_csv(OUTPUT_FILE, index=False)

    log_cleaning("Scheme performance", raw, df, duplicates=len(raw) - len(df), rejected=0, checks={
        "one row per scheme": df["amfi_code"].is_unique,
        "no unreadable numbers": not df[numeric_cols].isna().any().any(),
        "expense ratio 0.1% to 2.5%": out_of_range.empty,
    })
    print(f"  Negative Sharpe flagged  : {neg_sharpe_count}")
    if not out_of_range.empty:
        print(out_of_range[["amfi_code", "scheme_name", "expense_ratio_pct"]])


if __name__ == "__main__":
    main()
