-- Project 4 · load step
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
