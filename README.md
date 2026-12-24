# Bluestock Mutual Fund Analytics Capstone

End-to-end mutual fund analytics pipeline covering AMFI/NAV ingestion, SQLite star-schema storage, EDA, risk/performance metrics, cohort/SIP analysis, and a 4-page Power BI dashboard.

## Repository Layout
- `scripts/` — ETL (`etl_pipeline.py`), NAV fetcher, cleaners, DB loader, Day 4/5 metrics, and recommender
- `sql/` — `schema.sql` and `queries.sql`
- `notebooks/` — Exploratory and analytical Jupyter notebooks
- `data/` — `raw/` inputs and `processed/` CSVs (`bluestock_mf.db` is excluded via `.gitignore`)
- `dashboard/` — `bluestock_mf_dashboard.pbix` and exported page screenshots
- `reports/` — `data_dictionary.md`, SQL query outputs, charts, `Final_Report.pdf`, and `Presentation.pptx`

## Setup & Execution
1. Install dependencies: `pip install -r requirements.txt`
2. Run ETL pipeline: `python scripts/etl_pipeline.py`
3. Run master pipeline: `python run_pipeline.py --skip-etl`
4. Open `dashboard/bluestock_mf_dashboard.pbix` in Power BI Desktop

## Release
Tagged as `v1.0` upon final submission.

