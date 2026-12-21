# Data Dictionary — Bluestock Mutual Fund Analytics

All cleaned CSVs are stored in `data/processed/` and loaded into `bluestock_mf.db` (SQLite star schema defined in `sql/schema.sql`).

## 1. `dim_fund` (`clean_fund_master.csv`)
- **Source:** `01_fund_master.csv` (40 rows)
- **Columns:**
  - `amfi_code` (`INTEGER`, PK): Unique 6-digit AMFI scheme code
  - `fund_house` (`TEXT`): Asset Management Company (AMC) name
  - `scheme_name` (`TEXT`): Full mutual fund scheme name
  - `category` (`TEXT`): Broad asset class (`Equity`, `Debt`)
  - `sub_category` (`TEXT`): SEBI sub-category (`Large Cap`, `Mid Cap`, `Small Cap`, `Liquid`, etc.)
  - `plan` (`TEXT`): Plan type (`Regular`, `Direct`)
  - `launch_date` (`TEXT`, `YYYY-MM-DD`): Scheme inception date
  - `benchmark` (`TEXT`): Benchmark index name
  - `expense_ratio_pct` (`REAL`): Annual expense ratio (%)
  - `exit_load_pct` (`REAL`): Exit load (%)
  - `min_sip_amount` (`INTEGER`): Minimum SIP amount (INR)
  - `min_lumpsum_amount` (`INTEGER`): Minimum lumpsum amount (INR)
  - `fund_manager` (`TEXT`): Fund manager name
  - `risk_category` (`TEXT`): Risk grade (`Low`, `Moderate`, `Moderately High`, `High`, `Very High`)
  - `sebi_category_code` (`TEXT`): SEBI category identifier

## 2. `dim_date` (Derived)
- **Source:** Derived from `clean_nav.csv` calendar range (1,608 rows)
- **Columns:**
  - `date` (`TEXT`, PK, `YYYY-MM-DD`): Calendar date
  - `year`, `quarter`, `month` (`INTEGER`): Calendar components
  - `month_name`, `day_of_week` (`TEXT`): Human-readable month and weekday
  - `is_weekend` (`INTEGER`): `1` if Saturday/Sunday, `0` otherwise

## 3. `fact_nav` (`clean_nav.csv`)
- **Source:** `02_nav_history.csv` (64,320 rows after daily calendar reindexing & `ffill` for holidays/weekends)
- **Columns:**
  - `amfi_code` (`INTEGER`, FK -> `dim_fund.amfi_code`): Scheme code
  - `date` (`TEXT`, FK -> `dim_date.date`): Valuation date (`YYYY-MM-DD`)
  - `nav` (`REAL`): Net Asset Value (INR, validated `> 0`)

## 4. `fact_transactions` (`clean_transactions.csv`)
- **Source:** `08_investor_transactions.csv` (32,778 rows)
- **Columns:**
  - `investor_id` (`TEXT`): Anonymized investor ID
  - `transaction_date` (`TEXT`, `YYYY-MM-DD`): Transaction date
  - `amfi_code` (`INTEGER`, FK -> `dim_fund.amfi_code`): Scheme code
  - `transaction_type` (`TEXT`): Standardised (`SIP`, `Lumpsum`, `Redemption`)
  - `amount_inr` (`INTEGER`): Transaction amount in INR (validated `> 0`)
  - `state`, `city`, `city_tier` (`TEXT`): Investor geography (`T30`/`B30` or tier)
  - `age_group`, `gender` (`TEXT`): Investor demographics
  - `annual_income_lakh` (`REAL`): Annual income in INR Lakhs
  - `payment_mode` (`TEXT`): Payment method (`UPI`, `Mandate`, `NetBanking`, `Cheque`, etc.)
  - `kyc_status` (`TEXT`): KYC verification status

## 5. `fact_performance` (`clean_performance.csv`)
- **Source:** `07_scheme_performance.csv` (40 rows)
- **Columns:**
  - `amfi_code` (`INTEGER`, PK, FK -> `dim_fund.amfi_code`): Scheme code
  - `scheme_name`, `fund_house`, `category`, `plan` (`TEXT`): Scheme metadata
  - `return_1yr_pct`, `return_3yr_pct`, `return_5yr_pct`, `benchmark_3yr_pct` (`REAL`): Trailing returns (%)
  - `alpha`, `beta`, `sharpe_ratio`, `sortino_ratio` (`REAL`): Risk-adjusted metrics
  - `std_dev_ann_pct`, `max_drawdown_pct` (`REAL`): Volatility and drawdown (%)
  - `aum_crore` (`INTEGER`): Scheme AUM in INR Crore
  - `expense_ratio_pct` (`REAL`): Expense ratio (%)
  - `morningstar_rating` (`INTEGER`): Star rating
  - `risk_grade` (`TEXT`): Risk classification
  - `is_negative_sharpe` (`INTEGER`): Flag (`1` if `sharpe_ratio < 0`, else `0`)
  - `expense_ratio_in_range` (`INTEGER`): Flag (`1` if `0.1 <= expense_ratio_pct <= 2.5`, else `0`)

## 6. `fact_aum` (`clean_aum_by_fund_house.csv`)
- **Source:** `03_aum_by_fund_house.csv` (90 rows)
- **Columns:** `date` (`TEXT`), `fund_house` (`TEXT`), `aum_lakh_crore` (`REAL`), `aum_crore` (`INTEGER`), `num_schemes` (`INTEGER`)

## 7. `fact_sip_industry` (`clean_monthly_sip_inflows.csv`)
- **Source:** `04_monthly_sip_inflows.csv` (48 rows)
- **Columns:** `month` (`TEXT`), `sip_inflow_crore` (`INTEGER`), `active_sip_accounts_crore` (`REAL`), `new_sip_accounts_lakh` (`REAL`), `sip_aum_lakh_crore` (`REAL`), `yoy_growth_pct` (`REAL`)

## 8. `fact_category_inflows` (`clean_category_inflows.csv`)
- **Source:** `05_category_inflows.csv` (144 rows)
- **Columns:** `month` (`TEXT`), `category` (`TEXT`), `net_inflow_crore` (`REAL`)

## 9. `fact_industry_folios` (`clean_industry_folio_count.csv`)
- **Source:** `06_industry_folio_count.csv` (21 rows)
- **Columns:** `month` (`TEXT`), `total_folios_crore`, `equity_folios_crore`, `debt_folios_crore`, `hybrid_folios_crore`, `others_folios_crore` (`REAL`)

## 10. `fact_portfolio` (`clean_portfolio_holdings.csv`)
- **Source:** `09_portfolio_holdings.csv` (322 rows)
- **Columns:** `amfi_code` (`INTEGER`), `stock_symbol`, `stock_name`, `sector` (`TEXT`), `weight_pct`, `market_value_cr`, `current_price_inr` (`REAL`), `portfolio_date` (`TEXT`)

## 11. `fact_benchmark_indices` (`clean_benchmark_indices.csv`)
- **Source:** `10_benchmark_indices.csv` (8,050 rows)
- **Columns:** `date` (`TEXT`), `index_name` (`TEXT`), `close_value` (`REAL`)
