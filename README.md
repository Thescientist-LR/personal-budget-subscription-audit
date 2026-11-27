# Personal Budget & Subscription Audit

![The published Tableau dashboard](tableau-dashboard.png)

**Where is a monthly budget leaking, and which recurring charges can be cut without losing anything of value?**

A SQL-first analysis of 938 anonymised transactions (Jan–Nov 2025, BYN), built to answer that question honestly — including the part where the data refuses to answer it.

| | |
|---|---|
| **Notebook** | [Personal_Budget_Subscription_Audit.ipynb](https://colab.research.google.com/drive/1fcUWYuge9MG2QLVsrAi_jBDsItZoy-bC) — 30 cells, 43 saved outputs |
| **Dashboard (Tableau Public)** | [Personal Budget & Subscription Audit — Jan-Nov 2025](https://public.tableau.com/app/profile/tioluwani.olubowale/viz/PersonalBudgetSubscriptionAuditJan-Nov2025/PersonalBudgetSubscriptionAuditJanNov2025) |
| **Dashboard (single HTML file)** | `project4-dashboard.html` — inline SVG, no CDN, works offline |
| **Data** | *Financial Transactions Dataset (Expenses & Income)*, CC0, one anonymised app export |

---

## The answer, in one paragraph

Neither half of the question can be answered affirmatively from this export, and that is the finding. There is **no budget column**, so any "overspend" would be measured against a baseline the analysis invented (`category total ÷ 11`); there is **no merchant, service, note or usage column**, so "cut without losing anything of value" cannot be evaluated; and amounts carry **±20% anonymising noise**. What the data does show: **37.1% of all outflow** (5,508 of 14,860 BYN) is lending or unclassifiable rather than consumption; the spending spike that looks like a leak is **one purchase** (1,129 BYN, September), not a growing bill; and **seven categories** appear in at least 9 of 11 months, costing **661.09 BYN in a typical month** — a cost, not a saving.

## Why the question was still worth asking

It is answerable with SQL alone, it ends in a decision rather than a chart, and it forces the techniques that matter: joins, `CASE` classification, CTEs, `CROSS JOIN` for a complete grid, conditional aggregation, `LAG()` and `ROW_NUMBER()` window functions.

## Key numbers

| Figure | Value | Where it comes from |
|---|---|---|
| Transactions | 938 | 1 Jan – 30 Nov 2025, one row each |
| All outflow | 14,860 BYN | sum of every row |
| Consumption | 9,352 BYN (62.9%) | `spend_class = 'Consumption'` |
| Lending (`Loan given`) | 2,809 BYN (18.9%) | reversible — income file shows 2,759 BYN returned |
| Unclassified (`Other`) | 2,699 BYN (18.2%) | catch-all, not interpreted |
| Not consumption | **37.1%** | (2,809 + 2,699) ÷ 14,860 |
| Typical consumption month | 850.18 BYN | 9,352 ÷ 11 |
| September spike | 2,471 BYN (+218.4%), then −1,514 (−61.3%) | driven by one 1,129 BYN purchase |
| Month × category grid | 132 rows, 45 of them real zeros | `CROSS JOIN` + `COALESCE` |
| Recurring candidates | 7 of 12 (present ≥9 of 11 months) | presence rule, no amount-equality test |
| Regular-month cost | **661.09 BYN** | sum of the seven typical months — 77.8% of 850.18 |

## Method — the eight SQL steps

Run in order; each file builds the view the next one needs.

| File | What it does |
|---|---|
| `00_load.sql` | the `expenses` table: 938 rows, 8 columns, nothing cleaned |
| `01_classification.sql` | `expenses_classified` — Consumption / Transfer-lending / Unclassified, no row deleted |
| `02_typical_vs_actual.sql` | typical month per category (`total ÷ 11`), month vs typical, Y/N flag |
| `03_full_grid.sql` | the 132-row month × category grid, absent pairs as real zeros |
| `04_month_change.sql` | `LAG()` month-over-month: change, % change, higher-than-previous |
| `05_recurring_candidates.sql` | presence rule (`months_present ≥ 9`) + hand-rolled medians, because SQLite has none |
| `06_cashflow_by_class.sql` | conditional aggregation: all three classes by month |
| `07_answer_queries.sql` | the five queries the conclusion rests on |

## Files

**Analysis**
- `Personal_Budget_Subscription_Audit.ipynb` — the notebook, cells 1–10 plus conclusion, outputs included
- `project4-dashboard.html` — the offline dashboard (5 inline SVG charts, no external requests)
- `tableau-dashboard.png` — screenshot of the published Tableau dashboard (the image at the top)

**Data** — `Expenses_clean.csv` (938 rows, raw), `Income_clean.csv` (349 rows, raw)

**BI tables** (pre-aggregated, ready to load)
- `fact_transactions_classified.csv` — 938 rows, one transaction with its spend class
- `monthly_cashflow.csv` — 11 rows, three classes by month
- `monthly_vs_typical_full.csv` — 132 rows, the complete grid
- `monthly_change.csv` — 11 rows, `LAG()` equivalents
- `recurring_candidates.csv` — 12 rows, presence + medians + flag
- `income_debt_returns.csv` — 12 rows, the 2,759 BYN that offsets lending

**Tableau**
- `Project4_Budget_Audit.tds` — data source over the flattened extract, all 17 fields typed
- `tableau_transactions.csv` — 938 × 17, the star schema flattened for Tableau
- `TABLEAU-BUILD.md` — 10 calculated fields, 5 worksheets, dashboard layout, publishing steps
- `EXPECTED-VALUES.md` — what every chart must show, recomputed independently
- `Personal Budget & Subscription Audit — Jan-Nov 2025.twbx` — the packaged workbook

**Star schema** — `fact_transactions.csv`, `dim_month.csv`, `dim_category.csv`, `dim_spend_class.csv`

**Rebuild scripts** — `build_exports.py`, `build_sql.py`, `build_dashboard.py`. They run from the repository root as-is and print their own checks:

```bash
pip install pandas
python build_exports.py     # rebuilds the BI tables and prints every total
python build_sql.py         # re-runs all eight SQL files against the raw CSVs
python build_dashboard.py   # regenerates project4-dashboard.html
```

## What this analysis cannot say

- It cannot **name a subscription** or recommend a cancellation — there is no merchant or service column.
- It cannot call any category **waste** — there is no value, usage or satisfaction information.
- **661.09 BYN is what regular spending costs, not a saving.** No cancellation and no saving is claimed.
- It cannot measure **overspend against a plan**: the baseline is a typical month built from the same 11 months, so monthly differences cancel to ~0 by construction and must never be totalled.
- `Other` (2,699 BYN) is uninterpretable; `Loan given` is reversible. Amounts are noised by ±20%, currency is BYN, the period is Jan–Nov 2025, and the source is a single anonymised export.

## Licence

Data: CC0 (public). Code and write-up: MIT — see `LICENSE`.
