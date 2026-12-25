<img src="assets/bluestock-logo.png" alt="Bluestock logo" width="90">

# Mutual Fund Analytics Platform

Data Analyst Internship project for Bluestock Fintech. The platform turns ten raw mutual fund datasets into a tested database, risk-adjusted fund rankings, an interactive dashboard, a web app and an API.

NAV and investor data are simulated, as stated in the project brief. Nothing here is investment advice.

## Main results
- **Mirae Asset Large Cap** ranks first of 40 schemes on risk-adjusted return, under two scoring methods.
- Tracked AUM of ten fund houses grew **108%** between March 2022 and December 2025, to ₹62.74 lakh crore.
- Small-cap funds carry the most tail risk: their average one-day VaR is **1.8 times** that of large caps.
- Only **1 of the 40** supplied scheme codes matches its real fund on mfapi.in, so live data is matched by name and no ranking uses it.

Read the full [report](reports/Final_Report.pdf) or the [presentation](reports/Presentation.pptx).

![Dashboard: Industry Overview](dashboard/page1_industry_overview.png)

## Quick start
Built and tested with Python 3.14.

```
pip install -r requirements.txt
python run_pipeline.py
```

This rebuilds everything from `data/raw`: cleaned files, database, metrics, charts and SQL results. Add `--skip-etl` to keep the existing database.

## Use the results
| To | Run |
|---|---|
| Get fund recommendations | `python scripts/recommender.py --risk Moderate` |
| Open the web app | `streamlit run app/streamlit_app.py` |
| Start the JSON API | `python api/app.py`, then open http://127.0.0.1:5000/ |
| Load PostgreSQL and run its queries | `docker compose up -d`, then `python scripts/load_postgres.py` |
| Build the weekly summary | `python scripts/weekly_report.py` (add `--send` to email it) |
| Schedule the 8 PM NAV fetch | `.\scripts\schedule_tasks.ps1` (preview with `-WhatIf`) |
| Rebuild the notebooks | `python scripts/build_notebooks.py` and `python scripts/build_eda_notebook.py`, then `jupyter nbconvert --to notebook --execute --inplace notebooks/*.ipynb` |
| Rebuild the PDF report | `python scripts/build_final_report.py` (needs Edge or Chrome) |
| Run the tests | `python -m pytest` |

**Power BI:** open `dashboard/bluestock_mf_dashboard.pbix`. On another computer, set the data folder first: Transform data > Edit parameters > `DataFolder`, then Refresh.

## Folders
| Folder | Contents |
|---|---|
| [`data`](data) | Raw datasets and processed files |
| [`scripts`](scripts) | Pipeline, metrics, forecasting and report code |
| [`sql`](sql) | Database schema and queries for SQLite and PostgreSQL |
| [`notebooks`](notebooks) | Five executed notebooks, from ingestion to advanced analytics |
| [`dashboard`](dashboard) | Power BI file, PDF export and page images |
| [`reports`](reports) | Report, presentation, charts, data dictionary and SQL results |
| [`app`](app), [`api`](api) | Streamlit web app and Flask API |
| [`tests`](tests) | Checks for formulas and API responses |

`bluestock_mf.db` is built by the pipeline and is not stored in Git. Run `python run_pipeline.py` once to create it.
