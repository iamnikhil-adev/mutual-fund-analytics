"""Clean raw NAV history, forward-fill business days, and compute daily returns."""

from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
OUTPUT_FILE = PROCESSED_DIR / "clean_nav.csv"


def find_nav_file() -> Path:
    matches = sorted(RAW_DIR.glob("*02_nav_history*.csv"))
    if not matches:
        raise FileNotFoundError(f"Could not find 02_nav_history CSV in {RAW_DIR}")
    return matches[0]


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    input_file = find_nav_file()

    # Load raw data
    df = pd.read_csv(input_file)
    input_rows = len(df)

    # Fix data types
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["amfi_code"] = df["amfi_code"].astype(str).str.strip()
    df.loc[df["amfi_code"].isin(["", "nan", "None"]), "amfi_code"] = pd.NA
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")

    # Drop rows where date or amfi_code failed to parse
    df = df.dropna(subset=["date", "amfi_code"]).copy()

    # Sort and deduplicate on (amfi_code, date), keeping last
    df = df.sort_values(["amfi_code", "date"])
    dup_count = int(df.duplicated(subset=["amfi_code", "date"]).sum())
    df = df.drop_duplicates(subset=["amfi_code", "date"], keep="last")

    # Build complete business-day range and forward-fill missing NAVs per scheme
    full_bdays = pd.date_range(df["date"].min(), df["date"].max(), freq="B")
    filled_frames = []
    for code, grp in df.groupby("amfi_code", sort=True):
        reindexed = grp.set_index("date").reindex(full_bdays)
        reindexed.index.name = "date"
        reindexed["amfi_code"] = code
        reindexed["nav"] = reindexed["nav"].ffill()
        reindexed = reindexed.dropna(subset=["nav"])  # drop leading NaNs
        filled_frames.append(reindexed.reset_index())

    clean_df = pd.concat(filled_frames, ignore_index=True)

    # Validate nav > 0
    invalid_nav_count = int((clean_df["nav"] <= 0).sum())
    clean_df = clean_df[clean_df["nav"] > 0].copy()

    # Sort and compute daily return %
    clean_df = clean_df.sort_values(["amfi_code", "date"]).reset_index(drop=True)
    clean_df["daily_return_pct"] = clean_df.groupby("amfi_code")["nav"].pct_change() * 100

    # Format and export
    clean_df = clean_df[["amfi_code", "date", "nav", "daily_return_pct"]]
    clean_df.to_csv(OUTPUT_FILE, index=False)

    # Summary
    print(f"Input file        : {input_file}")
    print(f"Output file       : {OUTPUT_FILE}")
    print(f"Input rows        : {input_rows}")
    print(f"Output rows       : {len(clean_df)}")
    print(f"Duplicates dropped: {dup_count}")
    print(f"Invalid nav (<=0) : {invalid_nav_count}")
    print(f"Unique schemes    : {clean_df['amfi_code'].nunique()}")
    print(f"Date range        : {clean_df['date'].min().date()} to {clean_df['date'].max().date()}")
    print(f"Remaining nulls   :\n{clean_df.isnull().sum().to_dict()}")
    print(f"Min / Max NAV     : {clean_df['nav'].min():.4f} / {clean_df['nav'].max():.4f}")


if __name__ == "__main__":
    main()
