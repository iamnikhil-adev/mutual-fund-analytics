-- 10 Analytical SQL Queries for Bluestock Mutual Fund Analytics (SQLite)

-- ============================================================================
-- 1. Top 5 funds by AUM (joining dim_fund and fact_performance)
-- ============================================================================
SELECT f.amfi_code,
       f.scheme_name,
       f.fund_house,
       f.category,
       f.sub_category,
       p.aum_crore
FROM dim_fund f
JOIN fact_performance p ON f.amfi_code = p.amfi_code
ORDER BY p.aum_crore DESC
LIMIT 5;

-- ============================================================================
-- 2. Average NAV per month per scheme (joining dim_fund)
-- ============================================================================
SELECT f.amfi_code,
       f.scheme_name,
       strftime('%Y-%m', n.date) AS month,
       ROUND(AVG(n.nav), 2) AS avg_nav,
       COUNT(*) AS trading_days
FROM fact_nav n
JOIN dim_fund f ON n.amfi_code = f.amfi_code
GROUP BY f.amfi_code, f.scheme_name, strftime('%Y-%m', n.date)
ORDER BY f.amfi_code, month;

-- ============================================================================
-- 3. SIP inflow YoY growth (with LAG window function verification)
-- ============================================================================
SELECT month,
       sip_inflow_crore,
       yoy_growth_pct,
       ROUND(
           (sip_inflow_crore - LAG(sip_inflow_crore, 12) OVER (ORDER BY month)) * 100.0
           / LAG(sip_inflow_crore, 12) OVER (ORDER BY month),
           2
       ) AS calculated_yoy_growth_pct
FROM fact_sip_industry
ORDER BY month;

-- ============================================================================
-- 4. Transactions by state (count and total value in INR)
-- ============================================================================
SELECT state,
       COUNT(*) AS tx_count,
       ROUND(SUM(amount_inr), 2) AS total_amount_inr,
       ROUND(AVG(amount_inr), 2) AS avg_amount_inr
FROM fact_transactions
GROUP BY state
ORDER BY total_amount_inr DESC;

-- ============================================================================
-- 5. Funds with expense_ratio_pct < 1.0
-- ============================================================================
SELECT amfi_code,
       scheme_name,
       fund_house,
       category,
       plan,
       expense_ratio_pct
FROM dim_fund
WHERE expense_ratio_pct < 1.0
ORDER BY expense_ratio_pct ASC;

-- ============================================================================
-- 6. Category-wise average Sharpe, 3yr return & max drawdown
-- ============================================================================
SELECT category,
       COUNT(*) AS num_schemes,
       ROUND(AVG(sharpe_ratio), 3) AS avg_sharpe_ratio,
       ROUND(AVG(return_3yr_pct), 2) AS avg_return_3yr_pct,
       ROUND(AVG(max_drawdown_pct), 2) AS avg_max_drawdown_pct
FROM fact_performance
GROUP BY category
ORDER BY avg_sharpe_ratio DESC;

-- ============================================================================
-- 7. T30 vs B30 city-tier breakdown
-- ============================================================================
SELECT city_tier,
       COUNT(*) AS tx_count,
       ROUND(SUM(amount_inr), 2) AS total_amount_inr,
       ROUND(100.0 * SUM(amount_inr) / (SELECT SUM(amount_inr) FROM fact_transactions), 2) AS pct_share_value
FROM fact_transactions
GROUP BY city_tier
ORDER BY total_amount_inr DESC;

-- ============================================================================
-- 8. Top sectors in equity portfolios
-- ============================================================================
SELECT sector,
       COUNT(*) AS holdings_count,
       ROUND(AVG(weight_pct), 2) AS avg_weight_pct,
       ROUND(SUM(market_value_cr), 2) AS total_market_value_cr
FROM fact_portfolio
GROUP BY sector
ORDER BY total_market_value_cr DESC;

-- ============================================================================
-- 9. KYC pending rate by state
-- ============================================================================
SELECT state,
       COUNT(*) AS total_tx,
       SUM(CASE WHEN kyc_status = 'Pending' THEN 1 ELSE 0 END) AS pending_tx,
       ROUND(100.0 * SUM(CASE WHEN kyc_status = 'Pending' THEN 1 ELSE 0 END) / COUNT(*), 2) AS kyc_pending_pct
FROM fact_transactions
GROUP BY state
ORDER BY kyc_pending_pct DESC;

-- ============================================================================
-- 10. AMC scheme count & latest AUM
-- ============================================================================
SELECT a.date AS latest_date,
       a.fund_house,
       a.aum_lakh_crore,
       a.aum_crore,
       a.num_schemes AS reported_total_schemes,
       COUNT(f.amfi_code) AS tracked_schemes_in_db
FROM fact_aum a
LEFT JOIN dim_fund f ON a.fund_house = f.fund_house
WHERE a.date = (SELECT MAX(date) FROM fact_aum)
GROUP BY a.date, a.fund_house, a.aum_lakh_crore, a.aum_crore, a.num_schemes
ORDER BY a.aum_lakh_crore DESC;
