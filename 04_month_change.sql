-- Cell 8 · month-over-month change with LAG() — is this a trend or a spike?
-- Requires 01_classification.sql. January has no previous month: its change is NULL.

DROP VIEW IF EXISTS monthly_change;
CREATE VIEW monthly_change AS
WITH monthly AS (
    SELECT substr(txn_date, 1, 7) AS month,
           ROUND(SUM(amount), 2)  AS spent_byn
    FROM expenses_classified
    WHERE spend_class = 'Consumption'
    GROUP BY 1
),
with_previous AS (
    SELECT month,
           spent_byn,
           LAG(spent_byn) OVER (ORDER BY month) AS previous_month_byn
    FROM monthly
)
SELECT month,
       spent_byn,
       previous_month_byn,
       ROUND(spent_byn - previous_month_byn, 2) AS change_byn,
       ROUND(100.0 * (spent_byn - previous_month_byn) / previous_month_byn, 1) AS pct_change,
       CASE WHEN previous_month_byn IS NULL THEN '-'
            WHEN spent_byn > previous_month_byn THEN 'Y'
            ELSE 'N' END AS higher_than_previous_yn
FROM with_previous
ORDER BY month;
