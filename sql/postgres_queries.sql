-- Six business questions answered in PostgreSQL. Run by scripts/load_postgres.py.

-- Q1. Which fund house gained the most market share, and how did its rank change?
WITH shares AS (
    SELECT date, fund_house, 100 * aum_lakh_crore / SUM(aum_lakh_crore) OVER (PARTITION BY date) AS share_pct,
           RANK() OVER (PARTITION BY date ORDER BY aum_lakh_crore DESC) AS position
    FROM fact_aum
), ends AS (SELECT MIN(date) AS first_date, MAX(date) AS last_date FROM fact_aum)
SELECT l.fund_house, ROUND(f.share_pct::numeric, 1) AS share_2022_pct, ROUND(l.share_pct::numeric, 1) AS share_2025_pct,
       ROUND((l.share_pct - f.share_pct)::numeric, 1) AS change_points, f.position AS rank_2022, l.position AS rank_2025
FROM ends JOIN shares f ON f.date = first_date JOIN shares l ON l.date = last_date AND l.fund_house = f.fund_house
ORDER BY change_points DESC;

-- Q2. What does a typical SIP look like in each age group?
SELECT age_group, COUNT(*) AS sips, ROUND(AVG(amount_inr)::numeric) AS mean_inr,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY amount_inr) AS median_inr,
       PERCENTILE_CONT(0.9) WITHIN GROUP (ORDER BY amount_inr) AS p90_inr
FROM fact_transactions WHERE transaction_type = 'SIP' GROUP BY age_group ORDER BY age_group;

-- Q3. How much do investors in each state add after redemptions?
SELECT state, ROUND((SUM(amount_inr) FILTER (WHERE transaction_type <> 'Redemption') / 1e7)::numeric, 2) AS invested_crore,
       ROUND((SUM(amount_inr) FILTER (WHERE transaction_type = 'Redemption') / 1e7)::numeric, 2) AS redeemed_crore,
       ROUND((100 * SUM(amount_inr) FILTER (WHERE transaction_type = 'Redemption')
              / SUM(amount_inr) FILTER (WHERE transaction_type <> 'Redemption'))::numeric, 1) AS redeemed_pct
FROM fact_transactions GROUP BY state ORDER BY redeemed_pct DESC;

-- Q4. Which investors have waited longest since their last SIP, compared with their usual gap?
WITH gaps AS (
    SELECT investor_id, transaction_date, transaction_date - LAG(transaction_date) OVER (PARTITION BY investor_id ORDER BY transaction_date) AS gap
    FROM fact_transactions WHERE transaction_type = 'SIP'
), habits AS (
    SELECT investor_id, COUNT(*) AS sips, AVG(gap) AS usual_gap, (SELECT MAX(transaction_date) FROM fact_transactions) - MAX(transaction_date) AS days_since_last
    FROM gaps GROUP BY investor_id HAVING COUNT(*) >= 6
)
SELECT investor_id, sips, ROUND(usual_gap) AS usual_gap_days, days_since_last, ROUND(days_since_last / usual_gap, 1) AS times_usual_gap
FROM habits WHERE days_since_last > 2 * usual_gap ORDER BY times_usual_gap DESC LIMIT 10;

-- Q5. Which scheme led each fund house over the last year of NAV data?
WITH window_nav AS (
    SELECT amfi_code, FIRST_VALUE(nav) OVER w AS start_nav, LAST_VALUE(nav) OVER w AS end_nav, ROW_NUMBER() OVER (PARTITION BY amfi_code ORDER BY date) AS n
    FROM fact_nav WHERE date >= (SELECT MAX(date) - INTERVAL '1 year' FROM fact_nav)
    WINDOW w AS (PARTITION BY amfi_code ORDER BY date ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)
)
SELECT DISTINCT ON (f.fund_house) f.fund_house, f.scheme_name, ROUND((100 * (end_nav / start_nav - 1))::numeric, 1) AS one_year_return_pct
FROM window_nav JOIN dim_fund f USING (amfi_code) WHERE n = 1 ORDER BY f.fund_house, end_nav / start_nav DESC;

-- Q6. How quickly is the three-month average SIP inflow growing?
SELECT to_char(month, 'YYYY-MM') AS month, sip_inflow_crore,
       ROUND(AVG(sip_inflow_crore) OVER (ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)) AS three_month_average,
       ROUND((100.0 * sip_inflow_crore / LAG(sip_inflow_crore, 12) OVER (ORDER BY month) - 100)::numeric, 1) AS growth_on_last_year_pct
FROM fact_sip_industry ORDER BY month DESC LIMIT 12;
