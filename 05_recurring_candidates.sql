-- Cell 9 · recurring-charge candidates by presence (months_present >= 9 of 11)
-- Rule: RECURRING-RULE.md. Presence only — no amount-equality test, because the
-- export has no merchant column and amounts carry +/-20% noise.
-- SQLite has no MEDIAN(): rank inside each category, average the middle row(s).
-- Requires 03_full_grid.sql.

DROP VIEW IF EXISTS recurring_candidates;
CREATE VIEW recurring_candidates AS
WITH per_month AS (
    SELECT substr(txn_date, 1, 7) AS month,
           category,
           COUNT(*)               AS rows_in_month
    FROM expenses_classified
    WHERE spend_class = 'Consumption'
    GROUP BY 1, 2
),
filled AS (
    SELECT v.month, v.category, v.spent_byn,
           COALESCE(p.rows_in_month, 0) AS rows_in_month
    FROM monthly_vs_typical_full v
    LEFT JOIN per_month p ON p.month = v.month AND p.category = v.category
),
ranked_spend AS (
    SELECT category, spent_byn,
           ROW_NUMBER() OVER (PARTITION BY category ORDER BY spent_byn) AS rn,
           COUNT(*)    OVER (PARTITION BY category)                     AS n
    FROM filled
),
median_spend AS (
    SELECT category,
           ROUND(AVG(CASE WHEN rn IN ((n + 1) / 2, (n + 2) / 2)
                          THEN spent_byn END), 2) AS median_month_byn
    FROM ranked_spend GROUP BY category
),
ranked_rows AS (
    SELECT category, rows_in_month,
           ROW_NUMBER() OVER (PARTITION BY category ORDER BY rows_in_month) AS rn,
           COUNT(*)    OVER (PARTITION BY category)                          AS n
    FROM per_month
),
median_rows AS (
    SELECT category,
           ROUND(AVG(CASE WHEN rn IN ((n + 1) / 2, (n + 2) / 2)
                          THEN rows_in_month END), 1) AS median_rows_per_active_month
    FROM ranked_rows GROUP BY category
),
summary AS (
    SELECT category,
           SUM(CASE WHEN rows_in_month > 0 THEN 1 ELSE 0 END) AS months_present,
           SUM(rows_in_month)                                  AS transaction_rows,
           ROUND(SUM(spent_byn), 2)                            AS total_byn,
           ROUND(SUM(spent_byn) / 11.0, 2)                     AS typical_month_byn,
           ROUND(MAX(spent_byn), 2)                            AS max_month_byn
    FROM filled GROUP BY category
)
SELECT s.category,
       s.months_present,
       s.transaction_rows,
       COALESCE(mr.median_rows_per_active_month, 0) AS median_rows_per_active_month,
       s.total_byn,
       s.typical_month_byn,
       ms.median_month_byn,
       s.max_month_byn,
       CASE WHEN ms.median_month_byn > 0
            THEN ROUND(s.max_month_byn / ms.median_month_byn, 1) END AS max_over_median,
       CASE WHEN s.months_present >= 9 THEN 'Y' ELSE 'N' END AS recurring_yn
FROM summary s
LEFT JOIN median_spend ms ON ms.category = s.category
LEFT JOIN median_rows  mr ON mr.category = s.category
ORDER BY s.months_present DESC, s.typical_month_byn DESC;
