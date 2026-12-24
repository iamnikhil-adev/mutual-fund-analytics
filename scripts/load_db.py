"""Load cleaned mutual fund CSVs into the SQLite database bluestock_mf.db."""

from pathlib import Path
import sqlite3
import pandas as pd
from sqlalchemy import create_engine, text

PROCESSED_DIR = Path("data/processed")
SCHEMA_PATH = Path("sql/schema.sql")
DB_PATH = Path("bluestock_mf.db")


def build_dim_date(nav_df: pd.DataFrame) -> pd.DataFrame:
    dates = pd.date_range(
        pd.to_datetime(nav_df["date"]).min(),
        pd.to_datetime(nav_df["date"]).max(),
        freq="D",
    )
    dim_date = pd.DataFrame({"date": dates})
    dim_date["date_id"] = dim_date["date"].dt.strftime("%Y%m%d")
    dim_date["year"] = dim_date["date"].dt.year
    dim_date["month"] = dim_date["date"].dt.month
    dim_date["quarter"] = dim_date["date"].dt.quarter
    dim_date["is_weekday"] = (dim_date["date"].dt.day_of_week < 5).astype(int)
    dim_date["date"] = dim_date["date"].dt.strftime("%Y-%m-%d")
    return dim_date[["date_id", "date", "year", "month", "quarter", "is_weekday"]]


def main() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    # Create schema with PKs, FKs, CHECK constraints, and indexes
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript(schema_sql)

    engine = create_engine(f"sqlite:///{DB_PATH.as_posix()}")

    # Read cleaned CSVs
    dim_fund = pd.read_csv(PROCESSED_DIR / "clean_fund_master.csv")
    dim_fund["amfi_code"] = dim_fund["amfi_code"].astype(str).str.strip()

    fact_nav = pd.read_csv(PROCESSED_DIR / "clean_nav.csv")
    fact_nav["amfi_code"] = fact_nav["amfi_code"].astype(str).str.strip()
    fact_nav["date"] = pd.to_datetime(fact_nav["date"]).dt.strftime("%Y-%m-%d")

    dim_date = build_dim_date(fact_nav)

    fact_transactions = pd.read_csv(PROCESSED_DIR / "clean_transactions.csv")
    fact_transactions["amfi_code"] = fact_transactions["amfi_code"].astype(str).str.strip()
    fact_transactions["transaction_date"] = pd.to_datetime(
        fact_transactions["transaction_date"]
    ).dt.strftime("%Y-%m-%d")

    fact_performance = pd.read_csv(PROCESSED_DIR / "clean_performance.csv")
    fact_performance["amfi_code"] = fact_performance["amfi_code"].astype(str).str.strip()
    fact_performance["is_negative_sharpe"] = fact_performance["is_negative_sharpe"].astype(int)
    fact_performance["expense_ratio_flag"] = fact_performance["expense_ratio_flag"].astype(int)

    fact_portfolio = pd.read_csv(PROCESSED_DIR / "clean_portfolio_holdings.csv")
    fact_portfolio["amfi_code"] = fact_portfolio["amfi_code"].astype(str).str.strip()
    fact_portfolio["portfolio_date"] = pd.to_datetime(
        fact_portfolio["portfolio_date"]
    ).dt.strftime("%Y-%m-%d")

    fact_aum = pd.read_csv(PROCESSED_DIR / "clean_aum_by_fund_house.csv")
    fact_aum["date"] = pd.to_datetime(fact_aum["date"]).dt.strftime("%Y-%m-%d")

    fact_sip_industry = pd.read_csv(PROCESSED_DIR / "clean_monthly_sip_inflows.csv")
    fact_sip_industry["month"] = pd.to_datetime(fact_sip_industry["month"]).dt.strftime("%Y-%m-%d")

    fact_category_inflows = pd.read_csv(PROCESSED_DIR / "clean_category_inflows.csv")
    fact_category_inflows["month"] = pd.to_datetime(
        fact_category_inflows["month"]
    ).dt.strftime("%Y-%m-%d")

    fact_folio_count = pd.read_csv(PROCESSED_DIR / "clean_industry_folio_count.csv")
    fact_folio_count["month"] = pd.to_datetime(fact_folio_count["month"]).dt.strftime("%Y-%m-%d")

    fact_benchmarks = pd.read_csv(PROCESSED_DIR / "clean_benchmark_indices.csv")
    fact_benchmarks["date"] = pd.to_datetime(fact_benchmarks["date"]).dt.strftime("%Y-%m-%d")

    # Load tables in FK-safe order using if_exists="append" to preserve schema constraints & indexes
    load_order = [
        ("dim_fund", dim_fund),
        ("dim_date", dim_date),
        ("fact_nav", fact_nav),
        ("fact_transactions", fact_transactions),
        ("fact_performance", fact_performance),
        ("fact_portfolio", fact_portfolio),
        ("fact_aum", fact_aum),
        ("fact_sip_industry", fact_sip_industry),
        ("fact_category_inflows", fact_category_inflows),
        ("fact_folio_count", fact_folio_count),
        ("fact_benchmarks", fact_benchmarks),
    ]

    for table_name, df in load_order:
        df.to_sql(table_name, engine, if_exists="append", index=False)

    # Verify row counts
    print(f"Database rebuilt: {DB_PATH}")
    print("-" * 50)
    with engine.connect() as conn:
        for table_name, df in load_order:
            db_count = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}")).scalar()
            status = "OK" if db_count == len(df) else "MISMATCH"
            print(f"{table_name:24s} | CSV={len(df):6d} | DB={db_count:6d} | {status}")


if __name__ == "__main__":
    main()
