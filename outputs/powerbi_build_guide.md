# Power BI Build Guide — DAX Time-Intelligence Pack (Mini #28)

**SAMPLE / DEMO data only.** Fictional shop "Noor Electronics",
fictional sales, fictional targets. Never claimed as real client
or real business data.

This guide builds the pack's dashboard in Power BI Desktop,
measure by measure. Every measure has a verified expected value
from an independent SQL cross-check (the `sql/` files) — paste
the measure, filter to Jan–Jun 2026, and the card must show the
value printed here. If it does not, the check table in step 7
says where to look.

This pack is the time-intelligence companion to Mini #26: it
uses the SAME Noor Electronics monthly series (same CSVs, same
numbers), so every value here agrees with Mini #26. Mini #26
taught the 10 business measures; this pack teaches the 10 time
functions the DAX job signal names — YTD/QTD/MTD, prior year,
YoY, rolling averages, and the two "vs prior" comparisons.

## What you need

- Power BI Desktop (free, Windows).
- This repo: `data/raw/*_SAMPLE.csv` (or `data/demo.db`, the
  SQLite database — Power BI reads SQLite through ODBC, but the
  CSVs are the simpler import).
- `dax/time_intelligence.dax` — all 10 measures, copy-paste ready.
- About 30 minutes.

## Step 1 — Get the data

1. Power BI Desktop → Home → Get data → Text/CSV.
2. Import all five files: `products_SAMPLE.csv`,
   `customers_SAMPLE.csv`, `orders_SAMPLE.csv`,
   `order_items_SAMPLE.csv`, `targets_SAMPLE.csv`.
3. In Power Query, check each table loads with the right types:
   `order_date` as Date, `discount_pct` as Decimal Number,
   money columns as Whole Number, `targets[month]` as Date.
4. Load. You should see 9 products, 300 customers, 1,213 orders,
   2,224 lines, 18 target rows.

## Step 2 — Build the model

Model view → drag to create these relationships (all
single-direction, one-to-many, filter flowing from the one side
to the many side; see `outputs/model_diagram.png`):

| From (one) | To (many) | Type |
|---|---|---|
| `customers[customer_code]` | `orders[customer_code]` | 1–* |
| `orders[order_id]` | `order_items[order_id]` | 1–* |
| `products[product_code]` | `order_items[product_code]` | 1–* |

The two Date relationships are added in step 3, after the Date
table exists. Do NOT relate `targets` to `orders` — targets
relate to TIME, never to transactions.

## Step 3 — Create the Date table

Modelling → New table, paste this, then Table tools → Mark as
date table → `Date`:

```dax
Date =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2025, 1, 1 ), DATE ( 2026, 6, 30 ) ),
    "Year", YEAR ( [Date] ),
    "MonthNo", MONTH ( [Date] ),
    "Month", FORMAT ( [Date], "mmm yyyy" ),
    "Quarter", "Q" & FORMAT ( [Date], "q" )
)
```

Every measure in this pack needs this table — M01/M02/M03 use
TOTALYTD/TOTALQTD/TOTALMTD, M04/M05/M08/M09 use
SAMEPERIODLASTYEAR, M06/M07/M10 use DATESINPERIOD. It must
cover 2025 as well as 2026: a Date table that starts in 2026
makes every prior-year and rolling measure return blank.

Now add the two Date relationships in Model view — without the
first one the Date table cannot filter orders and no
time-intelligence measure can return its verified value:

| From | To | Type |
|---|---|---|
| `'Date'[Date]` | `orders[order_date]` | 1–* |
| `'Date'[Date]` | `targets[month]` | 1–1, filter Date → targets |

## Step 4 — Add the Net Revenue calculated column

Select the `order_items` table → Modelling → New column, paste:

```dax
Net Revenue =
order_items[quantity]
    * order_items[unit_price_pkr]
    * ( 1 - RELATED ( orders[discount_pct] ) )
```

Every revenue measure below sums this column, so the discount
logic lives in exactly one place. Check it: a table visual of
`order_items[Net Revenue]` summed for Jan–Jun 2026 must show
PKR 7,715,820.

## Step 5 — Paste the base measure and the 10 measures

Modelling → New measure, one at a time. Paste the base measure
first — every time-intelligence measure below calls it:

```dax
Total Revenue =
SUM ( order_items[Net Revenue] )
```

Then paste M01–M10. The DAX for each is in
`dax/time_intelligence.dax` (with the explanation and the common
mistake beside it) and repeated below. Format the `%` measures as
Percentage (2 decimals) and the PKR measures as Whole Number
with a thousands separator.

### M01 — Total Revenue YTD

```dax
TOTALYTD ( [Total Revenue], 'Date'[Date] )
```

**What it does.** Revenue accumulated since 1 January — the whole year so far in one number. The same measure, untouched, shows the Q1 total when the visual is filtered to March and the half-year total when filtered to June.

**Verified value.** PKR 7,715,820 at June 2026 (PKR 2,921,940 at March 2026).

**Common mistake.** Writing YTD as a SUM over a hard-coded date range — that works in June and breaks the moment the visual moves to another month. TOTALYTD moves with the filter context.

### M02 — Total Revenue QTD

```dax
TOTALQTD ( [Total Revenue], 'Date'[Date] )
```

**What it does.** Revenue accumulated since the first day of the current quarter — the quarter so far in one number. Q2 2026 is PKR 4,793,880: the promo quarter, 62.13% of the whole half, in three months. The same measure shows Q1's PKR 2,921,940 when the visual is filtered to March.

**Verified value.** Q2 2026: PKR 4,793,880 (Apr 1,524,010 · May 3,054,700 · Jun 4,793,880). Q1 2026: PKR 2,921,940.

**Common mistake.** TOTALYTD in a quarterly visual — YTD keeps accumulating past the quarter boundary, so April shows the whole year's PKR 4,445,950 instead of the quarter's PKR 1,524,010.

### M03 — Total Revenue MTD

```dax
TOTALMTD ( [Total Revenue], 'Date'[Date] )
```

**What it does.** Revenue accumulated since the first day of the current month. On a monthly grain it equals the month's own revenue — which is the point: MTD is the measure that makes a daily visual accumulate correctly inside the month.

**Verified value.** PKR 1,739,180 at June 2026 (June's own net revenue).

**Common mistake.** Expecting MTD to differ from the month total on a monthly visual and 'fixing' it — on monthly grain MTD IS the month. The difference only appears on daily grain.

### M04 — Prior Year Revenue

```dax
CALCULATE ( [Total Revenue], SAMEPERIODLASTYEAR ( 'Date'[Date] ) )
```

**What it does.** The same period, one year ago — the raw number every YoY comparison is built from. Filter the visual to Jan–Jun 2026 and SAMEPERIODLASTYEAR shifts it to Jan–Jun 2025: PKR 5,210,330 for the half, PKR 1,000,280 for June alone.

**Verified value.** June 2026: PKR 1,000,280 (prior half total PKR 5,210,330).

**Common mistake.** A Date table that starts in 2026 — SAMEPERIODLASTYEAR then has no 2025 to shift to, returns blank, and the measure silently shows nothing (no error, no warning).

### M05 — YoY Revenue Growth %

```dax
DIVIDE ( [Total Revenue] - [Prior Year Revenue], [Prior Year Revenue] )
```

**What it does.** This month vs the same month last year, as a percent — like with like, so seasonality and the promo calendar cancel out. June 2026 grew 73.87% on June 2025, but May grew 84.67% — the biggest YoY month — because May 2025 was the second-weakest month of H1 2025 while May 2026 was a promo month.

**Verified value.** June +73.87% (PKR 1,739,180 vs PKR 1,000,280). Half: +48.09% (PKR 7,715,820 vs PKR 5,210,330).

**Common mistake.** Comparing H1 2026 with the WHOLE of 2025 (PKR 10,831,570) — that makes growth look negative. YoY compares the SAME period, never a half with a full year.

### M06 — Rolling 3-Month Average Revenue

```dax
DIVIDE ( CALCULATE ( [Total Revenue], DATESINPERIOD ( 'Date'[Date], LASTDATE ( 'Date'[Date] ), -3, MONTH ) ), 3 )
```

**What it does.** The average monthly revenue over the current month and the two before it — a short smoothing window that takes the edge off single-month noise without hiding the trend. June 2026's 3-month average is PKR 1,597,960 against March's PKR 973,980: the promo, smoothed into a level.

**Verified value.** PKR 1,597,960.00 at June 2026 (March 2026: PKR 973,980.00).

**Common mistake.** AVERAGEX over DATESINPERIOD — that iterates DAYS, so the result is the average DAILY revenue (~PKR 53,000 for June), not the average MONTHLY revenue. Sum the window, divide by 3.

### M07 — Rolling 12-Month Average Revenue

```dax
DIVIDE ( CALCULATE ( [Total Revenue], DATESINPERIOD ( 'Date'[Date], LASTDATE ( 'Date'[Date] ), -12, MONTH ) ), 12 )
```

**What it does.** The average monthly revenue over the trailing 12 months — the long smoothing window that turns a noisy monthly series into a run-rate. June 2026's 12-month average is PKR 1,111,421.67, up from December 2025's PKR 902,630.83.

**Verified value.** PKR 1,111,421.67 at June 2026 (Dec 2025: PKR 902,630.83).

**Common mistake.** Dividing by 12 when the window holds fewer than 12 months — early in a series the window is short and the average is overstated. This pack's 18 months give every 2026 month a full 12-month window.

### M08 — YTD vs Prior YTD %

```dax
DIVIDE ( [Total Revenue YTD] - CALCULATE ( [Total Revenue YTD], SAMEPERIODLASTYEAR ( 'Date'[Date] ) ), CALCULATE ( [Total Revenue YTD], SAMEPERIODLASTYEAR ( 'Date'[Date] ) ) )
```

**What it does.** This year's revenue so far vs last year's revenue so far (same month), as a percent — the fairest year-on-year comparison, because both sides are year-to-date at the same point in the year. At June the shop is +48.09% ahead; at March it was only +17.94% ahead, so most of the year's outperformance was bought in the promo quarter.

**Verified value.** +48.09% at June 2026 (YTD PKR 7,715,820 vs prior YTD PKR 5,210,330). March: +17.94%.

**Common mistake.** Comparing this year's YTD with last year's FULL-year total (PKR 10,831,570) — that makes the shop look 28.77% behind when it is actually 48.09% ahead. Both sides must be year-to-date at the same month.

### M09 — QTD vs Prior QTD %

```dax
DIVIDE ( [Total Revenue QTD] - CALCULATE ( [Total Revenue QTD], SAMEPERIODLASTYEAR ( 'Date'[Date] ) ), CALCULATE ( [Total Revenue QTD], SAMEPERIODLASTYEAR ( 'Date'[Date] ) ) )
```

**What it does.** This quarter so far vs the same quarter last year, as a percent — the quarterly version of M08, and the measure that isolates the promo. Q2 2026 is +75.42% on Q2 2025; Q1 2026 is only +17.94% on Q1 2025. The gap between the two quarters is the promo quarter, measured cleanly.

**Verified value.** Q2: +75.42% (PKR 4,793,880 vs PKR 2,732,830). Q1: +17.94% (PKR 2,921,940 vs PKR 2,477,500).

**Common mistake.** Comparing the quarter with the prior QUARTER (Q2 2026 vs Q1 2026) — that is a quarter-on-quarter change, not a year-on-year one. SAMEPERIODLASTYEAR shifts by a year, never by a quarter.

### M10 — Trailing 12M Revenue

```dax
CALCULATE ( [Total Revenue], DATESINPERIOD ( 'Date'[Date], LASTDATE ( 'Date'[Date] ), -12, MONTH ) )
```

**What it does.** The total revenue of the last 12 months ending in the current month — the 'last twelve months' (LTM) number every annual report quotes. At June 2026 it is PKR 13,337,060 (Jul 2025 – Jun 2026): the first time the shop's trailing year passes PKR 13 million. Unlike YTD it never resets in January.

**Verified value.** PKR 13,337,060 at June 2026 (Dec 2025: PKR 10,831,570).

**Common mistake.** Building the trailing 12 months as 'this year + last year' — YTD plus the prior full year double-counts the overlap and overstates the total. DATESINPERIOD with -12 MONTH is exactly one 12-month window.

## Step 6 — Build the dashboard

Four visuals, one per preview chart in `outputs/` (drawn from the
same numbers, so your visuals must match them):

1. **YTD vs prior YTD** — clustered column chart of
   `[Total Revenue YTD]` and `[Prior Year Revenue]`-based YTD by
   month, with `[YTD vs Prior YTD %]` as data labels
   (`chart_ytd_vs_prior_ytd.png`).
2. **Rolling averages** — clustered column chart of
   `[Total Revenue]` by month with `[Rolling 3-Month Average
   Revenue]` and `[Rolling 12-Month Average Revenue]` as lines
   (`chart_rolling_averages.png`).
3. **YoY growth** — clustered column chart of `[YoY Revenue
   Growth %]` by month, with the half-year +48.09% as a reference
   line (`chart_yoy_growth.png`).
4. **QTD vs prior QTD** — clustered column chart of the 2026
   quarter against the 2025 quarter, with `[QTD vs Prior QTD %]`
   as data labels (`chart_qtd_vs_prior_qtd.png`).

Put the six KPI cards across the top: Total Revenue YTD, Total
Revenue QTD, YoY Revenue Growth %, YTD vs Prior YTD %,
Rolling 3-Month Average Revenue, Trailing 12M Revenue. Add a
Year–Month slicer from the `'Date'` table.

## Step 7 — Check your numbers

Filter every visual to Jan–Jun 2026 and compare with this table.
Every value was cross-checked in SQL (`sql/m01..m10`); a DAX card
that disagrees is a model error, not a data error.

| Measure | Expected value |
|---|---|
| M01 Total Revenue YTD (June) | PKR 7,715,820 |
| M02 Total Revenue QTD (June, Q2) | PKR 4,793,880 |
| M03 Total Revenue MTD (June) | PKR 1,739,180 |
| M04 Prior Year Revenue (June 2025) | PKR 1,000,280 |
| M05 YoY Revenue Growth % (June) | +73.87% |
| M06 Rolling 3-Month Average Revenue (June) | PKR 1,597,960.00 |
| M07 Rolling 12-Month Average Revenue (June) | PKR 1,111,421.67 |
| M08 YTD vs Prior YTD % (June) | +48.09% |
| M09 QTD vs Prior QTD % (Q2) | +75.42% |
| M10 Trailing 12M Revenue (June) | PKR 13,337,060 |

If a card is wrong, check in this order: (1) the relationships in
step 2 — a missing or wrong-direction relationship is the cause
nine times out of ten; (2) the Date table is marked as a date
table and covers 2025–2026 — a Date table that starts in 2026
makes every prior-year and rolling measure return blank; (3) the
base measure `[Total Revenue]` exists and sums `[Net Revenue]`,
because every measure in this pack calls it; (4) the `[Net
Revenue]` calculated column is on `order_items`, not on `orders`.

## What the numbers say

- The half grew 48.09% on last year (PKR 7,715,820 vs
  PKR 5,210,330) — but the growth was promo-bought: the YTD-vs-
  prior-YTD lead was only +17.94% at March and widened to
  +48.09% by June, and the quarter split says the same thing —
  Q1 +17.94%, Q2 +75.42%. The promo quarter did the year.
- May is the biggest YoY month (+84.67%) — but that is a base
  effect as much as a promo effect: May 2025 was the second-weakest
  month of H1 2025 (PKR 828,900). A percent without its prior-year
  number is a headline, not an answer.
- The run-rate tells the same story two ways: the 3-month
  average at June is PKR 1,597,960, the 12-month average is
  PKR 1,111,421.67. The gap between them is the promo — the
  short window has already absorbed it, the long window still
  holds six quiet 2025 months.
- Trailing 12M revenue passed PKR 13 million for the first time
  (PKR 13,337,060 at June 2026, up from PKR 10,831,570 for
  calendar 2025) — the annual headline, and unlike YTD it never
  resets in January, so it reads the same way in every month.
- Q2 is 62.13% of the half's revenue (PKR 4,793,880 of
  PKR 7,715,820). A dashboard that only shows YTD hides that
  concentration; QTD is the measure that makes it visible.

---

*Basis: 1,213 orders, 2,224 lines, Jan 2025 – Jun 2026; headline*
*measures on Jan–Jun 2026 (550 orders, 1,016 lines). Same monthly*
*series as Mini #26 — every number here agrees with Mini #26.*
*Every number recomputed from data/raw/*_SAMPLE.csv by*
*src/checks.py. Full pack: Mini #28 — Power BI DAX*
*Time-Intelligence Pack.*
