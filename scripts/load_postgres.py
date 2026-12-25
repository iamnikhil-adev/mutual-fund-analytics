"""Copy the SQLite database into PostgreSQL and answer the questions in sql/postgres_queries.sql.

Uses DATABASE_URL when set, otherwise the local database from docker-compose.yml.
Only the project's own tables are replaced.
"""

import os
import re
import sqlite3
from pathlib import Path

import pandas as pd
import psycopg

ROOT = Path(__file__).resolve().parent.parent
URL = os.environ.get("DATABASE_URL", f"postgresql://bluestock:{os.environ.get('POSTGRES_PASSWORD', 'local_dev_only')}@127.0.0.1:5433/bluestock_mf")
REPORT = ROOT / "reports" / "postgres_query_results.md"


def postgres_schema() -> str:
    """Translate sql/schema.sql so both databases share one definition."""
    sql = (ROOT / "sql/schema.sql").read_text(encoding="utf-8")
    sql = re.sub(r"PRAGMA[^;]*;", "", sql)
    sql = sql.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "INTEGER PRIMARY KEY")
    return re.sub(r"\bREAL\b", "DOUBLE PRECISION", sql)


def main() -> None:
    schema = postgres_schema()
    tables = re.findall(r"CREATE TABLE IF NOT EXISTS (\w+)", schema)
    with sqlite3.connect(f"file:{(ROOT / 'bluestock_mf.db').as_posix()}?mode=ro", uri=True) as lite, psycopg.connect(URL) as pg:
        pg.execute(f"DROP TABLE IF EXISTS {', '.join(reversed(tables))} CASCADE")
        pg.execute(schema)
        for table in tables:
            rows = lite.execute(f"SELECT * FROM {table}")
            columns = ", ".join(c[0] for c in rows.description)
            with pg.cursor().copy(f"COPY {table} ({columns}) FROM STDIN") as copy:
                for row in rows:
                    copy.write_row(row)
            count = pg.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            expected = lite.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            if count != expected:
                raise RuntimeError(f"{table}: {count} rows in PostgreSQL, {expected} in SQLite")
            print(f"{table:24s} {count:>7,} rows")

        questions = re.split(r"^-- (Q\d+\. .+)$", (ROOT / "sql/postgres_queries.sql").read_text(encoding="utf-8"), flags=re.M)[1:]
        version = pg.execute("SHOW server_version").fetchone()[0]
        parts = [f"# PostgreSQL Query Results\n\nRun on PostgreSQL {version} with `python scripts/load_postgres.py`.\n"]
        for title, sql in zip(questions[::2], questions[1::2]):
            result = pg.execute(sql)
            table = pd.DataFrame(result.fetchall(), columns=[c.name for c in result.description])
            parts.append(f"\n## {title}\n\n```text\n{table.to_string(index=False)}\n```\n")
            print(f"{title} -> {len(table)} rows")
    REPORT.write_text("".join(parts), encoding="utf-8")
    print(f"Saved {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
