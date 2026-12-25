# SQL

- `schema.sql`: star schema with two dimension tables and nine fact tables. `scripts/load_db.py` uses it for SQLite, and `scripts/load_postgres.py` translates it for PostgreSQL.
- `queries.sql`: ten analytical queries for SQLite. Run with `python scripts/run_queries.py`; results are in [`sql_query_results.md`](../reports/sql_query_results.md).
- `postgres_queries.sql`: six business questions using CTEs, window functions and percentiles. Results are in [`postgres_query_results.md`](../reports/postgres_query_results.md).
