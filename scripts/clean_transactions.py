"""Clean and validate investor transactions into data/processed/clean_transactions.csv."""

from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
OUTPUT_FILE = PROCESSED_DIR / "clean_transactions.csv"


def find_transactions_file() -> Path:
    matches = sorted(RAW_DIR.glob("*08_investor_transactions*.csv"))
    if not matches:
        raise FileNotFoundError(f"Could not find 08_investor_transactions CSV in {RAW_DIR}")
    return matches[0]


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    input_file = find_transactions_file()

    # Load raw data
    df = pd.read_csv(input_file)
    input_rows = len(df)

    # Fix date & numeric formats
    df["transaction_date"] = pd.to_datetime(df["transaction_date"], errors="coerce")
    df["amfi_code"] = df["amfi_code"].astype(str).str.strip()
    df["investor_id"] = df["investor_id"].astype(str).str.strip()
    df.loc[df["amfi_code"].isin(["", "nan", "None"]), "amfi_code"] = pd.NA
    df.loc[df["investor_id"].isin(["", "nan", "None"]), "investor_id"] = pd.NA
    df["amount_inr"] = pd.to_numeric(df["amount_inr"], errors="coerce")
    df["annual_income_lakh"] = pd.to_numeric(df["annual_income_lakh"], errors="coerce")

    # Standardise transaction_type
    tx_map = {
        "sip": "SIP",
        "lumpsum": "Lumpsum",
        "lump sum": "Lumpsum",
        "redemption": "Redemption",
        "redeem": "Redemption",
    }
    df["transaction_type"] = (
        df["transaction_type"].astype(str).str.strip().str.lower().map(tx_map)
        .fillna(df["transaction_type"].astype(str).str.strip())
    )
    valid_tx_types = {"SIP", "Lumpsum", "Redemption"}
    unexpected_tx = set(df["transaction_type"].dropna().unique()) - valid_tx_types

    # Standardise kyc_status
    df["kyc_status"] = df["kyc_status"].astype(str).str.strip().str.title()

    # Drop unparseable dates/IDs/amounts
    df = df.dropna(subset=["transaction_date", "amfi_code", "investor_id", "amount_inr"]).copy()

    # Validate amount_inr > 0
    invalid_amt_count = int((df["amount_inr"] <= 0).sum())
    df = df[df["amount_inr"] > 0].copy()

    # Remove duplicates
    dup_count = int(df.duplicated().sum())
    df = df.drop_duplicates().sort_values(["transaction_date", "investor_id"]).reset_index(drop=True)

    # Export
    df.to_csv(OUTPUT_FILE, index=False)

    # Summary
    print(f"Input file             : {input_file}")
    print(f"Output file            : {OUTPUT_FILE}")
    print(f"Input rows             : {input_rows}")
    print(f"Output rows            : {len(df)}")
    print(f"Invalid amounts (<=0)  : {invalid_amt_count}")
    print(f"Duplicates dropped     : {dup_count}")
    print(f"Unexpected tx types    : {unexpected_tx}")
    print(f"Unique investors       : {df['investor_id'].nunique()}")
    print(f"Date range             : {df['transaction_date'].min().date()} to {df['transaction_date'].max().date()}")
    print("\ntransaction_type value counts:")
    print(df["transaction_type"].value_counts())
    print("\nkyc_status value counts:")
    print(df["kyc_status"].value_counts())


if __name__ == "__main__":
    main()
