# Tableau build sheet — Project 4

Same model as the notebook, the HTML dashboard and the Power BI sheet — just assembled in Tableau.
**45–60 minutes** for the full dashboard, 15 for the first two worksheets.

## Files (all in `project4-build/bi/`)

| File | What it is |
|---|---|
| `Project4_Budget_Audit.tds` | Tableau data source, 17 fields already typed (dates as dates, amount as a measure) |
| `tableau_transactions.csv` | 938 rows × 17 columns — one transaction, flattened with its month and category attributes |
| `EXPECTED-VALUES.md` | every figure the worksheets must produce |

## 1. Connect (2 min)

1. Save `tableau_transactions.csv` and `Project4_Budget_Audit.tds` in **the same folder**.
2. Double-click the `.tds`. If Tableau says it cannot find the file, click **Edit Connection** (or let it prompt) and point it at that folder once.
3. It opens as an **extract-ready text connection**. Check `Amount BYN` sits under **Measures** and `Month Start` is recognised as a date.

If the `.tds` route is fussy on your version: **Connect → Text file →** `tableau_transactions.csv`. Same fields, 30 seconds, no loss.

## 2. Calculated fields (10 min)

Analysis → **Create Calculated Field** for each. The names matter — later formulas reference them.

```
Typical Month BYN
{ FIXED [Category] : SUM( IF [Spend Class] = "Consumption" THEN [Amount BYN] END ) } / 11
```

```
Spent BYN
SUM( IF [Spend Class] = "Consumption" THEN [Amount BYN] END )
```

```
Spent BYN (zero filled)
ZN( SUM( IF [Spend Class] = "Consumption" THEN [Amount BYN] END ) )
```

```
Difference vs Typical
[Spent BYN (zero filled)] - MIN([Typical Month BYN])
```

```
Percent of Typical
[Spent BYN (zero filled)] / MIN([Typical Month BYN])
```

```
Months Present
{ FIXED [Category] : COUNTD( IF [Spend Class] = "Consumption" THEN [Month] END ) }
```

```
Recurring Flag
IF MIN([Months Present]) >= 9 THEN "Y" ELSE "N" END
```

```
Regular Month Cost
{ FIXED : SUM( IF [Months Present] >= 9 THEN [Typical Month BYN] END ) }
```

```
Non-Consumption Share
SUM( IF [Spend Class] <> "Consumption" THEN [Amount BYN] END ) / SUM([Amount BYN])
```

```
Change vs Previous Month
SUM([Spent BYN (zero filled)]) - LOOKUP( SUM([Spent BYN (zero filled)]), -1 )
```

Format `Non-Consumption Share` and `Percent of Typical` as **percentage, 1 decimal**. Leave the money fields as numbers and put `BYN` in the title or axis name — BYN isn't in Tableau's currency list.

**The `MIN(...)` wrapper is not decoration.** A `FIXED` LOD is an aggregate expression, so mixing it with a row-level measure throws *"cannot mix aggregate and non-aggregate arguments"*. Wrapping the LOD in `MIN()` inside an aggregate context is the standard fix.

## 3. Verify before making anything pretty (3 min)

New sheet → `Category` on Rows → `Months Present`, `MIN([Typical Month BYN])`, `Recurring Flag` on Text. It must read:

| Category | Months Present | Typical Month BYN | Flag |
|---|---|---|---|
| Food | 11 | 139.82 | Y |
| Cafe | 11 | 129.45 | Y |
| Gifts | 11 | 116.09 | Y |
| Taxi | 11 | 70.00 | Y |
| Public transport | 11 | 46.73 | Y |
| Leisure | 10 | 85.91 | Y |
| Health | 9 | 73.09 | Y |
| Job | 2 | 12.09 | N |
| Fines | 2 | 4.09 | N |

Then a two-row check: `SUM([Amount BYN])` = **14,860** and `SUM([Spent BYN])` = **9,352**. If those two land, the rest follows.

## 4. Worksheets (20 min)

### W1 · Monthly outflow, split by what kind of money it was
- Columns: `Month Short` — **sort by `Month Sort`** (right-click field → Sort → Field → `Month Sort`).
- Rows: `Amount BYN`. Colour: `Spend Class Meaning`. Mark: **Bar**, stacked.
- Colours: Consumption `#c3f53c`, lending `#7cc0ff`, Other `#ff9a5a`.
- Label: `SUM([Amount BYN])` aligned top, white 9pt.

### W2 · Consumption month by month — a spike, not a climb
- Columns: `Month Short` (same sort). Rows: `Spent BYN (zero filled)`. Mark: **Line**.
- Analytics pane → **Reference Line** → Constant → `850.18`, dashed, label `typical month`.
- Add `Change vs Previous Month` on the **Label** shelf, Table Calculation → **Compute Using → Month Short**.
- Title: *"September +1,695 (+218.4%), October −1,514 (−61.3%) — one purchase, not a trend"*.

### W3 · Category × month heatmap
- Rows `Category`, Columns `Month Short`. Mark: **Square**, Size at maximum, no border.
- Colour: `Difference vs Typical` → **Diverging**, centre **0**, lime above / orange below.
- Right-click the `Month Short` pill → **Show Missing Values** so the 45 quiet months appear, and use `Spent BYN (zero filled)` so they render as 0 rather than blank.
- Filter the sheet to `Spend Class = Consumption` → 11 × 12 = **132 marks**, 45 of them flat.

### W4 · Recurring candidates
- Rows `Category`, Columns `MIN([Typical Month BYN])`. Filter `Recurring Flag = Y`. Sort descending.
- Label: the measure, 2 decimals; add `Months Present` to Tooltip.

### W5 · KPI strip
- Text marks, or five separate sheets on the dashboard: **14,860 BYN** total outflow · **37.1%** not consumption · **661.09 BYN** regular-month cost · **7 of 12** recurring categories · **132** grid rows.

## 5. Dashboard (8 min)

- New Dashboard, size **Fixed 1100 × 800**.
- Layout: KPI strip on top (W5), then W1 and W2 side by side, W3 heatmap full width, W4 bottom right.
- Add a **text object** with the honesty layer — this is the part that makes it analysis rather than decoration:

> No budget column — the baseline is a typical month (total ÷ 11), not a plan.
> No merchant or service column — no subscription can be named or cancelled from this data.
> 661.09 BYN is what regular spending costs, not a saving.
> `Other` (2,699 BYN) is uninterpretable; `Loan given` (2,809 BYN) is reversible — the income file shows 2,759 BYN of debt returns.
> Amounts carry ±20% anonymising noise: read shape and direction, not decimals.

## 6. Publish (5 min)

- **Server → Tableau Public → Save to Tableau Public**. Free account, and it produces the **public link** you can put on the portfolio card — this is the one BI artefact that gives you a shareable URL.
- Name it `Personal Budget & Subscription Audit — Jan–Nov 2025`.
- Keep the workbook name free of personal identifiers: the data is CC0 and anonymised, but the profile is public.
- In Tableau Public you can also grab an embed code for `project4.html` — it is an iframe to Tableau's servers, so the offline single-file dashboard stays the fallback that never breaks.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| "Cannot mix aggregate and non-aggregate arguments" | `FIXED` LOD used next to a row-level measure | wrap the LOD in `MIN()` (as written above) |
| Heatmap shows 154 marks | `Spend Class` filter missing | filter the sheet to Consumption |
| Quiet months vanish | no zero rows in the file | **Show Missing Values** + the `ZN(...)` measure |
| Months in alphabetical order | text axis | sort `Month Short` by `Month Sort` |
| `Change vs Previous Month` all null | table calc direction | Table Calculation → Compute Using → `Month Short` |
| Regular Month Cost shows per-row values | measure in a dimension context | put it on a KPI sheet with no dimensions, or aggregate with `MIN()` |
| Numbers differ from the notebook | date/extract filters | compare against `EXPECTED-VALUES.md` before trusting the chart |

## What stays out of the workbook

- A **"total overspend"** tile. The baseline is a typical month, so monthly differences cancel to zero by construction.
- A **"savings found"** tile. 661.09 BYN is a cost.
- A **subscription list with service names**. There is no merchant, service, note or usage column.
