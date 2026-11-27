-- Cell 7 · the full 11 x 12 grid: absent pairs become real zeros
-- CROSS JOIN builds every month/category pair; COALESCE turns NULL into 0.
-- Requires 01_classification.sql.

DROP VIEW IF EXISTS monthly_vs_typical_full;
CREATE VIEW monthly_vs_typical_full AS
WITH months AS (
    SELECT DISTINCT substr(txn_date, 1, 7) AS month FROM expenses_classified
),
categories AS (
    SELECT DISTINCT category FROM expenses_classified
    WHERE spend_class = 'Consumption'
),
grid AS (
    SELECT m.month, c.category FROM months m CROSS JOIN categories c
),
actual AS (
    SELECT substr(txn_date, 1, 7) AS month,
           category,
           SUM(amount)            AS spent_byn
    FROM expenses_classified
    WHERE spend_class = 'Consumption'
    GROUP BY 1, 2
),
typical AS (
    SELECT category,
           ROUND(SUM(amount) / 11.0, 2) AS typical_month_byn
    FROM expenses_classified
    WHERE spend_class = 'Consumption'
    GROUP BY category
)
SELECT g.month,
       g.category,
       t.typical_month_byn,
       ROUND(COALESCE(a.spent_byn, 0), 2) AS spent_byn,
       ROUND(COALESCE(a.spent_byn, 0) - t.typical_month_byn, 2) AS difference_byn,
       ROUND(100.0 * COALESCE(a.spent_byn, 0) / t.typical_month_byn, 1) AS percent_of_typical,
       CASE WHEN COALESCE(a.spent_byn, 0) > t.typical_month_byn
            THEN 'Y' ELSE 'N' END AS above_typical_yn
FROM grid g
LEFT JOIN actual a  ON a.month = g.month AND a.category = g.category
LEFT JOIN typical t ON t.category = g.category
ORDER BY g.month, g.category;
