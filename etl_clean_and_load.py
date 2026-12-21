from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
DB_PATH = Path("bluestock_mf.db")


def find_raw_file(prefix: str) -> Path:
    matches = sorted(RAW_DIR.glob(f"*{prefix}*.csv"))
    if not matches:
        raise FileNotFoundError(f"No raw file matching *{prefix}*.csv in {RAW_DIR}")
    return matches[0]


def clean_nav_history() -> pd.DataFrame:
    df = pd.read_csv(find_raw_file("02_nav_history"))
    df["date"] = pd.to_datetime(df["date"])
    df = df.drop_duplicates(subset=["amfi_code", "date"]).sort_values(["amfi_code", "date"])
    df = df[df["nav"] > 0].copy()

    # Reindex to full daily calendar range per amfi_code and forward-fill weekends/holidays
    full_dates = pd.date_range(df["date"].min(), df["date"].max(), freq="D")
    filled_frames = []
    for code, grp in df.groupby("amfi_code", sort=False):
        g = grp.set_index("date").reindex(full_dates)
        g.index.name = "date"
        g["amfi_code"] = code
        g["nav"] = g["nav"].ffill()
        filled_frames.append(g.reset_index())

    clean_df = pd.concat(filled_frames, ignore_index=True)
    clean_df = clean_df[["amfi_code", "date", "nav"]].dropna(subset=["nav"])
    clean_df["date"] = clean_df["date"].dt.strftime("%Y-%m-%d")
    clean_df.to_csv(PROCESSED_DIR / "clean_nav.csv", index=False)
    return clean_df


def clean_investor_transactions() -> pd.DataFrame:
    df = pd.read_csv(find_raw_file("08_investor_transactions"))
    df["transaction_date"] = pd.to_datetime(df["transaction_date"]).dt.strftime("%Y-%m-%d")

    tx_map = {
        "sip": "SIP",
        "lumpsum": "Lumpsum",
        "lump sum": "Lumpsum",
        "redemption": "Redemption",
        "redeem": "Redemption",
    }
    df["transaction_type"] = (
        df["transaction_type"].astype(str).str.strip().str.lower().map(tx_map).fillna(df["transaction_type"])
    )
    df["kyc_status"] = df["kyc_status"].astype(str).str.strip().str.title()
    df = df[df["amount_inr"] > 0].drop_duplicates().copy()
    df.to_csv(PROCESSED_DIR / "clean_transactions.csv", index=False)
    return df


def clean_scheme_performance() -> pd.DataFrame:
    df = pd.read_csv(find_raw_file("07_scheme_performance"))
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
    ]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["is_negative_sharpe"] = df["sharpe_ratio"] < 0
    df["expense_ratio_in_range"] = df["expense_ratio_pct"].between(0.1, 2.5)
    df = df.drop_duplicates(subset=["amfi_code"]).copy()
    df.to_csv(PROCESSED_DIR / "clean_performance.csv", index=False)
    return df


def clean_remaining_datasets() -> dict[str, pd.DataFrame]:
    cleaned = {}

    # 01_fund_master
    fm = pd.read_csv(find_raw_file("01_fund_master"))
    fm["launch_date"] = pd.to_datetime(fm["launch_date"]).dt.strftime("%Y-%m-%d")
    fm = fm.drop_duplicates(subset=["amfi_code"])
    fm.to_csv(PROCESSED_DIR / "clean_fund_master.csv", index=False)
    cleaned["dim_fund"] = fm

    # 03_aum_by_fund_house
    aum = pd.read_csv(find_raw_file("03_aum_by_fund_house"))
    aum["date"] = pd.to_datetime(aum["date"]).dt.strftime("%Y-%m-%d")
    aum = aum.drop_duplicates()
    aum.to_csv(PROCESSED_DIR / "clean_aum_by_fund_house.csv", index=False)
    cleaned["fact_aum"] = aum

    # 04_monthly_sip_inflows
    sip = pd.read_csv(find_raw_file("04_monthly_sip_inflows"))
    sip["month"] = pd.to_datetime(sip["month"]).dt.strftime("%Y-%m-%d")
    sip = sip.drop_duplicates(subset=["month"])
    sip.to_csv(PROCESSED_DIR / "clean_monthly_sip_inflows.csv", index=False)
    cleaned["fact_sip_industry"] = sip

    # 05_category_inflows
    cat = pd.read_csv(find_raw_file("05_category_inflows"))
    cat["month"] = pd.to_datetime(cat["month"]).dt.strftime("%Y-%m-%d")
    cat = cat.drop_duplicates()
    cat.to_csv(PROCESSED_DIR / "clean_category_inflows.csv", index=False)
    cleaned["fact_category_inflows"] = cat

    # 06_industry_folio_count
    fol = pd.read_csv(find_raw_file("06_industry_folio_count"))
    fol["month"] = pd.to_datetime(fol["month"]).dt.strftime("%Y-%m-%d")
    fol = fol.drop_duplicates(subset=["month"])
    fol.to_csv(PROCESSED_DIR / "clean_industry_folio_count.csv", index=False)
    cleaned["fact_industry_folios"] = fol

    # 09_portfolio_holdings
    port = pd.read_csv(find_raw_file("09_portfolio_holdings"))
    port["portfolio_date"] = pd.to_datetime(port["portfolio_date"]).dt.strftime("%Y-%m-%d")
    port = port.drop_duplicates()
    port.to_csv(PROCESSED_DIR / "clean_portfolio_holdings.csv", index=False)
    cleaned["fact_portfolio"] = port

    # 10_benchmark_indices
    bench = pd.read_csv(find_raw_file("10_benchmark_indices"))
    bench["date"] = pd.to_datetime(bench["date"]).dt.strftime("%Y-%m-%d")
    bench = bench.drop_duplicates()
    bench.to_csv(PROCESSED_DIR / "clean_benchmark_indices.csv", index=False)
    cleaned["fact_benchmark_indices"] = bench

    return cleaned


def build_dim_date(nav_df: pd.DataFrame) -> pd.DataFrame:
    dates = pd.to_datetime(nav_df["date"].unique())
    dim_date = pd.DataFrame({"date": dates}).sort_values("date").reset_index(drop=True)
    dim_date["year"] = dim_date["date"].dt.year
    dim_date["quarter"] = dim_date["date"].dt.quarter
    dim_date["month"] = dim_date["date"].dt.month
    dim_date["month_name"] = dim_date["date"].dt.strftime("%B")
    dim_date["day_of_week"] = dim_date["date"].dt.day_name()
    dim_date["is_weekend"] = dim_date["date"].dt.dayofweek >= 5
    dim_date["date"] = dim_date["date"].dt.strftime("%Y-%m-%d")
    return dim_date


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    nav_df = clean_nav_history()
    tx_df = clean_investor_transactions()
    perf_df = clean_scheme_performance()
    other_tables = clean_remaining_datasets()
    dim_date_df = build_dim_date(nav_df)

    print(f"clean_nav.csv: {nav_df.shape}")
    print(f"clean_transactions.csv: {tx_df.shape}")
    print(f"clean_performance.csv: {perf_df.shape}")
    print(f"Negative Sharpe count: {perf_df['is_negative_sharpe'].sum()}")
    print(f"Expense ratio out of [0.1, 2.5]: {(~perf_df['expense_ratio_in_range']).sum()}")

    engine = create_engine(f"sqlite:///{DB_PATH}")
    tables = {
        "dim_fund": other_tables["dim_fund"],
        "dim_date": dim_date_df,
        "fact_nav": nav_df,
        "fact_transactions": tx_df,
        "fact_performance": perf_df,
        "fact_aum": other_tables["fact_aum"],
        "fact_sip_industry": other_tables["fact_sip_industry"],
        "fact_category_inflows": other_tables["fact_category_inflows"],
        "fact_industry_folios": other_tables["fact_industry_folios"],
        "fact_portfolio": other_tables["fact_portfolio"],
        "fact_benchmark_indices": other_tables["fact_benchmark_indices"],
    }
    for name, df in tables.items():
        df.to_sql(name, engine, if_exists="replace", index=False)
        print(f"Loaded table {name}: {df.shape}")


if __name__ == "__main__":
    main()
