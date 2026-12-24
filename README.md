# Bluestock Mutual Fund Analytics Capstone

End-to-end mutual fund analytics pipeline covering AMFI/NAV ingestion, SQLite star-schema storage, EDA, risk/performance metrics, cohort/SIP analysis, and a 4-page Power BI dashboard[cite: 11, 13, 18, 25, 26].

## Repository Layout
- `scripts/` — ETL (`etl_pipeline.py`), NAV fetcher, cleaners, DB loader, Day 4/5 metrics, and recommender[cite: 20, 21, 24, 25, 26, 29]
- `sql/` — `schema.sql` and `queries.sql`[cite: 21, 22, 29]
- `notebooks/` — Exploratory and analytical Jupyter notebooks[cite: 23, 29]
- `data/` — `raw/` inputs and `processed/` CSVs (`bluestock_mf.db` is excluded via `.gitignore`)[cite: 29, 30]
- `dashboard/` — `bluestock_mf_dashboard.pbix` and exported page screenshots[cite: 25, 29]
- `reports/` — `data_dictionary.md`, SQL query outputs, charts, `Final_Report.pdf`, and `Presentation.pptx`[cite: 22, 27, 29]

## Setup & Execution
1. Install dependencies: `pip install -r requirements.txt`[cite: 20]
2. Run ETL pipeline: `python scripts/etl_pipeline.py`[cite: 29]
3. Run master pipeline: `python run_pipeline.py --skip-etl`[cite: 27]
4. Open `dashboard/bluestock_mf_dashboard.pbix` in Power BI Desktop[cite: 25, 29]

## Release
Tagged as `v1.0` upon final submission[cite: 27].
