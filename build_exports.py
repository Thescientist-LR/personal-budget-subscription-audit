"""Rebuild every table the notebook produces, straight from the raw CSVs.

Nothing here invents a number: each output mirrors one SQL view from
Personal_Budget_Subscription_Audit.ipynb, so the dashboard and the notebook
can be checked against each other.
"""
import sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent        # works flat or in folders
OUT = ROOT / "exports" if (ROOT / "exports").is_dir() else ROOT
DATA = ROOT / "data" if (ROOT / "data").is_dir() else ROOT

expenses = pd.read_csv(DATA / "Expenses_clean.csv")
income = pd.read_csv(DATA / "Income_clean.csv")

df = expenses.copy()
df["txn_date"] = pd.to_datetime(df["date_time"], format="%Y-%m-%d %H:%M:%S").dt.strftime("%Y-%m-%d")
df.insert(0, "txn_id", range(1, len(df) + 1))

conn = sqlite3.connect(":memory:")
df.to_sql("expenses", conn, if_exists="replace", index=False)

conn.executescript("DROP VIEW IF EXISTS expenses_classified; CREATE VIEW expenses_classified AS "
                   "SELECT *, CASE WHEN category = 'Loan given' THEN 'Transfer / lending' "
                   "WHEN category = 'Other' THEN 'Unclassified' ELSE 'Consumption' END AS spend_class "
                   "FROM expenses;")

conn.executescript("""
DROP VIEW IF EXISTS monthly_vs_typical_full;
CREATE VIEW monthly_vs_typical_full AS
WITH months AS (SELECT DISTINCT substr(txn_date,1,7) AS month FROM expenses_classified),
     categories AS (SELECT DISTINCT category FROM expenses_classified WHERE spend_class='Consumption'),
     grid AS (SELECT m.month, c.category FROM months m CROSS JOIN categories c),
     actual AS (SELECT substr(txn_date,1,7) AS month, category, SUM(amount) AS spent_byn
                FROM expenses_classified WHERE spend_class='Consumption' GROUP BY 1,2),
     typical AS (SELECT category, ROUND(SUM(amount)/11.0,2) AS typical_month_byn
                 FROM expenses_classified WHERE spend_class='Consumption' GROUP BY category)
SELECT g.month, g.category, t.typical_month_byn,
       ROUND(COALESCE(a.spent_byn,0),2) AS spent_byn,
       ROUND(COALESCE(a.spent_byn,0) - t.typical_month_byn,2) AS difference_byn,
       ROUND(100.0*COALESCE(a.spent_byn,0)/t.typical_month_byn,1) AS percent_of_typical,
       CASE WHEN COALESCE(a.spent_byn,0) > t.typical_month_byn THEN 'Y' ELSE 'N' END AS above_typical_yn
FROM grid g
LEFT JOIN actual a ON a.month=g.month AND a.category=g.category
LEFT JOIN typical t ON t.category=g.category
ORDER BY g.month, g.category;
""")

conn.executescript("""
DROP VIEW IF EXISTS monthly_change;
CREATE VIEW monthly_change AS
WITH monthly AS (SELECT substr(txn_date,1,7) AS month, ROUND(SUM(amount),2) AS spent_byn
                 FROM expenses_classified WHERE spend_class='Consumption' GROUP BY 1),
     with_previous AS (SELECT month, spent_byn,
                       LAG(spent_byn) OVER (ORDER BY month) AS previous_month_byn FROM monthly)
SELECT month, spent_byn, previous_month_byn,
       ROUND(spent_byn - previous_month_byn,2) AS change_byn,
       ROUND(100.0*(spent_byn - previous_month_byn)/previous_month_byn,1) AS pct_change,
       CASE WHEN previous_month_byn IS NULL THEN '-'
            WHEN spent_byn > previous_month_byn THEN 'Y' ELSE 'N' END AS higher_than_previous_yn
FROM with_previous ORDER BY month;
""")

conn.executescript("""
DROP VIEW IF EXISTS cashflow_by_class;
CREATE VIEW cashflow_by_class AS
SELECT substr(txn_date,1,7) AS month,
       ROUND(SUM(CASE WHEN spend_class='Consumption' THEN amount ELSE 0 END),2) AS consumption_byn,
       ROUND(SUM(CASE WHEN spend_class='Transfer / lending' THEN amount ELSE 0 END),2) AS transfer_byn,
       ROUND(SUM(CASE WHEN spend_class='Unclassified' THEN amount ELSE 0 END),2) AS unclassified_byn,
       ROUND(SUM(amount),2) AS all_outflow_byn,
       COUNT(*) AS transaction_rows
FROM expenses_classified GROUP BY 1 ORDER BY 1;
""")

conn.executescript("""
DROP VIEW IF EXISTS recurring_candidates;
CREATE VIEW recurring_candidates AS
WITH per_month AS (SELECT substr(txn_date,1,7) AS month, category, COUNT(*) AS rows_in_month
                   FROM expenses_classified WHERE spend_class='Consumption' GROUP BY 1,2),
     filled AS (SELECT v.month, v.category, v.spent_byn,
                       COALESCE(p.rows_in_month,0) AS rows_in_month
                FROM monthly_vs_typical_full v
                LEFT JOIN per_month p ON p.month=v.month AND p.category=v.category),
     ranked_spend AS (SELECT category, spent_byn,
                      ROW_NUMBER() OVER (PARTITION BY category ORDER BY spent_byn) AS rn,
                      COUNT(*) OVER (PARTITION BY category) AS n FROM filled),
     median_spend AS (SELECT category, ROUND(AVG(CASE WHEN rn IN ((n+1)/2,(n+2)/2) THEN spent_byn END),2) AS median_month_byn
                      FROM ranked_spend GROUP BY category),
     ranked_rows AS (SELECT category, rows_in_month,
                     ROW_NUMBER() OVER (PARTITION BY category ORDER BY rows_in_month) AS rn,
                     COUNT(*) OVER (PARTITION BY category) AS n FROM per_month),
     median_rows AS (SELECT category, ROUND(AVG(CASE WHEN rn IN ((n+1)/2,(n+2)/2) THEN rows_in_month END),1) AS median_rows_per_active_month
                     FROM ranked_rows GROUP BY category),
     summary AS (SELECT category,
                        SUM(CASE WHEN rows_in_month>0 THEN 1 ELSE 0 END) AS months_present,
                        SUM(rows_in_month) AS transaction_rows,
                        ROUND(SUM(spent_byn),2) AS total_byn,
                        ROUND(SUM(spent_byn)/11.0,2) AS typical_month_byn,
                        ROUND(MAX(spent_byn),2) AS max_month_byn
                 FROM filled GROUP BY category)
SELECT s.category, s.months_present, s.transaction_rows,
       COALESCE(mr.median_rows_per_active_month,0) AS median_rows_per_active_month,
       s.total_byn, s.typical_month_byn, ms.median_month_byn, s.max_month_byn,
       CASE WHEN ms.median_month_byn > 0 THEN ROUND(s.max_month_byn/ms.median_month_byn,1) END AS max_over_median,
       CASE WHEN s.months_present >= 9 THEN 'Y' ELSE 'N' END AS recurring_yn
FROM summary s
LEFT JOIN median_spend ms ON ms.category=s.category
LEFT JOIN median_rows mr ON mr.category=s.category
ORDER BY s.months_present DESC, s.typical_month_byn DESC;
""")

tables = {
    "fact_transactions_classified": "SELECT * FROM expenses_classified ORDER BY txn_date, txn_id",
    "monthly_cashflow": "SELECT * FROM cashflow_by_class",
    "monthly_vs_typical_full": "SELECT * FROM monthly_vs_typical_full",
    "monthly_change": "SELECT * FROM monthly_change",
    "recurring_candidates": "SELECT * FROM recurring_candidates",
}
frames = {}
for name, sql in tables.items():
    frames[name] = pd.read_sql_query(sql, conn)
    if name == "fact_transactions_classified":
        frames[name]["is_loan_return"] = 0
    frames[name].to_csv(OUT / f"{name}.csv", index=False)

# the income-side counterpart of "Loan given"
inc = income.copy()
inc["txn_date"] = pd.to_datetime(inc["date_time"], format="%Y-%m-%d %H:%M:%S").dt.strftime("%Y-%m-%d")
inc[inc["category"] == "Debt return / Borrowed money"].to_csv(OUT / "income_debt_returns.csv", index=False)

cash = frames["monthly_cashflow"]
rec = frames["recurring_candidates"]
grid = frames["monthly_vs_typical_full"]
chg = frames["monthly_change"]

tot_cons = round(cash["consumption_byn"].sum(), 2)
tot_tr = round(cash["transfer_byn"].sum(), 2)
tot_un = round(cash["unclassified_byn"].sum(), 2)
tot_all = round(cash["all_outflow_byn"].sum(), 2)
typical_cons = round(tot_cons / 11, 2)
regular_7 = round(rec.loc[rec["recurring_yn"] == "Y", "typical_month_byn"].sum(), 2)

print("consumption", tot_cons, "transfer", tot_tr, "unclassified", tot_un, "all", tot_all)
print("non-consumption share", round(100 * (tot_tr + tot_un) / tot_all, 1))
print("typical consumption month", typical_cons)
print("regular 7 total", regular_7, "share", round(100 * regular_7 / typical_cons, 1))
print("grid rows", len(grid), "zero rows", int((grid["spent_byn"] == 0).sum()),
      "Y", int((grid["above_typical_yn"] == "Y").sum()), "N", int((grid["above_typical_yn"] == "N").sum()))
print("recurring Y", int((rec["recurring_yn"] == "Y").sum()), "of", len(rec))
print(chg[["month", "spent_byn", "change_byn", "pct_change"]].to_string(index=False))
print("debt returns", len(inc[inc['category'] == 'Debt return / Borrowed money']),
      round(inc.loc[inc['category'] == 'Debt return / Borrowed money', 'amount'].sum(), 2))
