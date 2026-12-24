"""Execute analytical SQL queries against bluestock_mf.db."""

from pathlib import Path
import sqlite3
import pandas as pd

DB_PATH = Path("bluestock_mf.db")
QUERIES_PATH = Path("sql/queries.sql")
REPORT_PATH = Path("reports/sql_query_results.md")

QUERY_TITLES = [
    "1. Top 5 funds by AUM",
    "2. Average NAV per month per scheme (first 10 rows shown)",
    "3. SIP inflow YoY growth (last 12 rows shown)",
    "4. Transactions by state",
    "5. Funds with expense_ratio_pct < 1.0",
    "6. Category-wise average Sharpe, 3yr return & max drawdown",
    "7. T30 vs B30 city-tier breakdown",
    "8. Top sectors in equity portfolios",
    "9. KYC pending rate by state",
    "10. AMC scheme count & latest AUM",
]


def main() -> None:
    sql_text = QUERIES_PATH.read_text(encoding="utf-8")
    queries = [q.strip() for q in sql_text.split(";") if q.strip()]

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# SQL Query Results - Bluestock Mutual Fund Analytics\n"]
    lines.append(f"Executed `{len(queries)}` queries from `sql/queries.sql` against `{DB_PATH}`.\n")

    with sqlite3.connect(DB_PATH) as conn:
        for title, query in zip(QUERY_TITLES, queries):
            df = pd.read_sql_query(query, conn)
            lines.append(f"\n## {title}\n")
            lines.append(f"- **Total rows returned:** `{len(df)}`\n\n")
            if title.startswith("2."):
                preview = df.head(10)
            elif title.startswith("3."):
                preview = df.tail(12)
            else:
                preview = df
            lines.append("```text\n")
            lines.append(preview.to_string(index=False))
            lines.append("\n```\n")
            print(f"{title} -> {len(df)} rows")

    REPORT_PATH.write_text("".join(lines), encoding="utf-8")
    print(f"\nSaved query results log to {REPORT_PATH}")


if __name__ == "__main__":
    main()
