-- Cell 10 · all money out, by class and month (conditional aggregation)
-- Requires 01_classification.sql. The three class columns must sum to all_outflow_byn.

DROP VIEW IF EXISTS cashflow_by_class;
CREATE VIEW cashflow_by_class AS
SELECT substr(txn_date, 1, 7) AS month,
       ROUND(SUM(CASE WHEN spend_class = 'Consumption'
                      THEN amount ELSE 0 END), 2) AS consumption_byn,
       ROUND(SUM(CASE WHEN spend_class = 'Transfer / lending'
                      THEN amount ELSE 0 END), 2) AS transfer_byn,
       ROUND(SUM(CASE WHEN spend_class = 'Unclassified'
                      THEN amount ELSE 0 END), 2) AS unclassified_byn,
       ROUND(SUM(amount), 2) AS all_outflow_byn,
       COUNT(*)              AS transaction_rows
FROM expenses_classified
GROUP BY 1
ORDER BY 1;
