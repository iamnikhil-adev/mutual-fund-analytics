# Data Dictionary — Bluestock Mutual Fund Analytics

## Overview
- **Database:** `bluestock_mf.db` (SQLite, schema defined in `sql/schema.sql`, rebuilt via `scripts/load_db.py`)
- **Total Tables:** `14`: `11` from the schema (`2` dimension tables, `6` core fact tables, `3` supporting fact tables) and `3` analysis tables written by the metric scripts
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

## 10. Result files (`data/processed/`)
| File | Contents |
| :--- | :--- |
| `scheme_metrics_day4.csv` | Full-window CAGR, volatility, Sharpe, Sortino, Calmar and drawdown per scheme (also a SQLite table) |
| `returns_computed.csv` | Daily return per scheme and date, as a fraction |
| `cagr_report.csv` | One-year, three-year and full-window CAGR (%), at 252 trading days a year. Five-year is empty: the data has 1,150 days |
| `sharpe_values.csv`, `sortino_values.csv` | Risk-adjusted ratios, risk-free rate 6.5% |
| `alpha_beta.csv` | OLS on Nifty 100: beta, alpha (intercept × 252, %), R-squared, p-value and tracking error (%) |
| `rolling_alpha.csv` | Annualised alpha (%) on Nifty 100 over each trailing 63 trading days. One column for each of the five highest-scoring schemes |
| `scheme_code_check.csv` | Each scheme code with its name in the dataset, the name on mfapi.in, and whether they match |
| `max_drawdown.csv` | Deepest fall from a peak (%), with peak and trough dates |
| `fund_scorecard.csv` | Composite score out of 100 and rank: 30% three-year return, 25% Sharpe, 20% alpha, 15% expense ratio, 10% drawdown |
| `var_cvar_report.csv` | One-day 95% VaR and CVaR per scheme, as fractions |
| `cohort_analysis.csv` | By first transaction year: SIP investors, average SIP, SIP total, total invested (SIP plus lumpsum) and most-used scheme |
| `cohort_retention_matrix.csv`, `sip_behavior_summary.csv` | Monthly retention and SIP behaviour by age and city tier |
| `sip_continuity.csv` | Average days between SIPs for investors with six or more; above 35 days is `at-risk` |
| `sector_hhi.csv` | Sum of squared sector weights per equity scheme |
| `anomalies.csv` | Daily returns more than 3.5 robust standard deviations from the median |
| `monte_carlo_summary.csv`, `optimal_portfolios.csv`, `risk_model_results.csv` | Projection, optimisation and risk-grade model results |

---

## Data Quality & Assumptions
1. **NAV forward-fill (`fact_nav`):** blank, zero and negative NAVs are rejected first. Missing publication days between `2022-01-03` and `2026-05-29` are then forward-filled (`ffill()`). Publication days are the weekdays on which the six real funds in `mfapi_key_schemes.csv` have a NAV, which leaves out 68 market holidays. The supplied file has a simulated NAV on those holidays too; these 2,720 rows are kept as supplied. `daily_return_pct` has `40` expected `NULL`s (one per scheme on its first date).
2. **Expected `NULL`s in `fact_sip_industry`:** `yoy_growth_pct` contains `12` expected `NULL`s for `2022-01` through `2022-12`, where prior-year baseline data is unavailable.
3. **Scheme codes are not real identifiers.** `scripts/live_nav_fetch.py` compares all 40 codes in `dim_fund` with the fund mfapi.in returns (`scheme_code_check.csv`): 32 belong to a different fund, 6 do not exist, 1 is the right fund but the other plan, and 1 matches. The codes are safe as keys inside this dataset but must not be used to join real AMFI data.
4. **Codes in the project brief.** Expected fund, fund returned, and the correct code:

   | Code in brief | Expected | Returned by mfapi.in | Correct code |
   | :--- | :--- | :--- | :--- |
   | `125497` | HDFC Top 100 Direct | SBI Small Cap, Direct | `119018` |
   | `119551` | SBI Bluechip | ABSL Banking & PSU Debt, Direct | `103504` |
   | `120503` | ICICI Bluechip | Axis ELSS Tax Saver, Direct | `108466` |
   | `118632` | Nippon Large Cap | Nippon India Large Cap, Direct plan | `106235` |
   | `119092` | Axis Bluechip | HDFC Money Market, Direct | `112277` |
   | `120841` | Kotak Bluechip | Quant Mid Cap, Direct | `114458` |

   Most of these funds have since been renamed from Bluechip or Top 100 to Large Cap. No ranking uses live data.
