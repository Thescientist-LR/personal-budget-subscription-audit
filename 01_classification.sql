-- Cell 5 · classify every outflow, delete nothing
-- 'Loan given' is money out but reversible; 'Other' cannot be interpreted.
-- A VIEW is a saved query, not a copy: expenses stays untouched.

DROP VIEW IF EXISTS expenses_classified;
CREATE VIEW expenses_classified AS
SELECT *,
       CASE
           WHEN category = 'Loan given' THEN 'Transfer / lending'
           WHEN category = 'Other'      THEN 'Unclassified'
           ELSE 'Consumption'
       END AS spend_class
FROM expenses;
