# Bluestock Mutual Fund Analytics - Final Report (15-20 Page Target)

1. **Executive Summary (Pages 1-2)** - Industry context (Rs. 81L Cr AUM, Rs. 31,002 Cr SIP peak, 26.12 Cr folios), ETL/SQLite/Power BI architecture, top Moderate-risk picks (Mirae Asset Large Cap, SBI Bluechip, Nippon India Large Cap).
2. **Data Sources & Schema (Pages 3-4)** - 10 AMFI/NAV/SIP/transaction/holding datasets + `mfapi.in` feeds; SQLite star schema (`sql/schema.sql`) and `reports/data_dictionary.md`.
3. **ETL Pipeline & Quality Controls (Pages 5-6)** - `scripts/etl_pipeline.py`, `pathlib.Path`, NAV publication calendar + `ffill()`, `*.db` excluded from Git.
4. **EDA Findings (Pages 7-10)** - Embed `reports/charts/01_*.png` through `15_*.png` and `notebooks/03_eda_analysis.ipynb` takeaways.
5. **Performance & Risk Analytics (Pages 11-14)** - Embed `16_*.png`-`19_*.png`, `rolling_sharpe_chart.png`, `sector_hhi.png`; worst 95% VaR scheme: `119599`; highest HHI scheme: `119092`; SIP on-track rate: `2.2%`.
6. **Dashboard Screenshots (Pages 15-17)** - Embed the 4 PNGs in `dashboard/` from `dashboard/bluestock_mf_dashboard.pbix`.
7. **Limitations & Strategic Recommendations (Pages 18-20)** - Synthetic investor transaction caveats, SEBI risk-grade mapping, SIP retention nudges for >35-day gaps, concentration caps.
