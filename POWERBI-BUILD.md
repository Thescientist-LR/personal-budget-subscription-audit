# Power BI build sheet — Project 4

Everything here is copy-paste. The model is a small star schema, so the whole report is
four tables, two relationships and about twenty measures. Budget: **45–60 minutes** for a
first build, 20 if you follow it straight through.

Files to load (in `project4-build/bi/`):

| File | Rows | Grain |
|---|---|---|
| `fact_transactions.csv` | 938 | one transaction — `amount` is the only number |
| `dim_month.csv` | 11 | one month, with a real `month_start` date for time intelligence |
| `dim_category.csv` | 14 | one category, already tagged with `spend_class` |
| `dim_spend_class.csv` | 3 | the three classes and their plain meaning |

---

## 1. Load (5 min)

1. Open Power BI Desktop → **Get data** → **Text/CSV** → load all four files.
2. On each preview window press **Transform Data** (not Load) and check the types:
   - `fact_transactions`: `txn_id` **Whole Number**, `amount` **Decimal Number**, `txn_date` **Date**, rest **Text**.
   - `dim_month`: `month_start` and `month_end` **Date**; `sort_key` **Whole Number**.
3. **Close & Apply**.

If Power BI guesses `txn_date` as Text/DateTime, use **Replace current with** → Date.

## 2. Model (5 min)

In **Model view**, drag:

- `dim_month[month]` → `fact_transactions[month]`  (1 to many, single direction)
- `dim_category[category]` → `fact_transactions[category]`  (1 to many, single direction)
- `dim_spend_class[spend_class]` → `fact_transactions[spend_class]`  (optional; handy for the legend)

Then right-click `dim_month` → **Mark as date table** → `month_start`.
Hide `fact_transactions[month]` and `[spend_class]` from Report view so nobody sorts an axis by the wrong column.

## 3. Measures (10 min)

Modelling → **New measure** for each block in `measures.dax`. Format as you go:
`Total Outflow`, `Consumption`, `Lending`, `Unclassified` → **Whole number**, thousands separator.
Any `Share`, `Pct`, `Percent` measure → **Percentage, 1 decimal**. Currency measures → suffix the
unit in the label instead of using a currency format, because BYN is not in the default list:
`Total Outflow (BYN)`.

**Verify before building a single visual** — a table with just these four measures should read:

| Measure | Must show |
|---|---|
| Total Outflow | 14,860 |
| Consumption | 9,352 |
| Lending | 2,809 |
| Unclassified | 2,699 |
| Transactions | 938 |
| Non-Consumption Share | 37.1% |
| Typical Consumption Month | 850.18 |
| Regular Month Cost | 661.09 |
| Regular Share Of Typical Month | 77.8% |

If any number is off, the relationship or a filter is wrong — fix that before the visuals.

## 4. Page 1 — "Where the money went" (15 min)

| Visual | Fields | Format |
|---|---|---|
| 4 KPI cards | Total Outflow · Non-Consumption Share · Regular Month Cost · Recurring Categories | card labels carry the unit; no currency symbol |
| **Stacked column** | Axis `dim_month[month_short]` (sort by `sort_key`) · Legend `dim_spend_class[plain_meaning]` · Values `Total Outflow` | lime for Consumption, blue for lending, orange for Other |
| **Line chart** | Axis `dim_month[month_short]` · Values `Consumption` | add a constant line at 850.18 for the typical month (Analytics pane → Constant line) |
| **Matrix / heatmap** | Rows `dim_category[category]` · Columns `dim_month[month_short]` · Values `Difference vs Typical` | conditional formatting → **Diverging**, centre 0, lime positive / orange negative |
| **Bar chart** | Axis `dim_category[category]` · Values `Typical Month For Category` · filter `Recurring Flag = Y` | sort descending; data label 2 decimals |

Titles should state the finding, not the field name: *"September's spike was one purchase, not a trend"*, *"A third of the outflow is not consumption"*.

## 5. The honesty layer (5 min — do not skip)

Put a **text box** on the report with these five lines. It is the difference between a chart
and an analysis:

> No budget column — the baseline is a typical month (total ÷ 11), not a plan.
> No merchant or service column — no subscription can be named or cancelled from this data.
> 661.09 BYN is what regular spending costs, not a saving.
> `Other` (2,699 BYN) cannot be interpreted; `Loan given` (2,809 BYN) is reversible — the income file shows 2,759 BYN of debt returns.
> Amounts carry ±20% anonymising noise: read direction and shape, not decimals.

## 6. Saving and publishing

- **File → Save as** → `Project4_Budget_Audit.pbix`. That file can only be created by Desktop — I can't produce one here.
- **Publish** needs a Power BI account. **Publish to web** (a public link you could put on the portfolio) is not offered on the free personal tier; a screenshot of the report page is the realistic portfolio artefact, plus the `.pbix` if you host it on GitHub.
- Keep `project4-dashboard.html` as the public-facing piece: it needs no account and no licence.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| The heatmap is all one colour | `Difference vs Typical` is being evaluated without category context | put `dim_category[category]` on Rows, not in a filter |
| Months sort as Apr, Aug, Dec… | axis using `month` text | sort `month_short` by `sort_key` (Column tools → Sort by column) |
| 154 rows in the grid instead of 132 | `spend_class` not filtered | add a page filter `spend_class = Consumption` |
| `PREVIOUSMONTH` returns blank | `month_start` not marked as date table | Model view → Mark as date table |
| Totals look wrong on the difference column | you summed a column built to cancel to zero | it must never be totalled — that's the notebook's Cell 7 finding |
