# Data Dictionary — Bluestock Mutual Fund Analytics

## Overview
- **Database:** `bluestock_mf.db` (SQLite, schema defined in `sql/schema.sql`, rebuilt via `scripts/load_db.py`)
- **Total Tables:** `11` (`2` dimension tables, `6` core fact tables, `3` supporting fact tables)
- **Cleaned CSVs:** `data/processed/` (`10` cleaned CSVs)
- **Source References:** Public mutual fund and market datasets (AMFI India, `mfapi.in`, NSE/BSE indices, AMFI monthly notes). Note: `08_investor_transactions.csv` (`fact_transactions`) is **synthetically generated** investor transaction data for analytical demonstration.

---

## 1. `dim_fund` (`clean_fund_master.csv`)
| Column Name | Data Type | Key / Constraint | Description & Units | Source CSV |
| :--- | :--- | :--- | :--- | :--- |
| `amfi_code` | `TEXT` | `PRIMARY KEY` | Unique 6-digit AMFI scheme identifier | `01_fund_master.csv` |
| `fund_house` | `TEXT` | `NOT NULL` | Asset Management Company (AMC) name | `01_fund_master.csv` |
| `scheme_name` | `TEXT` | `NOT NULL` | Full mutual fund scheme name | `01_fund_master.csv` |
| `category` | `TEXT` | `NOT NULL` | Broad asset class (`Equity`, `Debt`) | `01_fund_master.csv` |
| `sub_category` | `TEXT` | `NOT NULL` | SEBI sub-category (e.g., `Large Cap`, `Mid Cap`, `Small Cap`, `Liquid`) | `01_fund_master.csv` |
| `plan` | `TEXT` | `NOT NULL` | Plan type (`Regular`, `Direct`) | `01_fund_master.csv` |
| `launch_date` | `DATE` | `NOT NULL` | Scheme inception date (`YYYY-MM-DD`) | `01_fund_master.csv` |
| `benchmark` | `TEXT` | `NOT NULL` | Benchmark index name | `01_fund_master.csv` |
| `expense_ratio_pct` | `REAL` | `NOT NULL` | Annual total expense ratio (%) | `01_fund_master.csv` |
| `exit_load_pct` | `REAL` | `NOT NULL` | Exit load penalty (%) | `01_fund_master.csv` |
| `fund_manager` | `TEXT` | `NOT NULL` | Primary fund manager name | `01_fund_master.csv` |
| `risk_category` | `TEXT` | `NOT NULL` | Risk grade (`Low`, `Moderate`, `Moderately High`, `High`, `Very High`) | `01_fund_master.csv` |
| `sebi_category_code` | `TEXT` | `NOT NULL` | SEBI category code (e.g., `EC01`, `EC02`, `DC02`) | `01_fund_master.csv` |
| `min_sip_amount` | `INTEGER` | `NOT NULL` | Minimum SIP investment (INR) | `01_fund_master.csv` |
| `min_lumpsum_amount` | `INTEGER` | `NOT NULL` | Minimum lumpsum investment (INR) | `01_fund_master.csv` |

---

## 2. `dim_date` (Derived from `clean_nav.csv`)
| Column Name | Data Type | Key / Constraint | Description & Units | Source CSV |
| :--- | :--- | :--- | :--- | :--- |
| `date_id` | `TEXT` | `PRIMARY KEY` | Date key in `YYYYMMDD` format | Derived |
| `date` | `DATE` | `NOT NULL UNIQUE` | Calendar date (`YYYY-MM-DD`) | Derived |
| `year` | `INTEGER` | `NOT NULL` | Calendar year | Derived |
| `month` | `INTEGER` | `NOT NULL` | Month number (`1–12`) | Derived |
| `quarter` | `INTEGER` | `NOT NULL` | Calendar quarter (`1–4`) | Derived |
| `is_weekday` | `INTEGER` | `NOT NULL` | `1` for Mon–Fri, `0` for Sat–Sun | Derived |

---

## 3. `fact_nav` (`clean_nav.csv`)
| Column Name | Data Type | Key / Constraint | Description & Units | Source CSV |
| :--- | :--- | :--- | :--- | :--- |
| `amfi_code` | `TEXT` | `PK`, `FK → dim_fund.amfi_code` | Unique 6-digit AMFI scheme code | `02_nav_history.csv` |
| `date` | `DATE` | `PK`, `FK → dim_date.date` | Business-day valuation date (`YYYY-MM-DD`) | `02_nav_history.csv` |
| `nav` | `REAL` | `NOT NULL CHECK (nav > 0)` | Net Asset Value per unit (INR) | `02_nav_history.csv` |
| `daily_return_pct` | `REAL` | Nullable | Daily percentage change in NAV (%) | Derived |

---

## 4. `fact_transactions` (`clean_transactions.csv`)
| Column Name | Data Type | Key / Constraint | Description & Units | Source CSV |
| :--- | :--- | :--- | :--- | :--- |
| `tx_id` | `INTEGER` | `PK AUTOINCREMENT` | Surrogate transaction ID | Derived |
| `investor_id` | `TEXT` | `NOT NULL` | Anonymized investor identifier | `08_investor_transactions.csv` |
| `transaction_date` | `DATE` | `NOT NULL` | Transaction date (`YYYY-MM-DD`) | `08_investor_transactions.csv` |
| `amfi_code` | `TEXT` | `FK → dim_fund.amfi_code` | AMFI scheme code | `08_investor_transactions.csv` |
| `transaction_type` | `TEXT` | `CHECK IN ('SIP','Lumpsum','Redemption')` | Standardised transaction type | `08_investor_transactions.csv` |
| `amount_inr` | `REAL` | `NOT NULL CHECK (amount_inr > 0)` | Transaction amount (INR) | `08_investor_transactions.csv` |
| `state` | `TEXT` | `NOT NULL` | Investor state | `08_investor_transactions.csv` |
| `city` | `TEXT` | `NOT NULL` | Investor city | `08_investor_transactions.csv` |
| `city_tier` | `TEXT` | `NOT NULL` | AMFI city tier (`T30` / `B30`) | `08_investor_transactions.csv` |
| `age_group` | `TEXT` | `NOT NULL` | Investor age bracket | `08_investor_transactions.csv` |
| `gender` | `TEXT` | `NOT NULL` | Investor gender | `08_investor_transactions.csv` |
| `annual_income_lakh` | `REAL` | `NOT NULL` | Annual income (INR Lakh) | `08_investor_transactions.csv` |
| `payment_mode` | `TEXT` | `NOT NULL` | Payment channel (`UPI`, `Mandate`, `Net Banking`, `Cheque`) | `08_investor_transactions.csv` |
| `kyc_status` | `TEXT` | `NOT NULL` | KYC status (`Verified`, `Pending`) | `08_investor_transactions.csv` |

---

## 5. `fact_performance` (`clean_performance.csv`)
| Column Name | Data Type | Key / Constraint | Description & Units | Source CSV |
| :--- | :--- | :--- | :--- | :--- |
| `amfi_code` | `TEXT` | `PK`, `FK → dim_fund.amfi_code` | AMFI scheme code | `07_scheme_performance.csv` |
| `scheme_name`, `fund_house`, `category`, `plan`, `risk_grade` | `TEXT` | — | Scheme descriptors and risk classification | `07_scheme_performance.csv` |
| `aum_crore` | `INTEGER` | `NOT NULL` | Scheme-level Assets Under Management (**INR Crore**) | `07_scheme_performance.csv` |
| `return_1yr_pct`, `return_3yr_pct`, `return_5yr_pct` | `REAL` | Nullable | Trailing annualised returns (%) | `07_scheme_performance.csv` |
| `benchmark_3yr_pct` | `REAL` | Nullable | Benchmark 3-year annualised return (%) | `07_scheme_performance.csv` |
| `alpha`, `beta` | `REAL` | Nullable | Excess return vs benchmark (alpha) and market sensitivity (beta) | `07_scheme_performance.csv` |
| `sharpe_ratio`, `sortino_ratio` | `REAL` | Nullable | Risk-adjusted return ratios | `07_scheme_performance.csv` |
| `std_dev_ann_pct`, `max_drawdown_pct` | `REAL` | Nullable | Annualised volatility (%) and max peak-to-trough drop (%) | `07_scheme_performance.csv` |
| `expense_ratio_pct` | `REAL` | `NOT NULL` | Annual expense ratio (%) | `07_scheme_performance.csv` |
| `morningstar_rating` | `INTEGER` | Nullable | Morningstar star rating (`1–5`) | `07_scheme_performance.csv` |
| `is_negative_sharpe` | `INTEGER` | `NOT NULL` | Flag: `1` if `sharpe_ratio < 0`, else `0` | Derived |
| `expense_ratio_flag` | `INTEGER` | `NOT NULL` | Flag: `1` if `expense_ratio_pct` outside `[0.1, 2.5]`, else `0` | Derived |

---

## 6. `fact_portfolio` (`clean_portfolio_holdings.csv`)
| Column Name | Data Type | Key / Constraint | Description & Units | Source CSV |
| :--- | :--- | :--- | :--- | :--- |
| `amfi_code` | `TEXT` | `FK → dim_fund.amfi_code` | AMFI scheme code | `09_portfolio_holdings.csv` |
| `stock_symbol`, `stock_name`, `sector` | `TEXT` | `NOT NULL` | Holding ticker, company name, and sector | `09_portfolio_holdings.csv` |
| `weight_pct` | `REAL` | `NOT NULL` | Portfolio weight (%) | `09_portfolio_holdings.csv` |
| `market_value_cr` | `REAL` | `NOT NULL` | Holding market value (**INR Crore**) | `09_portfolio_holdings.csv` |
| `current_price_inr` | `REAL` | `NOT NULL` | Current share price (INR) | `09_portfolio_holdings.csv` |
| `portfolio_date` | `DATE` | `NOT NULL` | Portfolio disclosure date (`YYYY-MM-DD`) | `09_portfolio_holdings.csv` |

---

## 7. `fact_aum` (`clean_aum_by_fund_house.csv`)
| Column Name | Data Type | Key / Constraint | Description & Units | Source CSV |
| :--- | :--- | :--- | :--- | :--- |
| `date` | `DATE` | `PK` | Reporting date (`YYYY-MM-DD`) | `03_aum_by_fund_house.csv` |
| `fund_house` | `TEXT` | `PK` | AMC name | `03_aum_by_fund_house.csv` |
| `aum_lakh_crore` | `REAL` | `NOT NULL` | AMC-level AUM (**INR Lakh Crore** — distinct from scheme-level `aum_crore`) | `03_aum_by_fund_house.csv` |
| `aum_crore` | `INTEGER` | `NOT NULL` | AMC-level AUM (**INR Crore**) | `03_aum_by_fund_house.csv` |
| `num_schemes` | `INTEGER` | `NOT NULL` | Total schemes managed by the AMC | `03_aum_by_fund_house.csv` |

---

## 8. `fact_sip_industry` (`clean_monthly_sip_inflows.csv`)
| Column Name | Data Type | Key / Constraint | Description & Units | Source CSV |
| :--- | :--- | :--- | :--- | :--- |
| `month` | `DATE` | `PRIMARY KEY` | Reporting month (`YYYY-MM-DD`) | `04_monthly_sip_inflows.csv` |
| `sip_inflow_crore` | `INTEGER` | `NOT NULL` | Monthly industry SIP inflow (**INR Crore**) | `04_monthly_sip_inflows.csv` |
| `active_sip_accounts_crore` | `REAL` | `NOT NULL` | Active SIP accounts (**Crore**) | `04_monthly_sip_inflows.csv` |
| `new_sip_accounts_lakh` | `REAL` | `NOT NULL` | New SIP accounts added (**Lakh**) | `04_monthly_sip_inflows.csv` |
| `sip_aum_lakh_crore` | `REAL` | `NOT NULL` | Industry SIP AUM (**INR Lakh Crore**) | `04_monthly_sip_inflows.csv` |
| `yoy_growth_pct` | `REAL` | Nullable | Year-over-year SIP inflow growth (%) | `04_monthly_sip_inflows.csv` |

---

## 9. Supporting Tables
- **`fact_category_inflows`** (`clean_category_inflows.csv` ← `05_category_inflows.csv`): `month` (`DATE`, PK), `category` (`TEXT`, PK), `net_inflow_crore` (`REAL`, **INR Crore**).
- **`fact_folio_count`** (`clean_industry_folio_count.csv` ← `06_industry_folio_count.csv`): `month` (`DATE`, PK), `total_folios_crore`, `equity_folios_crore`, `debt_folios_crore`, `hybrid_folios_crore`, `others_folios_crore` (`REAL`, **Crore**).
- **`fact_benchmarks`** (`clean_benchmark_indices.csv` ← `10_benchmark_indices.csv`): `date` (`DATE`, PK), `index_name` (`TEXT`, PK), `close_value` (`REAL`, index points).

---

## Data Quality & Assumptions
1. **Business-day forward-fill (`fact_nav`):** `02_nav_history.csv` is reindexed to a full business-day calendar (`freq="B"`, `2022-01-03` to `2026-05-29`) and missing NAVs (holidays) are forward-filled (`ffill()`). `daily_return_pct` has `40` expected `NULL`s (one per scheme on its first date).
2. **Expected `NULL`s in `fact_sip_industry`:** `yoy_growth_pct` contains `12` expected `NULL`s for `2022-01` through `2022-12`, where prior-year baseline data is unavailable.
3. **`mfapi.in` AMFI code mismatch (real-world data quality finding):** Several AMFI codes listed in the capstone PDF map to different schemes on the live `mfapi.in` API than their PDF labels:
   - `125497`: PDF label *HDFC Top 100 Direct* vs live API *SBI SMALL CAP FUND - Direct Plan - Growth*
   - `119551`: PDF label *SBI Bluechip* vs live API *Aditya Birla Sun Life Banking & PSU Debt Fund - Direct Plan - IDCW-Re-investment*
   - `120503`: PDF label *ICICI Bluechip* vs live API *Axis ELSS- Tax Saver Fund - Direct Plan - Growth Option*
   - `119092`: PDF label *Axis Bluechip* vs live API *HDFC Money Market Fund - Direct Plan - Growth Option*
   - `120841`: PDF label *Kotak Bluechip* vs live API *Quant Mid Cap Fund - Direct Plan - Growth Option*
   - *Mitigation:* Core analytics in `bluestock_mf.db` strictly use the provided CSVs (`01_fund_master.csv`–`10_benchmark_indices.csv`) to keep scheme metadata and NAV histories internally consistent; live API pulls are archived separately in `data/raw/`.
