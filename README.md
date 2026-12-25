<img src="assets/bluestock-logo.png" alt="Bluestock logo" width="90">

# Mutual Fund Analytics Platform

A Data Analyst Internship project for Bluestock Fintech. It takes ten raw mutual fund datasets through cleaning, a star-schema database and risk analysis, and presents the results in a Power BI dashboard, a web app, an API and a report.

| 87,533 | 40 | 10 | 11 | 27 | 20 |
|:---:|:---:|:---:|:---:|:---:|:---:|
| raw data rows | fund schemes | fund houses | database tables | charts | automated tests |

**Read:** [Final report](reports/Final_Report.pdf) · [Presentation](reports/Presentation.pptx) · [Dashboard PDF](dashboard/Dashboard.pdf) · [Data dictionary](reports/data_dictionary.md)

> [!NOTE]
> NAV history is simulated from real starting values, and investor transactions are synthetic, as stated in the project brief. The results show the method. They are not investment advice.

**Contents:** [Problem](#the-problem) · [Results](#main-results) · [Dashboard](#dashboard) · [Architecture](#architecture) · [Setup](#setup) · [Usage](#usage) · [Pipeline](#how-the-pipeline-works) · [Database](#database) · [Metrics](#how-funds-are-measured) · [Files](#files) · [Brief checklist](#what-the-brief-asked-for) · [Limitations](#limitations)

## The problem

India's mutual fund industry manages over ₹81 lakh crore across 1,908 schemes, but its data is scattered across many sources and formats. The brief sets five problems to solve.

| Problem | What this project does |
|---|---|
| Data is fragmented | One pipeline loads all ten datasets into one database |
| Funds are hard to compare | Every scheme gets the same risk and return measures, and one score out of 100 |
| Benchmarks are not tracked | Alpha, beta, tracking error and rolling 3-month alpha against Nifty 100 |
| Investor behaviour is unclear | Analysis by age, state and city tier, with cohorts and SIP gaps |
| Reporting is slow | An interactive dashboard that refreshes from the pipeline output |

## Main results

### Highest-scoring funds

| Rank | Fund | Score | 3-year CAGR | Sharpe | Max drawdown | Expense ratio |
|:---:|---|---:|---:|---:|---:|---:|
| 1 | Mirae Asset Large Cap | 84.8 | 31.5% | 1.60 | −11.3% | 1.46% |
| 2 | HDFC Mid-Cap Opportunities | 82.3 | 33.8% | 1.20 | −16.2% | 1.38% |
| 3 | ICICI Pru Midcap | 82.3 | 29.7% | 1.33 | −18.2% | 1.36% |
| 4 | Kotak Flexicap | 79.8 | 25.4% | 1.43 | −13.0% | 1.45% |
| 5 | Axis Midcap | 77.0 | 36.2% | 1.07 | −21.0% | 1.38% |

All five are Regular plans. Full list: [`fund_scorecard.csv`](data/processed/fund_scorecard.csv).

### What the data shows

- **Assets more than doubled.** AUM of the ten tracked fund houses grew 108%, from ₹30.18 lakh crore in March 2022 to ₹62.74 lakh crore in December 2025. SBI, ICICI Prudential and HDFC hold 52% of it.
- **SIP inflow reached a record.** It rose from ₹11,517 crore in January 2022 to ₹31,002 crore in December 2025, 2.7 times as much.
- **Small caps carry the most tail risk.** Their average one-day VaR is 1.8 times that of large caps.
- **Most SIP investors are irregular.** Of 1,362 investors with six or more SIPs, only 2.2% average 35 days or less between them.
- **The supplied scheme codes are not real identifiers.** Only 1 of 40 matches its fund on mfapi.in, so live data is matched by name and no ranking uses it.

| | |
|:---:|:---:|
| ![Monthly SIP inflow rising from 11,517 to 31,002 crore rupees](reports/charts/05_monthly_sip_inflows.png) | ![Annual return against volatility for 40 schemes, coloured by Sharpe ratio](reports/charts/18_day4_efficient_frontier.png) |
| Monthly SIP inflow, 2022 to 2025 | Return against risk, all 40 schemes |
| ![Top five funds against Nifty 50 and Nifty 100 over three years](reports/charts/benchmark_chart.png) | ![Five-year NAV projection with uncertainty bands](reports/charts/monte_carlo_projection.png) |
| Top five funds against Nifty 50 and Nifty 100 | Five-year projection from 10,000 simulated paths |

## Dashboard

Four report pages plus a drill-through page. Every report page has at least two slicers.

| Industry Overview | Fund Performance |
|:---:|:---:|
| ![Industry Overview page](dashboard/page1_industry_overview.png) | ![Fund Performance page](dashboard/page2_fund_performance.png) |
| **Investor Analytics** | **SIP and Market Trends** |
| ![Investor Analytics page](dashboard/page3_investor_analytics.png) | ![SIP and Market Trends page](dashboard/page4_sip_market_trends.png) |

**To open it:**
1. Install [Power BI Desktop](https://powerbi.microsoft.com/desktop/) (Windows, free).
2. Open `dashboard/bluestock_mf_dashboard.pbix`.
3. To refresh it on your computer, go to **Transform data > Edit parameters**, set `DataFolder` to the full path of this project's `data/processed` folder, then select **Refresh**.

To see one fund in detail, right-click it in the scorecard and choose **Drill through > Fund Detail**. Without Power BI, open the [PDF export](dashboard/Dashboard.pdf).

## Architecture

The project follows the brief's five layers: extract, transform, load, analyse and visualise.

![Five layers: extract from CSV files and mfapi.in, transform with Pandas, load into CSV files, SQLite and PostgreSQL, analyse, and visualise in the dashboard, app, API and report](assets/diagrams/architecture.png)

The analysis scripts, dashboard and web app read the processed files. The SQL queries, PostgreSQL loader and most API endpoints read the SQLite database.

**Built with:** Python 3.14, Pandas, NumPy, SciPy, scikit-learn, Matplotlib, Seaborn, Plotly, SQLite, PostgreSQL 17, Flask, Streamlit and Power BI.

## Setup

You need Python 3.14, the version this was built and tested with, and Git.

**1. Get the project**

```
git clone https://github.com/iamnikhil-adev/mutual-fund-analytics.git
cd mutual-fund-analytics
```

**2. Create a virtual environment**

| Windows (PowerShell) | macOS or Linux |
|---|---|
| `python -m venv .venv` | `python3 -m venv .venv` |
| `.venv\Scripts\Activate.ps1` | `source .venv/bin/activate` |

**3. Install the packages and run the pipeline**

```
pip install -r requirements.txt
python run_pipeline.py
```

The pipeline takes about a minute. It creates `bluestock_mf.db`, which is not stored in Git, so run it before the app, the API or the tests.

**4. Check that it worked**

```
python -m pytest
```

You should see `20 passed`.

## Usage

| To | Run |
|---|---|
| Run the ETL and all analysis | `python run_pipeline.py` |
| Run only the ETL | `python scripts/etl_pipeline.py` |
| Run only the analysis | `python run_pipeline.py --skip-etl` |
| Get fund recommendations | `python scripts/recommender.py --risk Moderate` |
| Open the web app | `streamlit run app/streamlit_app.py` |
| Start the API | `python api/app.py`, then open http://127.0.0.1:5000 |
| Fetch live NAV | `python scripts/live_nav_fetch.py` |
| Use PostgreSQL (needs Docker) | `docker compose up -d`, then `python scripts/load_postgres.py` |
| Build the weekly summary | `python scripts/weekly_report.py` |
| Rebuild the PDF report | `python scripts/build_final_report.py` (needs Edge or Chrome) |

### Web app

![Streamlit web app showing the Industry tab](assets/web_app.png)

### API

| Endpoint | Returns |
|---|---|
| `/api/funds?category=Equity` | Schemes, filtered by `category` or `fund_house` |
| `/api/funds/148567` | One scheme with its metrics and rank |
| `/api/funds/148567/nav?start=2026-01-01` | Daily NAV between two dates |
| `/api/recommend?risk=Moderate&top=3` | Best funds for a risk appetite |
| `/api/sip-trend` | Monthly SIP inflow and growth |

## How the pipeline works

`run_pipeline.py` runs every step in order and stops at the first error.

![Pipeline flow: read ten raw files, clean four groups, load SQLite, then run metrics, cohorts, projections and queries](assets/diagrams/pipeline.png)

## Database

A star schema with two dimension tables and nine fact tables. The full definition is in [`schema.sql`](sql/schema.sql).

![Star schema: dim_fund links to NAV, transactions, performance and portfolio tables, and dim_date links to NAV](assets/diagrams/database.png)

| Raw file | Table | Rows |
|---|---|---:|
| `01_fund_master` | `dim_fund` | 40 |
| `02_nav_history` | `fact_nav` | 46,000 |
| `03_aum_by_fund_house` | `fact_aum` | 90 |
| `04_monthly_sip_inflows` | `fact_sip_industry` | 48 |
| `05_category_inflows` | `fact_category_inflows` | 144 |
| `06_industry_folio_count` | `fact_folio_count` | 21 |
| `07_scheme_performance` | `fact_performance` | 40 |
| `08_investor_transactions` | `fact_transactions` | 32,778 |
| `09_portfolio_holdings` | `fact_portfolio` | 322 |
| `10_benchmark_indices` | `fact_benchmarks` | 8,050 |
| Generated | `dim_date` | 1,608 |

The analysis scripts add three result tables. Query outputs: [ten SQLite queries](reports/sql_query_results.md) and [six PostgreSQL questions](reports/postgres_query_results.md).

## How funds are measured

| Measure | Calculation | What it tells you |
|---|---|---|
| CAGR | (end NAV ÷ start NAV)^(252 ÷ trading days) − 1 | Growth per year |
| Sharpe | (CAGR − 6.5%) ÷ annual volatility | Return for each unit of risk |
| Sortino | (CAGR − 6.5%) ÷ volatility of negative-return days | Return for each unit of downside risk |
| Alpha, beta | Regression of daily returns on Nifty 100 | Return beyond the market, and sensitivity to it |
| Rolling alpha | The same regression on each 63-trading-day window ([chart](reports/charts/rolling_alpha_chart.png)) | Whether alpha holds up over time |
| Max drawdown | Largest fall from a peak | Worst loss an investor could have seen |
| VaR, CVaR (95%) | 5th percentile of daily returns, and the average beyond it | Size of a bad day |
| Sector HHI | Sum of squared sector weights | How concentrated a fund is |

The 6.5% risk-free rate comes from the brief. The score ranks every fund on five measures and combines the ranks:

<img src="assets/diagrams/scoring.png" alt="Score weights: 3-year CAGR 30%, Sharpe 25%, alpha 20%, expense ratio 15%, max drawdown 10%" width="560">

The recommender never offers a fund above the investor's risk appetite:

![Recommender flow: match risk appetite to risk grades, sort by Sharpe ratio, show the top three and warn if Sharpe is below zero](assets/diagrams/recommender.png)

For a Moderate investor it returns Mirae Asset Large Cap (1.60), SBI Bluechip (1.33) and Nippon India Large Cap (1.18).

## Files

```
mutual-fund-analytics/
├── run_pipeline.py          Runs everything in order
├── requirements.txt         Python packages
├── docker-compose.yml       Optional PostgreSQL
├── data/
│   ├── raw/                 Ten supplied datasets and live NAV files
│   └── processed/           Cleaned data and results
├── scripts/                 ETL, metrics, forecasting and report code
├── sql/                     Schema and queries
├── notebooks/               Five executed notebooks
├── dashboard/               Power BI file, PDF and page images
├── app/                     Streamlit web app
├── api/                     Flask API
├── reports/                 Report, slides, charts and data dictionary
└── tests/                   Formula and API checks
```

| Notebook | Covers |
|---|---|
| [01 Data ingestion](notebooks/01_data_ingestion.ipynb) | Loading, structure and scheme code checks |
| [02 Data cleaning](notebooks/02_data_cleaning.ipynb) | Cleaning rules and database row counts |
| [03 EDA](notebooks/03_eda_analysis.ipynb) | Sixteen charts and ten findings |
| [04 Performance](notebooks/04_performance_analytics.ipynb) | Returns, risk metrics and the scorecard |
| [05 Advanced analytics](notebooks/05_advanced_analytics.ipynb) | VaR, cohorts, concentration, projection and portfolios |

Each folder has its own README with file-by-file details: [data](data), [scripts](scripts), [sql](sql), [notebooks](notebooks), [dashboard](dashboard), [reports](reports).

## What the brief asked for

| Deliverable | Where |
|---|---|
| D1. ETL pipeline | [`scripts/etl_pipeline.py`](scripts/etl_pipeline.py) |
| D2. SQLite database | Built by the pipeline from [`schema.sql`](sql/schema.sql) |
| D3. EDA notebook | [`03_eda_analysis.ipynb`](notebooks/03_eda_analysis.ipynb) |
| D4. Performance metrics | [`04_performance_analytics.ipynb`](notebooks/04_performance_analytics.ipynb) and [CSV results](data/processed) |
| D5. Interactive dashboard | [`bluestock_mf_dashboard.pbix`](dashboard/bluestock_mf_dashboard.pbix) |
| D6. Advanced analytics | [`05_advanced_analytics.ipynb`](notebooks/05_advanced_analytics.ipynb) |
| D7. Report and slides | [`Final_Report.pdf`](reports/Final_Report.pdf), [`Presentation.pptx`](reports/Presentation.pptx) |

| Optional bonus | Where |
|---|---|
| Streamlit web app | [`app/streamlit_app.py`](app/streamlit_app.py) |
| Five-year Monte Carlo projection | [`scripts/monte_carlo.py`](scripts/monte_carlo.py) |
| Efficient frontier for five funds | [`scripts/portfolio_optimization.py`](scripts/portfolio_optimization.py) |
| Weekly HTML summary | [`scripts/weekly_report.py`](scripts/weekly_report.py), [latest output](reports/weekly_summary.html) |
| Weekday 8 PM NAV fetch | [`scripts/schedule_tasks.ps1`](scripts/schedule_tasks.ps1), included but switched off |

## Limitations

- **The NAV data is simulated.** Daily returns of the 40 schemes have an average correlation of 0.00. Six real large-cap funds average 0.97 over the same period.
- **Alpha and beta are not usable.** Nifty 100 explains at most 0.3% of any scheme's daily movement, because the series were simulated separately.
- **There is no 5-year CAGR.** The data covers 1,150 trading days, about 4.4 years.
- **The projection and portfolio results are optimistic.** They assume the simulated returns continue and that funds move independently.
- **The industry totals differ from the brief.** The dataset covers ten fund houses (₹62.74 lakh crore, 1,522 schemes), not the whole industry.

## Data sources

AMFI India, NSE, BSE and [mfapi.in](https://www.mfapi.in/), supplied as prepared datasets with the project brief. For learning use only.

**Author:** Nikhil Chandwani, Data Analyst Intern
