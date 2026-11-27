"""Write the reproducible SQL files and prove they run against the raw CSVs."""
import sqlite3
import textwrap
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent        # works flat or in folders
SQL = ROOT / "sql" if (ROOT / "sql").is_dir() else ROOT
DATA = ROOT / "data" if (ROOT / "data").is_dir() else ROOT

FILES = {}

FILES["00_load.sql"] = """-- Project 4 · load step
-- The notebook loads the raw CSV with pandas, so the table is created for us.
-- Dialect: SQLite. Run from the project folder with expenses in data/.
--
--   import pandas as pd, sqlite3
--   df = pd.read_csv('data/Expenses_clean.csv')
--   df['txn_date'] = pd.to_datetime(df['date_time'], format='%Y-%m-%d %H:%M:%S').dt.strftime('%Y-%m-%d')
--   df.insert(0, 'txn_id', range(1, len(df) + 1))
--   conn = sqlite3.connect(':memory:')
--   df.to_sql('expenses', conn, if_exists='replace', index=False)
--
-- Equivalent pure-SQL schema, for reference:

DROP TABLE IF EXISTS expenses;
CREATE TABLE expenses (
    txn_id    INTEGER PRIMARY KEY,   -- made from the original file order
    date_time TEXT    NOT NULL,      -- source timestamp, e.g. 2025-11-30 00:00:00
    category  TEXT    NOT NULL,      -- 14 values, incl. 'Loan given' and 'Other'
    account   TEXT    NOT NULL,      -- acct_1 / acct_2 / acct_3
    amount    REAL    NOT NULL,      -- BYN, carries +/-20% anonymising noise
    currency  TEXT    NOT NULL,      -- single value: BYN
    tags      TEXT    NOT NULL,      -- tag_1 ... tag_7, not used as a signal
    txn_date  TEXT    NOT NULL       -- derived ISO date, so SQLite can group by month
);
"""

FILES["01_classification.sql"] = """-- Cell 5 · classify every outflow, delete nothing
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
"""

FILES["02_typical_vs_actual.sql"] = """-- Cell 6 · typical month = category total / 11, then compare each month to it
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
"""

FILES["03_full_grid.sql"] = """-- Cell 7 · the full 11 x 12 grid: absent pairs become real zeros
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
"""

FILES["04_month_change.sql"] = """-- Cell 8 · month-over-month change with LAG() — is this a trend or a spike?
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
"""

FILES["05_recurring_candidates.sql"] = """-- Cell 9 · recurring-charge candidates by presence (months_present >= 9 of 11)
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
"""

FILES["06_cashflow_by_class.sql"] = """-- Cell 10 · all money out, by class and month (conditional aggregation)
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
"""

FILES["07_answer_queries.sql"] = """-- The five numbers the conclusion rests on, as plain queries.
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
"""

for name, body in FILES.items():
    (SQL / name).write_text(textwrap.dedent(body), encoding="utf-8")

# ---- prove every file runs and returns the notebook's numbers
df = pd.read_csv(DATA / "Expenses_clean.csv")
df["txn_date"] = pd.to_datetime(df["date_time"], format="%Y-%m-%d %H:%M:%S").dt.strftime("%Y-%m-%d")
df.insert(0, "txn_id", range(1, len(df) + 1))
conn = sqlite3.connect(":memory:")
df.to_sql("expenses", conn, if_exists="replace", index=False)

for name in ["01_classification.sql", "02_typical_vs_actual.sql", "03_full_grid.sql",
             "04_month_change.sql", "05_recurring_candidates.sql", "06_cashflow_by_class.sql"]:
    conn.executescript((SQL / name).read_text(encoding="utf-8"))

checks = {
    "rows loaded": "SELECT COUNT(*) FROM expenses",
    "grid rows": "SELECT COUNT(*) FROM monthly_vs_typical_full",
    "zero-spend rows": "SELECT COUNT(*) FROM monthly_vs_typical_full WHERE spent_byn = 0",
    "consumption": "SELECT ROUND(SUM(amount),2) FROM expenses_classified WHERE spend_class = 'Consumption'",
    "all outflow": "SELECT ROUND(SUM(amount),2) FROM expenses_classified",
    "recurring Y": "SELECT COUNT(*) FROM recurring_candidates WHERE recurring_yn = 'Y'",
    "regular cost": "SELECT ROUND(SUM(typical_month_byn),2) FROM recurring_candidates WHERE recurring_yn='Y'",
    "sep change": "SELECT change_byn FROM monthly_change WHERE month = '2025-09'",
    "oct change": "SELECT change_byn FROM monthly_change WHERE month = '2025-10'",
}
for label, q in checks.items():
    print(f"{label:18}", conn.execute(q).fetchone()[0])

conn.executescript((SQL / "07_answer_queries.sql").read_text(encoding="utf-8"))
print("\n07_answer_queries.sql executed cleanly.")
print("files:", ", ".join(sorted(FILES)))
