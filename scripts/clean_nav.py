"""Clean raw NAV history, forward-fill missing NAV publication days, and compute daily returns."""

from pathlib import Path

import pandas as pd

from cleaning_log import log_cleaning

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
OUTPUT_FILE = PROCESSED_DIR / "clean_nav.csv"


def find_nav_file() -> Path:
    matches = sorted(RAW_DIR.glob("*02_nav_history*.csv"))
    if not matches:
        raise FileNotFoundError(f"Could not find 02_nav_history CSV in {RAW_DIR}")
    return matches[0]


def nav_calendar(start: pd.Timestamp, end: pd.Timestamp) -> pd.DatetimeIndex:
    """Weekdays on which six real large-cap funds published a NAV, so market holidays are left out."""
    path = RAW_DIR / "mfapi_key_schemes.csv"
    if not path.exists():
        raise FileNotFoundError(f"{path} supplies the NAV calendar. Run scripts/live_nav_fetch.py to create it.")
    dates = pd.DatetimeIndex(pd.to_datetime(pd.read_csv(path)["date"], format="%d-%m-%Y").unique()).sort_values()
    if dates[-1] < end:
        raise ValueError(f"The NAV calendar ends on {dates[-1].date()}, before {end.date()}. Run scripts/live_nav_fetch.py.")
    return dates[(dates >= start) & (dates <= end) & (dates.day_of_week < 5)]


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(find_nav_file())
    df = raw.copy()

    # Fix data types
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["amfi_code"] = df["amfi_code"].astype(str).str.strip()
    df.loc[df["amfi_code"].isin(["", "nan", "None"]), "amfi_code"] = pd.NA
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")

    # Reject bad rows before deduplicating and filling, so a bad NAV cannot replace or spread over a good one
    df = df[df["date"].notna() & df["amfi_code"].notna() & (df["nav"] > 0) & (df["date"].dt.day_of_week < 5)]
    rejected = len(raw) - len(df)

    df = df.sort_values(["amfi_code", "date"], kind="stable")
    kept = df.drop_duplicates(subset=["amfi_code", "date"], keep="last")

    # Fill only days when funds published a NAV. A supplied NAV on a holiday is kept, but none is invented.
    calendar = nav_calendar(kept["date"].min(), kept["date"].max())
    frames = []
    for code, grp in kept.groupby("amfi_code", sort=True):
        nav = grp.set_index("date")["nav"]
        nav = nav.reindex(calendar.union(nav.index)).ffill().dropna()  # dropna: days before the scheme's first NAV
        frames.append(nav.rename_axis("date").reset_index().assign(amfi_code=code))
    clean_df = pd.concat(frames, ignore_index=True)

    clean_df["daily_return_pct"] = clean_df.groupby("amfi_code")["nav"].pct_change() * 100
    clean_df = clean_df[["amfi_code", "date", "nav", "daily_return_pct"]]
    clean_df.to_csv(OUTPUT_FILE, index=False)

    log_cleaning("NAV history", raw, clean_df, duplicates=len(df) - len(kept), rejected=rejected, filled=len(clean_df) - len(kept), checks={
        "NAV above zero": bool((clean_df["nav"] > 0).all()),
        "one NAV per scheme and day": not clean_df.duplicated(["amfi_code", "date"]).any(),
        "no missing publication days": all(calendar[calendar >= f["date"].min()].isin(f["date"]).all() for f in frames),
    })
    holidays = int((~clean_df["date"].isin(calendar)).sum())
    print(f"  Schemes and dates        : {clean_df['amfi_code'].nunique()} schemes, {clean_df['date'].min().date()} to {clean_df['date'].max().date()}")
    print(f"  Supplied NAVs on holidays: {holidays:,} (kept as supplied)")


if __name__ == "__main__":
    main()
