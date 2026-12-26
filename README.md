# Mini #28 — Power BI DAX Time-Intelligence Pack

**Status:** built, verified and published on GitHub.

**SAMPLE / DEMO data only.** Fictional store, fictional sales,
fictional targets. Never claimed as real client work.

**Why this pack:** Data Analysis Expressions (DAX) holds rank 30
on the remote board a third day in the daily market watch, and
Mini #26 covered the DAX business measures — but the time
functions the DAX signal names (YTD/QTD/MTD, rolling averages,
YoY, SAMEPERIODLASTYEAR) had no pack of their own. This pack is
that pack: the 10 time-intelligence DAX measures, each with a
plain-English explanation of what it does and WHEN to use it, a
verified expected value on SAMPLE data, and the common mistake
that breaks it (usually a Date-table or window gotcha). Every
measure ships as its own `.sql` file that computes the same
result independently, so anyone can check the DAX answer against
SQL — the DAX value is never taken on trust. The pack also ships
a step-by-step build guide (`outputs/powerbi_build_guide.md` +
`.pdf`) that takes the reader from five CSVs to a working
dashboard in about 30 minutes.

This pack is the time-intelligence companion to Mini #26: it
uses the SAME Noor Electronics monthly series (same CSVs, same
numbers), so every value here agrees with Mini #26.

## Business question

"How is the business doing *over time* — this year so far, this
quarter so far, this month so far, against last year, and on a
smoothed run-rate — and what should each of those numbers
actually return?"

## What is inside

| File | What it does |
|---|---|
| `dax/time_intelligence.dax` | All 10 measures + the base measure, copy-paste ready, with the calculated column, the Date table, and one common-mistake note per measure |
| `outputs/powerbi_build_guide.md` | Step-by-step build: import → model → Date table → column → base measure → 10 measures → 4 visuals → check table |
| `outputs/powerbi_build_guide.pdf` | The same guide as a PDF (4 pages) |
| `outputs/measure_results.csv` | One row per measure: DAX, expected value, SQL value, match |
| `outputs/summary.json` | Every verified headline number, machine-readable |
| `outputs/test_results.json` | The automated check run: how many checks passed |
| `outputs/model_diagram.png` | The star schema — fact table, 4 dimensions, Date table |
| `outputs/chart_ytd_vs_prior_ytd.png` | YTD 2026 vs prior YTD bars + gap % labels |
| `outputs/chart_rolling_averages.png` | Monthly revenue bars + rolling 3M and 12M average lines |
| `outputs/chart_yoy_growth.png` | Monthly YoY % bars + half-year reference line |
| `outputs/chart_qtd_vs_prior_qtd.png` | Q1/Q2 2026 vs Q1/Q2 2025 bars + gap % labels |
| `outputs/measure_01_ytd_revenue.csv` | M01 output — 6 rows, monthly revenue + YTD |
| `outputs/measure_02_qtd_revenue.csv` | M02 output — 6 rows, monthly revenue + QTD |
| `outputs/measure_03_mtd_revenue.csv` | M03 output — 6 rows, monthly revenue + MTD |
| `outputs/measure_04_prior_year_revenue.csv` | M04 output — 6 rows, monthly revenue + prior-year month |
| `outputs/measure_05_yoy_revenue_growth.csv` | M05 output — 6 rows, monthly revenue + YoY % |
| `outputs/measure_06_rolling_3m_avg.csv` | M06 output — 6 rows, monthly revenue + 3-month average |
| `outputs/measure_07_rolling_12m_avg.csv` | M07 output — 6 rows, monthly revenue + 12-month average |
| `outputs/measure_08_ytd_vs_prior_ytd.csv` | M08 output — 6 rows, YTD + prior YTD + gap % |
| `outputs/measure_09_qtd_vs_prior_qtd.csv` | M09 output — 2 rows, Q1/Q2 vs prior Q1/Q2 + gap % |
| `outputs/measure_10_trailing_12m_revenue.csv` | M10 output — 6 rows, trailing 12M total + average |
| `sql/m01_ytd_revenue.sql` | M01 — Total Revenue YTD (SQL cross-check) |
| `sql/m02_qtd_revenue.sql` | M02 — Total Revenue QTD |
| `sql/m03_mtd_revenue.sql` | M03 — Total Revenue MTD |
| `sql/m04_prior_year_revenue.sql` | M04 — Prior Year Revenue |
| `sql/m05_yoy_revenue_growth.sql` | M05 — YoY Revenue Growth % |
| `sql/m06_rolling_3m_avg.sql` | M06 — Rolling 3-Month Average Revenue |
| `sql/m07_rolling_12m_avg.sql` | M07 — Rolling 12-Month Average Revenue |
| `sql/m08_ytd_vs_prior_ytd.sql` | M08 — YTD vs Prior YTD % |
| `sql/m09_qtd_vs_prior_qtd.sql` | M09 — QTD vs Prior QTD % |
| `sql/m10_trailing_12m_revenue.sql` | M10 — Trailing 12M Revenue |
| `data/schema.sql` | Clean typed schema — 5 tables, real keys |
| `data/raw/products_SAMPLE.csv` | 9 products, catalogue price + unit cost |
| `data/raw/customers_SAMPLE.csv` | 300 fictional customers, 12 cities |
| `data/raw/orders_SAMPLE.csv` | 1,213 orders, Jan 2025 – Jun 2026, with discount_pct |
| `data/raw/order_items_SAMPLE.csv` | 2,224 order lines |
| `data/raw/targets_SAMPLE.csv` | 18 monthly revenue targets |
| `data/demo.db` | SQLite database, rebuilt by `src/build.py` (not uploaded to GitHub) |
| `data/README.md` | Data dictionary + the planted story + totals |
| `src/generate_data.py` | Regenerates all SAMPLE CSVs (fixed seed 20261126, byte-identical to Mini #26) |
| `src/build.py` | Builds the DB, runs all 10 queries, draws the charts + model diagram, renders the build guide (MD + PDF) + summary.json |
| `src/checks.py` | Checks as code — every number re-derived from the raw CSVs |
| `src/run_tests.py` | Test runner — runs checks.py, prints PASS/FAIL |
| `requirements.txt` | matplotlib + numpy + reportlab |

![YTD 2026 vs prior YTD](outputs/chart_ytd_vs_prior_ytd.png)

## Key numbers (real numbers, recomputed from the raw CSVs)

| KPI | Value |
|---|---|
| Orders / lines / units (Jan 2025 – Jun 2026) | 1,213 / 2,224 / 3,319 |
| Orders / lines / units (H1 2026) | 550 / 1,016 / 1,511 |
| Net revenue (full period) | PKR 18,547,390 |
| Net revenue 2025 / H1 2026 | PKR 10,831,570 / PKR 7,715,820 |
| Net revenue H1 2025 | PKR 5,210,330 |
| Monthly net revenue, H1 2026 | Jan 962,950 · Feb 969,380 · Mar 989,610 · Apr 1,524,010 · May 1,530,690 · Jun 1,739,180 |
| YTD revenue | Mar 2026 PKR 2,921,940 · Jun 2026 PKR 7,715,820 |
| QTD revenue | Q1 2026 PKR 2,921,940 · Q2 2026 PKR 4,793,880 (62.13% of the half) |
| YoY growth, H1 2026 | +48.09% (PKR 7,715,820 vs PKR 5,210,330) |
| YoY growth by month, 2026 | Jan +15.11% · Feb +21.92% · Mar +17.00% · Apr +68.65% · May +84.67% · Jun +73.87% |
| YTD vs prior YTD | Mar +17.94% · Jun +48.09% — most of the lead came in Q2 |
| QTD vs prior QTD | Q1 +17.94% · Q2 +75.42% — the promo quarter did the year |
| Rolling 3-month average | Mar 2026 PKR 973,980.00 · Jun 2026 PKR 1,597,960.00 |
| Rolling 12-month average | Dec 2025 PKR 902,630.83 · Jun 2026 PKR 1,111,421.67 (+23.13%) |
| Trailing 12M revenue | Dec 2025 PKR 10,831,570 · Jun 2026 PKR 13,337,060 |
| Checks | 355 checks, all passing — run `python3 src/checks.py` |

## The 10 measures

| # | Measure | DAX (core) | Verified value |
|---|---|---|---|
| M01 | Total Revenue YTD | `TOTALYTD ( [Total Revenue], 'Date'[Date] )` | PKR 7,715,820 (at June) |
| M02 | Total Revenue QTD | `TOTALQTD ( [Total Revenue], 'Date'[Date] )` | PKR 4,793,880 (Q2) |
| M03 | Total Revenue MTD | `TOTALMTD ( [Total Revenue], 'Date'[Date] )` | PKR 1,739,180 (June) |
| M04 | Prior Year Revenue | `SAMEPERIODLASTYEAR ( 'Date'[Date] )` | PKR 1,000,280 (June 2025) |
| M05 | YoY Revenue Growth % | `DIVIDE ( [Total Revenue] - [Prior Year Revenue], [Prior Year Revenue] )` | +73.87% (June) |
| M06 | Rolling 3-Month Average Revenue | `DATESINPERIOD ( ..., -3, MONTH )` / 3 | PKR 1,597,960.00 (June) |
| M07 | Rolling 12-Month Average Revenue | `DATESINPERIOD ( ..., -12, MONTH )` / 12 | PKR 1,111,421.67 (June) |
| M08 | YTD vs Prior YTD % | `SAMEPERIODLASTYEAR` on `[Total Revenue YTD]` | +48.09% (June) |
| M09 | QTD vs Prior QTD % | `SAMEPERIODLASTYEAR` on `[Total Revenue QTD]` | +75.42% (Q2) |
| M10 | Trailing 12M Revenue | `DATESINPERIOD ( ..., -12, MONTH )` | PKR 13,337,060 (June) |

## What the pack teaches

1. **YTD, QTD and MTD reset on different boundaries.** YTD
   resets 1 January, QTD resets 1 April, MTD resets on the 1st
   of the month. April's YTD is PKR 4,445,950, its QTD is
   PKR 1,524,010, its MTD is PKR 1,524,010 — three different
   answers to "how much so far", and the right one is the one
   that matches the question.
2. **Time intelligence needs a real Date table — and a long
   enough one.** TOTALYTD, TOTALQTD, TOTALMTD, SAMEPERIODLASTYEAR
   and DATESINPERIOD all read the Date table, not the order
   dates. A Date table that starts in 2026 makes every
   prior-year and rolling measure return blank, silently.
3. **YoY compares the SAME period.** H1 2026 vs H1 2025 is
   +48.09%. H1 2026 vs the whole of 2025 (PKR 10,831,570) would
   look negative — and it is the most common YoY error in the
   wild. This pack ships 18 months of data precisely so the
   comparison is real, not invented.
4. **A percent hides its base.** May 2026 grew +84.67% — the
   biggest YoY month of the half — but May 2025 was the second-weakest
   month of H1 2025 (PKR 828,900) while May 2026 was a promo month.
   The percent is a headline; the prior-year number (M04) is
   the answer.
5. **A rolling average is a sum divided by months, not an
   average of days.** AVERAGEX over DATESINPERIOD iterates days,
   so it returns the average DAILY revenue (~PKR 53,000 for
   June), not the average MONTHLY revenue (PKR 1,597,960).
   Sum the window with CALCULATE, DIVIDE by the month count.
6. **Two run-rates tell one story.** The 3-month average at
   June is PKR 1,597,960, the 12-month average is
   PKR 1,111,421.67. The gap between them is the promo — the
   short window has already absorbed it, the long window still
   holds six quiet 2025 months. One average alone lies by
   omission.
7. **YTD vs prior YTD is the fairest comparison.** Both sides
   are year-to-date at the same month, so the monthly path of
   the measure is the story: +17.94% at March, +48.09% at June
   — most of the year's outperformance was bought in the promo
   quarter, not earned steadily.
8. **QTD vs prior QTD isolates the quarter.** Q2 +75.42% vs
   Q1 +17.94% is the promo quarter measured cleanly — no single
   month, no full half. Comparing a quarter with the PRIOR
   quarter instead answers a different question (seasonality,
   not growth).
9. **Trailing 12M never resets.** YTD resets every January, so
   a June YTD and a March YTD are different lengths. Trailing
   12M is always twelve months long, so it reads the same way
   in every month — and it is the annual headline every report
   quotes (PKR 13,337,060 at June 2026, first time past 13M).
10. **Windows cross the year boundary — in DAX and in SQL.**
    January 2026's 3-month average uses November–December 2025.
    DATESINPERIOD crosses the boundary correctly; a hand-rolled
    "same year" filter does not — and in SQL a WHERE that
    filters to 2026 before the window function runs silently
    computes the wrong average (this pack caught exactly that
    bug during its own build; see `sql/m06_rolling_3m_avg.sql`).

## Verified numbers

| KPI | Value |
|---|---|
| YTD at June 2026 | PKR 7,715,820 |
| QTD at June 2026 (Q2) | PKR 4,793,880 |
| MTD at June 2026 | PKR 1,739,180 |
| Prior Year Revenue (June 2025) | PKR 1,000,280 |
| YoY growth (June) | +73.87% |
| Rolling 3-month average (June) | PKR 1,597,960.00 |
| Rolling 12-month average (June) | PKR 1,111,421.67 |
| YTD vs prior YTD (June) | +48.09% |
| QTD vs prior QTD (Q2) | +75.42% |
| Trailing 12M revenue (June) | PKR 13,337,060 |
| Checks | 355 checks, all passing — run `python3 src/checks.py` |

Verification: `python3 src/checks.py` — every headline number is
recomputed from the raw CSVs with the standard library only (no
pandas) and compared against every output CSV, summary.json,
measure_results.csv, the build guide (MD + PDF),
dax/time_intelligence.dax and this README; every query is re-run
against a freshly rebuilt database and its output byte-compared
with the shipped CSVs; the chart PNGs are checked to be real PNGs
of at least 800×500 px and over 10 KB; and the generator re-run
is byte-compared for determinism (see `src/checks.py`).

## How to run it

1. Install the dependencies: `pip install -r requirements.txt`
   (matplotlib + numpy + reportlab; the checks themselves are
   standard library only).
2. Read `dax/time_intelligence.dax` — that is the deliverable —
   and `outputs/powerbi_build_guide.md` for the step-by-step build.
3. To regenerate the sample data: `python3 src/generate_data.py`.
4. To rebuild the database and re-run all 10 measures (charts +
   model diagram + guide included): `python3 src/build.py`.
5. To check it: `python3 src/checks.py`.
6. Or run the test suite: `python3 src/run_tests.py`.
7. To run a single measure by hand:
   `sqlite3 data/demo.db < sql/m05_yoy_revenue_growth.sql`.
8. To practise on your own data: replace the raw CSVs (same
   columns) and re-run steps 4–6 only — do NOT re-run step 3, it
   regenerates the sample data and would overwrite your files.

## Two traps this pack teaches

- **May's +84.67% is a base effect as much as a promo effect.**
  May 2025 was the second-weakest month of H1 2025 (PKR 828,900); May 2026
  was a promo month (PKR 1,530,690). The YoY percent alone says
  "explosive growth"; the two numbers together say "a promo month
  against a weak base". Always read a YoY % with its prior-year
  number.
- **A window filtered too early lies silently.** In SQL, a
  `WHERE month >= '2026-01'` on the same SELECT as a window
  function filters BEFORE the window runs — January 2026's
  3-month average came out as its own month divided by 3
  (PKR 320,983.33) instead of PKR 1,057,600.00. The fix is to
  compute the window over the full 18-month series first, then
  filter. DAX has the same trap in reverse: a hand-rolled
  "same year" filter stops the window at the year boundary.

## Limits

- **SAMPLE data only.** The store, the sales, the customers and
  the targets are invented to teach the measures.
- **The story is planted, not found.** Real business stories are
  messier — the promo effect, the weak category and the strong
  channel would overlap and need untangling. This pack plants
  each thread cleanly so the measure, not the untangling, is
  what gets practised.
- **One shop, 18 months, no prior-year promo.** 2025 has no
  Eid-sale promo, so the YoY comparison mixes a promo half with
  a quiet half — the pack says so instead of pretending the
  halves are like-for-like.
- **The .pbix is built by the reader, not shipped.** Power BI
  Desktop is Windows-only, so there is no `.pbix` file in this
  repo — the guide builds it step by step, and the check table
  in step 7 proves each measure landed correctly. The preview
  charts in `outputs/` are the visuals the guide tells the
  reader to build.
- **DAX is verified by SQL, not executed.** DAX runs inside
  Power BI, which this build cannot execute — so every expected
  value is computed independently in SQL and the guide's check
  table tells the reader exactly what each card must show. A DAX
  measure that returns a different number is a model error (see
  the guide's step 7), not a data error.
- **MTD on monthly grain is the month itself.** The pack's data
  is monthly, so MTD equals the month's revenue by construction.
  The measure earns its keep on daily grain, which this pack
  cannot demonstrate — the guide says so instead of pretending
  otherwise.

## Published

Published on GitHub: https://github.com/mhkh-stock/mini28-powerbi-dax-time-intelligence (built and verified locally 8 Dec 2026).
