# Personal Budget & Subscription Audit

**Where is a monthly budget leaking, and which recurring charges can be cut without losing anything of value?**

A SQL-first analysis of 938 anonymised transactions (Jan–Nov 2025, BYN), built to answer that question honestly — including the part where the data refuses to answer it.

| | |
|---|---|
| **Notebook** | [Personal_Budget_Subscription_Audit.ipynb](https://colab.research.google.com/drive/1fcUWYuge9MG2QLVsrAi_jBDsItZoy-bC) — 30 cells, 10 SQL/Python analysis cells |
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

## Method

| Step | What it does | Artefact |
|---|---|---|
| 1 | Load the raw CSV, invent no cleaning | `sql/00_load.sql` |
| 2 | Classify every row — nothing deleted | `sql/01_classification.sql` |
| 3 | Typical month per category, month vs typical | `sql/02_typical_vs_actual.sql` |
| 4 | Complete the grid so quiet months are zeros | `sql/03_full_grid.sql` |
| 5 | Month-over-month change: trend or spike? | `sql/04_month_change.sql` |
| 6 | Recurring candidates by presence, with medians | `sql/05_recurring_candidates.sql` |
| 7 | Cash-flow view: all three classes by month | `sql/06_cashflow_by_class.sql` |

Every view is rebuilt independently in `build_exports.py` and matched against the notebook, so the dashboard, the BI model and the notebook cannot drift apart.

## Repository layout

```
README.md
Personal_Budget_Subscription_Audit.ipynb   the analysis, cell by cell
project4-dashboard.html                     single-file dashboard (inline SVG)
sql/                                        reproducible SQLite steps 00 → 07
exports/                                    BI-ready tables (fact + summaries)
bi/                                         Tableau data source + build sheets
build_exports.py · build_dashboard.py · build_sql.py
data/Expenses_clean.csv · data/Income_clean.csv   raw source, unchanged
```

## Reproducing it

```bash
pip install pandas
python build_exports.py     # rebuilds exports/ from the raw CSVs and prints every check
python build_sql.py         # writes sql/ and proves each file runs, printing the key totals
python build_dashboard.py   # regenerates project4-dashboard.html
```

Or open the notebook in Colab and run **Cells 1–10** top to bottom; it prompts for `Expenses_clean.csv` if the file isn't beside it.

## What this analysis cannot say

- It cannot **name a subscription** or recommend a cancellation — there is no merchant or service column.
- It cannot call any category **waste** — there is no value, usage or satisfaction information.
- **661.09 BYN is what regular spending costs, not a saving.** No cancellation and no saving is claimed.
- It cannot measure **overspend against a plan**: the baseline is a typical month built from the same 11 months, so monthly differences cancel to ~0 by construction and must never be totalled.
- `Other` (2,699 BYN) is uninterpretable; `Loan given` is reversible. Amounts are noised by ±20%, currency is BYN, the period is Jan–Nov 2025, and the source is a single anonymised export.

## Licence

Data: CC0 (public). Code and write-up: MIT.
