-- Cell 6 · typical month = category total / 11, then compare each month to it
-- Requires 01_classification.sql.

DROP VIEW IF EXISTS monthly_vs_typical;
CREATE VIEW monthly_vs_typical AS
WITH actual AS (
    SELECT substr(txn_date, 1, 7) AS month,
           category,
           SUM(amount)             AS spent_byn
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
),
compared AS (
    SELECT a.month,
           a.category,
           t.typical_month_byn,
           ROUND(a.spent_byn, 2)                        AS spent_byn,
           ROUND(a.spent_byn - t.typical_month_byn, 2)  AS difference_byn
    FROM actual a
    LEFT JOIN typical t ON t.category = a.category
)
SELECT month,
       category,
       typical_month_byn,
       spent_byn,
       difference_byn,
       ROUND(100.0 * spent_byn / typical_month_byn, 1) AS percent_of_typical,
       CASE WHEN difference_byn > 0 THEN 'Y' ELSE 'N' END AS above_typical_yn
FROM compared
ORDER BY month, category;
