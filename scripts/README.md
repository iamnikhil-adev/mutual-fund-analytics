# Scripts

Run these from the project folder. `python run_pipeline.py` runs the first two groups in order.

| Group | Scripts |
|---|---|
| Ingest, clean, load | `etl_pipeline.py` runs `data_ingestion.py`, `clean_nav.py`, `clean_performance.py`, `clean_transactions.py`, `clean_reference_data.py` and `load_db.py`. The cleaning scripts share the summary in `cleaning_log.py` |
| Analyse | `compute_day4_metrics.py` (full-window metrics), `compute_metrics.py` (CAGR, alpha, beta, scorecard), `compute_day5_cohorts.py`, `compute_day6_analytics.py` (VaR, SIP gaps, HHI), `detect_anomalies.py`, `monte_carlo.py`, `portfolio_optimization.py`, `risk_model.py`, `run_queries.py`, `weekly_report.py` |
| Recommend | `recommender.py` |
| Live data and scheduling | `live_nav_fetch.py`, `schedule_tasks.ps1` |
| PostgreSQL | `load_postgres.py` |
| Notebooks, charts and report | `build_notebooks.py`, `build_eda_notebook.py`, `build_day4_charts.py`, `build_final_report.py` |

Emailing the weekly summary needs `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD` and `REPORT_TO` as environment variables.
