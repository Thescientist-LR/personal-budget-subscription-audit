-- The five numbers the conclusion rests on, as plain queries.
-- Run after 01-06.

-- 1) The class totals and the 37.1% that is not consumption
SELECT spend_class,
       COUNT(*)              AS transactions,
       ROUND(SUM(amount), 2) AS total_byn,
       ROUND(100.0 * SUM(amount) / (SELECT SUM(amount) FROM expenses_classified), 1) AS pct_of_outflow
FROM expenses_classified
GROUP BY spend_class
ORDER BY total_byn DESC;

-- 2) The month that looked like a leak
SELECT month, spent_byn, previous_month_byn, change_byn, pct_change
FROM monthly_change
WHERE month IN ('2025-09', '2025-10');

-- 3) The seven regular categories and their cost in a typical month
SELECT category, months_present, typical_month_byn
FROM recurring_candidates
WHERE recurring_yn = 'Y'
ORDER BY typical_month_byn DESC;

-- 4) That cost as a share of a typical consumption month (661.09 of 850.18)
WITH regular AS (
    SELECT SUM(typical_month_byn) AS regular_cost
    FROM recurring_candidates WHERE recurring_yn = 'Y'
), consumption AS (
    SELECT SUM(amount) / 11.0 AS typical_consumption_month
    FROM expenses_classified WHERE spend_class = 'Consumption'
)
SELECT ROUND(regular_cost, 2)  AS regular_cost_byn,
       ROUND(typical_consumption_month, 2) AS typical_consumption_month,
       ROUND(100.0 * regular_cost / typical_consumption_month, 1) AS pct_of_typical_month
FROM regular, consumption;

-- 5) Is the grid complete? 132 rows, 45 of them zero
SELECT COUNT(*) AS grid_rows,
       SUM(CASE WHEN spent_byn = 0 THEN 1 ELSE 0 END) AS zero_rows,
       SUM(CASE WHEN above_typical_yn = 'Y' THEN 1 ELSE 0 END) AS above_rows
FROM monthly_vs_typical_full;
