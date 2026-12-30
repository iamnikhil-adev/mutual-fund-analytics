"""Clean the seven reference datasets that need only type, date and duplicate checks."""

from pathlib import Path

import pandas as pd

from cleaning_log import log_cleaning

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")

# raw file -> (clean file, date column, columns that identify one row)
DATASETS = {
    "01_fund_master": ("clean_fund_master", "launch_date", ["amfi_code"]),
    "03_aum_by_fund_house": ("clean_aum_by_fund_house", "date", ["date", "fund_house"]),
    "04_monthly_sip_inflows": ("clean_monthly_sip_inflows", "month", ["month"]),
    "05_category_inflows": ("clean_category_inflows", "month", ["month", "category"]),
    "06_industry_folio_count": ("clean_industry_folio_count", "month", ["month"]),
    "09_portfolio_holdings": ("clean_portfolio_holdings", "portfolio_date", ["amfi_code", "stock_symbol", "portfolio_date"]),
    "10_benchmark_indices": ("clean_benchmark_indices", "date", ["date", "index_name"]),
}


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for raw_name, (clean_name, date_col, key) in DATASETS.items():
        matches = sorted(RAW_DIR.glob(f"*{raw_name}*.csv"))
        if not matches:
            raise FileNotFoundError(f"No raw file matching *{raw_name}*.csv in {RAW_DIR}")
        raw = pd.read_csv(matches[0])
        df = raw.copy()
        # An unreadable date raises here: these files are small and every row matters.
        df[date_col] = pd.to_datetime(df[date_col]).dt.strftime("%Y-%m-%d")
        df = df.dropna(subset=key)
        rejected = len(raw) - len(df)
        df = df.drop_duplicates(subset=key, keep="last")
        df.to_csv(PROCESSED_DIR / f"{clean_name}.csv", index=False)
        log_cleaning(raw_name, raw, df, duplicates=len(raw) - rejected - len(df), rejected=rejected, checks={
            "unique key": not df.duplicated(key).any(),
        })


if __name__ == "__main__":
    main()
