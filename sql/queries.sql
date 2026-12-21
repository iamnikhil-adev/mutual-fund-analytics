-- 10 Analytical SQL Queries for Bluestock Mutual Fund Analytics

-- 1. Top 5 funds by AUM
SELECT amfi_code, scheme_name, fund_house, category, aum_crore
FROM fact_performance
ORDER BY aum_crore DESC
LIMIT 5;

-- 2. Average NAV per month (across all schemes)
SELECT strftime('%Y-%m', date) AS month,
       ROUND(AVG(nav), 2) AS avg_nav,
       COUNT(*) AS nav_records
FROM fact_nav
GROUP BY strftime('%Y-%m', date)
ORDER BY month;

-- 3. SIP inflow YoY growth
SELECT month,
       sip_inflow_crore,
       active_sip_accounts_crore,
       sip_aum_lakh_crore,
       yoy_growth_pct
FROM fact_sip_industry
ORDER BY month;

-- 4. Transactions by state (count and total amount in INR)
SELECT state,
       COUNT(*) AS tx_count,
       SUM(amount_inr) AS total_amount_inr,
       ROUND(AVG(amount_inr), 2) AS avg_amount_inr
FROM fact_transactions
GROUP BY state
ORDER BY total_amount_inr DESC;

-- 5. Funds with expense_ratio_pct < 1%
SELECT amfi_code, scheme_name, fund_house, category, plan, expense_ratio_pct
FROM dim_fund
WHERE expense_ratio_pct < 1.0
ORDER BY expense_ratio_pct ASC;

-- 6. Top 5 schemes by 3-year return with positive Alpha
SELECT amfi_code, scheme_name, fund_house, return_3yr_pct, benchmark_3yr_pct, alpha, sharpe_ratio
FROM fact_performance
WHERE alpha > 0
ORDER BY return_3yr_pct DESC
LIMIT 5;

-- 7. Transaction breakdown by city tier and transaction type
SELECT city_tier,
       transaction_type,
       COUNT(*) AS tx_count,
       SUM(amount_inr) AS total_amount_inr
FROM fact_transactions
GROUP BY city_tier, transaction_type
ORDER BY city_tier, total_amount_inr DESC;

-- 8. Latest AUM by fund house (most recent reporting date)
SELECT date, fund_house, aum_lakh_crore, aum_crore, num_schemes
FROM fact_aum
WHERE date = (SELECT MAX(date) FROM fact_aum)
ORDER BY aum_lakh_crore DESC;

-- 9. Top 10 sectors by total portfolio market value (INR Crore)
SELECT sector,
       COUNT(DISTINCT amfi_code) AS num_schemes,
       ROUND(SUM(market_value_cr), 2) AS total_market_value_cr
FROM fact_portfolio
GROUP BY sector
ORDER BY total_market_value_cr DESC
LIMIT 10;

-- 10. Payment mode adoption across investor transactions
SELECT payment_mode,
       COUNT(*) AS tx_count,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM fact_transactions), 2) AS pct_share
FROM fact_transactions
GROUP BY payment_mode
ORDER BY tx_count DESC;
