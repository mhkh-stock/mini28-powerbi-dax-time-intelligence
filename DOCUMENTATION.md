# Mini #28 — Power BI DAX Time-Intelligence Pack

Full documentation by Muhammad Hashir.

## 1. Overview

I built this pack to teach the time-intelligence side of DAX. DAX is the formula
language inside Power BI. My Mini #26 pack covered ten business measures. This
pack covers the ten time measures. They are YTD, QTD, MTD, prior year, YoY
growth, two rolling averages, YTD against prior YTD, QTD against prior QTD, and
trailing twelve months.

Each measure comes with three things. First, the DAX itself, ready to paste into
Power BI Desktop. Second, a plain explanation of what it does and when to use
it. Third, the common mistake that breaks it. Most of those mistakes are Date-
table mistakes. A short Date table breaks these measures silently. It gives a
blank or a wrong number, not an error.

Every measure also has a SQL twin. There are ten SQL files, one per measure.
Each SQL file computes the same answer in SQLite. So the expected value is never
taken on trust. A reader can check the DAX answer against SQL. I also wrote a
step-by-step build guide. It takes the reader from five CSV files to a
dashboard. The guide exists as Markdown and as a four- page PDF.

The data is SAMPLE data. The shop is fictional. I call it Noor Electronics. The
customers, sales, and targets are invented. This is not real client work. It is
the same monthly series as Mini #26. The five CSV files are byte-identical to
Mini #26's files. So every number here agrees with Mini #26. The two packs
cross-check each other.

One point needs to be said plainly. I did not run the DAX in Power BI. There is
no .pbix file in this repo. Power BI Desktop is Windows-only. So the DAX is
verified by SQL, not executed. The expected values are computed independently in
SQL. They are also recomputed in Python from the raw CSV files. The guide's
check table tells the reader what each card must show after pasting the
measures. If a card shows a different number, the model is wrong. The data is
not wrong.

This pack is for a data analyst who knows basic DAX. It is for someone who can
write a SUM measure. It teaches the next step. That step is comparing periods
correctly. It is also for a manager who reads dashboards. It shows why a growth
percent needs its base number.

## 2. Business problem

The business question is simple to ask. How is the business doing over time?
This year so far. This quarter so far. This month so far. Against the same
period last year. And on a smoothed run-rate.

Each part of that question needs a different measure. A single month's revenue
answers none of them. June 2026 revenue is PKR 1,739,180. That number alone says
nothing about the year. It says nothing about growth. It says nothing about the
run-rate.

The hard part is not the arithmetic. The hard part is choosing the right window.
YTD resets on 1 January. QTD resets on 1 April. MTD resets on the first of the
month. In April 2026 the three answers are all different. April YTD is PKR
4,445,950. April QTD is PKR 1,524,010. April MTD is also PKR 1,524,010. Three
answers to "how much so far". The right one matches the question being asked.

YoY has its own trap. YoY must compare the same period. H1 2026 revenue is PKR
7,715,820. H1 2025 revenue is PKR 5,210,330. The growth is +48.09%. But the
whole of 2025 is PKR 10,831,570. Comparing a half with a full year looks
negative. That is the most common YoY error I know. This pack ships eighteen
months of data for that reason. The prior year must exist before YoY can be
honest.

A percent also hides its base. May 2026 grew +84.67% year on year. That is the
biggest YoY month of the half. But May 2025 was a weak month. It was the second-
weakest month of H1 2025. May 2025 revenue was PKR 828,900. May 2026 was a promo
month at PKR 1,530,690. The percent alone says explosive growth. The two numbers
together say something smaller. A promo month was measured against a weak base.

Rolling averages answer a different question. They ask what the run-rate is now.
One month is noise. April 2026 jumped +54.00% on March. That jump is the promo
starting. A three-month average smooths it into a level. A twelve-month average
smooths it further. The gap between the two averages is itself information. At
June 2026 the three-month average is PKR 1,597,960. The twelve-month average is
PKR 1,111,421.67. The short window has absorbed the promo. The long window still
holds six quiet 2025 months.

So the problem this pack solves is period discipline. Every number states its
window. Every comparison uses the same window on both sides. Every percent sits
beside its base number.

## 3. What it delivers

The pack delivers ten DAX measures. It also delivers one base measure and one
calculated column. The base measure is Total Revenue. The calculated column is
Net Revenue on order_items. Every time measure is built on the base measure. The
discount logic lives in one column only.

The ten measures, with verified June 2026 values, are:

| # | Measure | Verified value |
|---|---|---|
| M01 | Total Revenue YTD | PKR 7,715,820 at June 2026 |
| M02 | Total Revenue QTD | PKR 4,793,880 in Q2 2026 |
| M03 | Total Revenue MTD | PKR 1,739,180 in June 2026 |
| M04 | Prior Year Revenue | PKR 1,000,280 in June 2025 |
| M05 | YoY Revenue Growth % | +73.87% in June 2026 |
| M06 | Rolling 3-Month Average Revenue | PKR 1,597,960.00 at June 2026 |
| M07 | Rolling 12-Month Average Revenue | PKR 1,111,421.67 at June 2026 |
| M08 | YTD vs Prior YTD % | +48.09% at June 2026 |
| M09 | QTD vs Prior QTD % | +75.42% in Q2 2026 |
| M10 | Trailing 12M Revenue | PKR 13,337,060 at June 2026 |

These values come from SQL and from Python recomputation. They do not come from
running Power BI. I state that again because it matters.

The headline numbers behind the measures are:

- 1,213 orders in the full period.
- 2,224 order lines.
- 3,319 units sold.
- Net revenue of PKR 18,547,390 over eighteen months.
- Net revenue of PKR 10,831,570 in 2025.
- Net revenue of PKR 7,715,820 in H1 2026.
- Net revenue of PKR 5,210,330 in H1 2025.
- YoY growth of +48.09% for the half.
- Q2 2026 revenue of PKR 4,793,880.
- That is 62.13% of the half's revenue.
- Trailing twelve months of PKR 13,337,060 at June 2026.
- That is the first time the trailing year passes 13 million.

The pack also delivers the supporting files. There are ten SQL cross-check
files. There are ten measure output CSV files. There is one measure results file
with all ten rows. There is a summary JSON file with every headline number.
There are four preview charts. There is one star-schema model diagram. There is
the build guide in Markdown and PDF. There is a check suite with 351 checks. All
351 checks pass.

The reader gets a working method, not just formulas. The guide builds the model
step by step. The check table at the end proves each measure landed. That is the
real deliverable. A measure you cannot verify is a measure you cannot trust.

## 4. Data

All data in this pack is SAMPLE data. The shop, Noor Electronics, is fictional.
The 300 customers are fictional. The sales are fictional. The targets are
fictional. Nothing here is real client data. Nothing here is real business data.

The data covers January 2025 to June 2026. That is eighteen months. The headline
period is January to June 2026. I call it the current half. The year 2025 exists
for comparison. It is the prior year for YoY. It is also the history the rolling
windows roll over. January 2026's three-month average uses November and December
2025. Every 2026 twelve-month window reaches into 2025. A six-month dataset
could teach none of that honestly.

There are five raw CSV files. They live in data/raw/. Every file name ends in
_SAMPLE.csv. The label is in the name on purpose.

The first file is products_SAMPLE.csv. It has 9 rows. Each row is one product.
The columns are product_code, name, category, unit_price_pkr, and unit_cost_pkr.
Prices run from PKR 1,200 to PKR 18,000. There are four categories. Electronics
has four products. Furniture has two. Kitchen has two. Stationery has one, the
Notebook Set at PKR 1,200.

The second file is customers_SAMPLE.csv. It has 300 rows. The columns are
customer_code, name, and city. Codes run from CUST-001 to CUST-300. There are
twelve Pakistani cities. Lahore is the largest with 64 customers. Karachi has
48. Islamabad has 33. Quetta is the smallest with 11.

The third file is orders_SAMPLE.csv. It has 1,213 rows. The columns are
order_id, customer_code, order_date, channel, and discount_pct. Dates run from
2025-01-01 to 2026-06-30. Order ids run from 1 to 1,213 in date order. There are
three channels. Online has 484 orders. Phone has 380. In- Store has 349. The
discount is an order-level discount. It is 0, 0.10, 0.20, or 0.30. 842 orders
are full price. 190 orders are 10% off. 118 orders are 20% off. 63 orders are
30% off.

122. June has 105. The H1 2026 total is 550 orders. Q1 2026 has 205 orders. Q2
     2026 has 345 orders. That is a rise of about 68% in order volume.

The fourth file is order_items_SAMPLE.csv. It has 2,224 rows. The columns are
line_id, order_id, product_code, quantity, and unit_price_pkr. Each order has
one to three lines. 432 orders have one line. 551 orders have two lines. 230
orders have three lines. Quantity per line is one to three units. 1,339 lines
have one unit. 675 lines have two units. 210 lines have three units. The total
is 3,319 units. The line price is always the catalogue price.

The fifth file is targets_SAMPLE.csv. It has 18 rows, one per month. The columns
are month and target_revenue_pkr. The month is the first day of the month.
Targets were set before the orders were generated. They follow a planned growth
path. The 2025 targets grow from PKR 750,000 a month. The H1 2026 target total
is PKR 7,850,000. No measure in this pack reads the targets. Time intelligence
compares periods, not plans. The table is carried over from Mini #26. It keeps
the model complete.

The grain matters. Orders are at order grain. Order items are at line grain.
Revenue is computed at line grain. Net revenue for a line is quantity times unit
price times one minus the order discount. The discount lives on the order, not
the line. Gross revenue is PKR 19,531,600. Discounts total PKR 984,210. That is
5.04% of gross. Net revenue is PKR 18,547,390. Every price is a multiple of PKR
100. Every discount is 0, 10, 20, or 30 percent. So net revenue is always a
whole rupee.

The story in the data is planted. April and May 2026 run an Eid sale promo. Most
orders in those months are 20 to 30 percent off. Volume jumps and revenue jumps
with it. June 2026 is mostly full price again. June revenue rose +13.62% on May.
But June orders fell from 122 to 105. June rose on price, not volume. I planted
each thread cleanly. Real business data is messier than this. The pack says so
instead of hiding it.

20261126. Re-running it produces byte-identical files. It is the same generator
          output as Mini #26. Changing the seed would break that agreement.

## 5. Architecture / pipeline

The pipeline has five stages. Generate, store, transform, analyse, and present.
Each stage has one job.

Stage one is generation. src/generate_data.py writes the five SAMPLE CSV files.
It uses a fixed seed. It needs no network. It writes only the raw files.

Stage two is storage. src/build.py rebuilds the SQLite database. The database
file is data/demo.db. The schema comes from data/schema.sql. The five CSV files
are loaded verbatim. The database is deleted and rebuilt from scratch. It is not
uploaded to GitHub. The .gitignore file excludes all .db files. Anyone can
rebuild it from the pushed scripts.

Stage three is transformation. There is very little transformation here. The
data is clean by construction. The one real transformation is net revenue. In
SQL it is computed inside each query. In DAX it is the Net Revenue calculated
column. Both use the same formula. Quantity times price times one minus
discount.

Stage four is analysis. build.py runs the ten SQL files in order. Each query
returns six rows, one per month. M09 is the exception. It returns two rows, one
per quarter. build.py writes one CSV per measure. It also writes
measure_results.csv. That file holds the DAX text, the expected value, the SQL
value, and a match flag. It writes summary.json with every headline number.

Stage five is presentation. build.py draws four charts with matplotlib. It draws
the star-schema model diagram. It renders the build guide as Markdown. It
renders the same guide as a PDF with reportlab. The charts are previews. They
show the visuals the guide tells the reader to build.

The DAX file sits beside this pipeline. dax/time_intelligence.dax holds the
measures. It holds the base measure first. It holds the calculated column. It
holds M01 to M10. It holds the Date table definition at the end. Each measure
has its explanation beside it. Each measure has its common mistake beside it.

The check suite closes the loop. src/checks.py recomputes every number from the
raw CSVs. It uses only the Python standard library. It rebuilds the database
from scratch. It re-runs all ten SQL files. It compares the output with the
shipped CSV files. It checks the DAX file carries the verified values. It checks
the guide carries the same values. It checks the generator is deterministic. It
re-runs build.py and compares the outputs. src/run_tests.py runs the checks and
prints PASS or FAIL.

There is no scheduler in this pack. There is no live data feed. There is no
Power BI service connection. The pipeline is a local build. That is enough for a
teaching pack.

## 6. Database design

The SQLite schema has five tables. They are products, customers, orders,
order_items, and targets. The schema is in data/schema.sql. It uses real primary
keys. It uses real foreign keys. Foreign keys are switched on with a PRAGMA.

The products table has product_code as primary key. Codes run from PRD-01 to
PRD-09. It holds name, category, unit_price_pkr, and unit_cost_pkr. The cost
column exists so margin can be computed. No measure in this pack uses margin.
The column is part of the shared catalogue.

The customers table has customer_code as primary key. It holds name and city.
There are 300 customers. 295 of them place at least one order. Five customers
never order.

The orders table has order_id as primary key. customer_code is a foreign key to
customers. It holds order_date as ISO text. It holds channel and discount_pct.
The discount is stored once per order. That matches how the shop discounts.
Whole orders are discounted, not single lines.

The order_items table is the fact table. line_id is the primary key. order_id is
a foreign key to orders. product_code is a foreign key to products. It holds
quantity and unit_price_pkr. There are 2,224 lines. This is the table revenue is
summed from.

The targets table has month as primary key. The month is stored as YYYY- MM-01.
That makes it a join key to a Date table. It holds target_revenue_pkr. There are
18 rows with no gaps.

The Power BI model is a star schema. order_items is the fact table in the
centre. orders, customers, products, and targets sit around it. The Date table
sits above it. The model diagram shows this layout. Relationships are single-
direction and one-to-many. Customers filter orders. Orders filter order_items.
Products filter order_items.

The Date table is not a SQLite table. It is created in Power BI with DAX. It
uses CALENDAR from 2025-01-01 to 2026-06-30. It adds Year, MonthNo, Month, and
Quarter columns. It must be marked as a date table. Every measure in the pack
reads this table. TOTALYTD, TOTALQTD, and TOTALMTD read it. SAMEPERIODLASTYEAR
reads it. DATESINPERIOD reads it. None of them read the order dates directly.
That is why the Date table must cover 2025. A Date table starting in 2026 breaks
prior-year measures. They return blank with no error and no warning.

One gap in my guide needs stating here. Step 2 of the guide lists four
relationships. It does not list the Date-to-orders relationship. The reader must
also relate 'Date'[Date] to orders[order_date]. Without that relationship the
Date table cannot filter the orders. The time measures then cannot work as
intended. The model diagram draws an arrow from Date to the fact table, but the
fact table has no date column. The date lives on orders. I am recording this as
a known gap, not hiding it. Section 12 returns to it.

## 7. Transformation & analysis logic

The base logic is one formula. Net revenue equals quantity times unit price
times one minus the order discount. In DAX this is a calculated column. It uses
RELATED to pull the discount from the order. The base measure then sums that
column. Total Revenue is SUM of order_items[Net Revenue]. For Jan to Jun 2026
that sum is PKR 7,715,820. For the full period it is PKR 18,547,390.

M01 is Total Revenue YTD. The DAX is TOTALYTD over Total Revenue and
'Date'[Date]. It accumulates from 1 January to the current month. The SQL twin
uses a window sum over the monthly series. The window runs from the first month
to the current row. YTD at March 2026 is PKR 2,921,940. YTD at June 2026 is PKR
7,715,820.

M02 is Total Revenue QTD. The DAX is TOTALQTD over the same inputs. It
accumulates from the first day of the quarter. The SQL twin partitions the
window by year and quarter. QTD restarts in April. April QTD is PKR 1,524,010,
not PKR 4,445,950. Q2 2026 QTD at June is PKR 4,793,880.

M03 is Total Revenue MTD. The DAX is TOTALMTD over the same inputs. It
accumulates from the first of the month. On monthly grain it equals the month's
own revenue. June 2026 MTD is PKR 1,739,180. The SQL twin returns the monthly
net as the MTD value. MTD earns its keep on daily grain. This pack cannot
demonstrate daily grain. The guide says so plainly.

M04 is Prior Year Revenue. The DAX wraps Total Revenue in CALCULATE. The filter
is SAMEPERIODLASTYEAR on 'Date'[Date]. It shifts the current period back exactly
one year. June 2026 maps to June 2025 at PKR 1,000,280. The six prior-year
months sum to PKR 5,210,330. The SQL twin joins each 2026 month to its 2025
month.

M05 is YoY Revenue Growth %. The DAX divides current minus prior by prior. It
uses DIVIDE so a blank prior gives blank, not error. June 2026 is +73.87%. May
2026 is +84.67%, the biggest month. The SQL twin computes the same percent per
month. Dividing by the current period instead would understate every growth
number. That is the second classic YoY mistake.

M06 is Rolling 3-Month Average Revenue. The DAX finds the last date in context
with LASTDATE. DATESINPERIOD builds a three-month window ending there. CALCULATE
sums revenue over the window. DIVIDE divides by three. June 2026 is PKR
1,597,960.00. March 2026 is PKR 973,980.00. The rise between them is +64.06%.
The SQL twin sums the current and two prior months. The window is computed over
the full eighteen months. Only then is the result filtered to 2026. That order
matters. Filtering to 2026 first breaks January. January would show its own
month divided by three. That wrong value is PKR 320,983.33. The correct January
value is PKR 1,057,600.00. I caught this bug during the build. The SQL file
documents it. The check suite pins the correct value.

The AVERAGEX trap belongs here too. AVERAGEX over DATESINPERIOD iterates days.
It returns average daily revenue. For the June window that is about PKR 53,000 a
day. It is not the average monthly revenue. Sum the window and divide by the
month count instead.

M07 is Rolling 12-Month Average Revenue. The DAX is the same shape with a
twelve-month window. It divides by twelve. June 2026 is PKR 1,111,421.67.
December 2025 is PKR 902,630.83. That December value is the 2025 full-year
average. The run-rate rose +23.13% in six months. The SQL twin sums twelve
months and divides by twelve. Dividing by twelve needs a full twelve-month
window. Every 2026 month has one because 2025 exists.

M08 is YTD vs Prior YTD %. The DAX takes Total Revenue YTD. It also calculates
Total Revenue YTD shifted one year. The shift applies to the YTD measure itself.
Then it divides the difference by the prior YTD. At March 2026 the lead is
+17.94%. At June 2026 the lead is +48.09%. The monthly path is the story. Most
of the lead came in the promo quarter. Comparing YTD with the full prior year
would read -28.77% instead. Both sides must be year-to-date at the same month.

2025. Q2 revenue is PKR 4,793,880 against PKR 2,732,830. The gap between the
      quarters isolates the promo. Comparing with the prior quarter answers a
      different question. That is seasonality, not growth.

M10 is Trailing 12M Revenue. The DAX sums Total Revenue over a twelve- month
DATESINPERIOD window. It never resets in January. June 2026 is PKR 13,337,060.
That covers July 2025 to June 2026. December 2025 is PKR 10,831,570. That is the
calendar-2025 total. The SQL twin carries the trailing average beside the total.
That average equals the M07 value. Same window, two readings.

All percents are rounded to two decimals. All money values are whole rupees
except the rolling averages, which carry two decimals.

## 8. Outputs

The main output is dax/time_intelligence.dax. It holds the base measure, the
calculated column, the ten measures, and the Date table. Each measure has what
it does, when to use it, verified values, and one common mistake. There are
twelve common-mistake notes in total. Ten are for the measures. Two are for the
base measure and the column.

The build guide is the second main output. outputs/powerbi_build_guide.md is the
Markdown version. outputs/powerbi_build_guide.pdf is the PDF version. The PDF
has four pages. Step 1 imports the five CSV files. Step 2 builds the model
relationships. Step 3 creates the Date table. Step 4 adds the Net Revenue
calculated column. Step 5 pastes the base measure and the ten measures. Step 6
builds four visuals and six KPI cards. Step 7 is the check table with expected
values.

There are ten measure CSV files. measure_01_ytd_revenue.csv holds month, net,
and YTD. measure_02_qtd_revenue.csv holds month, net, and QTD.
measure_03_mtd_revenue.csv holds month, net, and MTD.
measure_04_prior_year_revenue.csv holds month, net, and prior-year net.
measure_05_yoy_revenue_growth.csv adds the YoY percent.
measure_06_rolling_3m_avg.csv holds the 3-month average.
measure_07_rolling_12m_avg.csv holds the 12-month average.
measure_08_ytd_vs_prior_ytd.csv holds YTD, prior YTD, and the percent.
measure_09_qtd_vs_prior_qtd.csv holds two quarter rows.
measure_10_trailing_12m_revenue.csv holds the trailing total and its average.
Nine files have six data rows. The M09 file has two data rows.

outputs/measure_results.csv has ten rows. Each row is one measure. It holds the
measure id and name. It holds the DAX text in compact one-line form. It holds
the expected value and the SQL value. It holds a match flag, the period, and a
note. All ten match flags read TRUE. One honest note on this file. build.py
writes the SQL value into both value columns. So the match flag is true by
construction. The real verification is in checks.py. There the values are
recomputed from the raw CSVs and compared against pinned expected values.

outputs/summary.json is machine-readable. It holds order, line, customer, and
product counts. It holds the four net revenue totals. It holds all ten measure
values with units and notes. It holds the monthly net revenue series. It holds
YTD, QTD, prior-year, and YoY series. It holds both rolling average series. It
holds YTD against prior YTD per month. It holds QTD against prior QTD per
quarter. It holds trailing twelve months per month. It holds the row count of
each measure output.

outputs/test_results.json holds the check result. It records 351 passed and 0
failed.

There are five PNG images. chart_ytd_vs_prior_ytd.png shows grouped YTD bars. It
labels the gap percent for each month. chart_rolling_averages.png shows monthly
revenue bars. It overlays the 3-month and 12-month average lines.
chart_yoy_growth.png shows YoY percent bars. It draws the half-year +48.09%
reference line. chart_qtd_vs_prior_qtd.png shows quarter bars. It compares 2026
quarters with 2025 quarters. model_diagram.png shows the star schema. The four
charts are 1500 by 780 pixels. The model diagram is 1650 by 1020 pixels. These
charts are matplotlib previews. They are not Power BI screenshots. They show
what the reader's visuals must match.

## 9. Data-quality checks

The check suite is src/checks.py. It runs 351 checks. All 351 pass and 0 fail.
src/run_tests.py runs the same suite. It prints a one-line PASS verdict. The
checks use only the Python standard library. No pandas is needed to verify this
pack.

The first group checks the raw files. It pins 9 products and 4 categories. It
pins prices from PKR 1,200 to PKR 18,000. It pins 300 customers with unique
codes. It pins 12 cities. It pins 1,213 orders with unique ids. It pins the date
range to Jan 2025 to Jun 2026. It pins discounts to 0, 0.10, 0.20, and 0.30. It
pins orders per month for all eighteen months. It pins 2,224 order lines. It
checks every line belongs to a real order. It pins 18 target rows with no gaps.
It pins the H1 2026 target total at PKR 7,850,000.

The second group rebuilds the numbers in Python. It recomputes gross revenue at
PKR 19,531,600. It recomputes net revenue at PKR 18,547,390. It recomputes 3,319
units. It pins 2025 at 663 orders and PKR 10,831,570. It pins H1 2026 at 550
orders, 1,016 lines, and PKR 7,715,820. It pins H1 2025 at PKR 5,210,330. It
pins half YoY at +48.09%. It pins monthly net revenue for all of 2025. It pins
monthly net revenue for H1 2026.

The third group recomputes each time measure. It pins the full YTD series. It
pins the full QTD series. It checks QTD restarts in April. It checks Q2 is
62.13% of the half. It pins prior-year months and their total. It pins YoY by
month. It checks May is the biggest YoY month. It checks May 2025 is second-
weakest in H1 2025. It checks August 2025 was the weakest month of 2025. It pins
the rolling 3-month average series. It checks January uses November and December
2025. It pins the rolling 12-month average series. It pins trailing twelve
months per month. It checks trailing twelve months first passes PKR 13 million
in June 2026. It pins YTD against prior YTD per month. It pins QTD against prior
QTD for both quarters.

The fourth group rebuilds the database. It deletes data/demo.db and rebuilds it.
It checks table counts match the CSV files. It checks there are no orphan order
lines. It re-runs all ten SQL files. It compares each result with the shipped
CSV. The comparison is row for row.

The fifth group spot-checks each measure. It pins row counts, six per measure
and two for M09. It pins March and June YTD. It pins the April QTD restart. It
checks MTD equals monthly net on monthly grain. It checks prior-year months sum
to the prior half. It pins June YoY at +73.87%. It pins January rolling average
at PKR 1,057,600.00. That check guards the window-filter bug. The wrong value
would be PKR 320,983.33. It pins the Q1 and Q2 comparison rows. It pins trailing
twelve months at both ends. A reconciliation group then cross-ties measures. Q1
plus Q2 equals the half total. The 12-month average times twelve equals the
trailing total within rounding.

The sixth group checks the output files. It pins all ten measure_results.csv
values. It checks every row has a period and a note. It checks each DAX text
contains its defining function. It pins summary.json counts and totals. It pins
every summary series against recomputation. It pins the header of each measure
CSV.

The seventh group checks the DAX file and guide. It checks the base measure text
is present. It checks the calculated column uses RELATED. It checks the CALENDAR
Date table is present. It counts twelve common-mistake notes. It counts ten
when-to-use notes. It checks the verified values appear in the file. It checks
the guide has all seven steps. It checks the guide check table values. It checks
the SAMPLE disclaimer is present. It checks neither file claims real client
work. It also guards wording. Neither file may call May 2025 the weakest month
of 2025, because that would be false. August 2025 was weaker.

The eighth group checks images and the PDF. Each PNG must exist and be over 10
KB. Each PNG must have a valid PNG signature. Each PNG must be at least 800 by
500 pixels. The PDF must start with the PDF marker. It must end with the EOF
marker. It must have exactly four pages.

The ninth group checks reproducibility. It re-runs the generator into a temp
folder. All five CSV files must be byte-identical. It re-runs build.py in place.
Measure CSV files must stay byte-identical. summary.json must stay byte-
identical. The guide Markdown must stay byte- identical. Charts, diagram, and
PDF must still be written. Note that checks.py is not read-only. It rebuilds the
database. It re-runs build.py. It rewrites outputs/test_results.json. In a
different library environment the PNG and PDF bytes can change even when the
numbers do not. The checks only require the files to exist and pass size and
signature tests after a rebuild.

The last group checks repo furniture. requirements.txt must name and pin
matplotlib, numpy, and reportlab. .gitignore must exclude .db files and
__pycache__. The licence must carry the proprietary notice. All ten SQL files
must exist. All eleven measure CSV files must exist. That is ten measures plus
measure_results.csv. The suite also pins its own size. The README states 351
checks. A check verifies that statement stays true. Adding this DOCUMENTATION.md
breaks no check. No check counts files in the repo root.

What the checks do not prove also matters. They do not execute DAX. They do not
open Power BI. They check DAX text for key function signatures. They check
verified values appear as text. The arithmetic proof is Python plus SQL. That is
strong proof of the expected values. It is not proof that a pasted measure
returns them in a reader's model. The guide check table covers that last step.

## 10. How to run / reproduce

Five steps reproduce the whole pack from a fresh clone.

1. Install the dependencies. Run pip install -r requirements.txt. That installs
   matplotlib, numpy, and reportlab. The check suite itself needs only the
   standard library.
2. Regenerate the SAMPLE data if you want to. Run python3 src/generate_data.py.
   Skip this step if you replaced the CSV files with your own data. The
   generator overwrites the raw files.
3. Rebuild everything. Run python3 src/build.py. This rebuilds data/demo.db. It
   runs all ten SQL queries. It writes the measure CSV files and summary.json.
   It draws the charts and the model diagram. It renders the guide as Markdown
   and PDF.
4. Verify the pack. Run python3 src/checks.py. It should print 351 checks
   passed, 0 failed. Or run python3 src/run_tests.py for the PASS line.
5. Read the deliverable. Open dax/time_intelligence.dax for the measures. Open
   outputs/powerbi_build_guide.md to build the dashboard in Power BI Desktop.
   Compare each card with the step 7 check table. Add the 'Date'[Date] to
   orders[order_date] relationship noted in section 6.

To run one measure by hand, use SQLite directly. For example, sqlite3
data/demo.db with sql/m05_yoy_revenue_growth.sql as input. Build the database
first with step 3. The demo.db file is not in the repo. It is rebuilt locally.

To practise on your own data, replace the five raw CSV files with files of the
same columns. Then re-run steps 3 and 4 only. Do not re-run step 2. It would
overwrite your files with SAMPLE data. Expect the pinned checks to fail on
different data. The checks pin this SAMPLE series on purpose. The SQL queries
also hardcode the 2025 to 2026 window. They need editing for a different period.

## 11. Results

Monthly net revenue in H1 2026 is the base series. January is PKR 962,950.
February is PKR 969,380. March is PKR 989,610. April is PKR 1,524,010. May is
PKR 1,530,690. June is PKR 1,739,180. The half total is PKR 7,715,820. Q1 is PKR
2,921,940. Q2 is PKR 4,793,880. Q2 is 62.13% of the half.

Monthly net revenue in 2025 is the comparison base. January is PKR 836,550.
February is PKR 795,100. March is PKR 845,850. April is PKR 903,650. May is PKR
828,900. June is PKR 1,000,280. July is PKR 1,045,210. August is PKR 773,570.
September is PKR 799,210. October is PKR 793,400. November is PKR 1,263,760.
December is PKR 946,090. The year total is PKR 10,831,570.

YTD revenue in 2026 grows month by month. January 962,950, February 1,932,330,
March 2,921,940. April 4,445,950, May 5,976,640, June 7,715,820. All values are
PKR. QTD revenue restarts in April. Q1 ends at PKR 2,921,940. Q2 runs 1,524,010,
then 3,054,700, then 4,793,880. MTD equals each month's own revenue. That is
correct on monthly grain.

YoY growth by month in 2026 is positive throughout. January +15.11%, February
+21.92%, March +17.00%. April +68.65%, May +84.67%, June +73.87%. The first
quarter grows in the teens. The promo quarter grows far faster. May is the
biggest YoY month. It is also the base-effect month. May 2025 was second-weakest
in H1 2025.

YTD against prior YTD tells the same story smoothly. January +15.11%, February
+18.43%, March +17.94%. April +31.49%, May +41.96%, June +48.09%. The lead at
March is modest. The lead at June is large. Most of the year's outperformance
came in Q2. QTD against prior QTD isolates it exactly. Q1 is +17.94%. Q2 is
+75.42%. The promo quarter did the year.

Rolling averages show the level change. The 3-month average starts at PKR
1,057,600.00 in January. It dips to PKR 959,473.33 in February. It is PKR
973,980.00 in March. Then it climbs through the promo. April 1,161,000.00, May
1,348,103.33, June 1,597,960.00. The 12-month average climbs every month.
January 913,164.17, February 927,687.50, March 939,667.50. April 991,364.17, May
1,049,846.67, June 1,111,421.67. All values are PKR. The gap at June is about
PKR 486,538. That gap is the promo, measured as a level.

Trailing twelve months rises every month too. January PKR 10,957,970. February
PKR 11,132,250. March PKR 11,276,010. April PKR 11,896,370. May PKR 12,598,160.
June PKR 13,337,060. It passes PKR 13 million for the first time in June.
Calendar 2025 was PKR 10,831,570. The trailing year is well above the calendar
year. Unlike YTD, this measure never resets. It reads the same way in every
month.

The evidence behind these results is threefold. Python recomputes them from the
raw CSV files. SQL computes them again in SQLite. The shipped CSV and JSON files
match both. 351 checks pass over the whole pack. The one thing not in the
evidence is Power BI itself. No DAX was executed to produce these numbers. They
are the values the DAX must return. The guide check table lets the reader
confirm that.

## 12. Limitations & honest notes

The data is SAMPLE data. The shop and every number in it are invented. The
measures are real. The business is not. Do not read the growth rates as market
facts.

The story is planted, not found. The promo effect is clean. The weak base month
is clean. Real data overlaps its threads. Untangling them is a skill this pack
does not teach. It teaches the measures on clean ground.

The DAX was never run in Power BI. There is no .pbix file in this repo. Power BI
Desktop is Windows-only. Every expected value comes from SQL and Python. A
reader must paste the measures and compare cards with the guide check table.
That last proof happens on the reader's machine.

My build guide has a real gap. Step 2 lists four relationships. It omits the
relationship from 'Date'[Date] to orders[order_date]. Without it, the Date table
cannot filter orders. The time measures cannot return the check values. The
reader must add that relationship. The model diagram is also loose here. It
draws arrows into the fact table from customers and targets. In the real model
customers reach the fact table through orders. Targets relate to time, not to
order lines. Treat the diagram as a layout sketch. Treat the relationship list
plus the Date-to-orders link as the model to build.

The guide check step needs care with filters. It says to filter every visual to
Jan to Jun 2026. Some expected values are June values. YoY +73.87% is the June
month value. Over the whole half, YoY is +48.09%. MTD PKR 1,739,180 is the June
value. So month-level cards must be read at June. Half-level values must be read
over the half. The period column in measure_results.csv states which is which
for every measure.

The first guide visual is underspecified. It asks for a prior-year YTD series.
No standalone prior YTD measure ships in the pack. M08 computes it inside the
percent. A reader must add a small helper measure for that chart series. The
preview chart itself is correct. It is drawn from the SQL results.

MTD on monthly grain is the month itself. The pack cannot show daily
accumulation. A dashboard opened on the 20th is described, not demonstrated. The
data has daily order dates. But every measure output is monthly.

The comparison halves are not like for like. 2025 has no Eid sale promo. H1 2026
has one. So +48.09% mixes a promo half with a quiet half. The pack states this.
It does not pretend the halves match.

Targets are unused by the measures. They exist for model completeness from Mini
#26. A target-variance measure is Mini #26 territory. Here they only join to the
Date table.

The SQL files hardcode the period. They filter to 2025 and 2026 dates by name.
They assume every month has orders. A month with no orders would vanish from the
monthly series. Rolling windows count rows, not calendar months. A missing month
would silently shift a window. The quarter logic in m02 and m09 only separates
Q1 from the rest. That is correct for H1 data. It would mislabel Q3 and Q4 data.
Reuse on other data needs editing first.

The DAX Date table hardcodes its end date. It stops at 2026-06-30. New data past
that date needs a longer calendar. The Month column is text like "Jun 2026".
Text months sort alphabetically without a sort-by column. The guide does not set
one. MonthNo is there for that job.

measure_results.csv proves less than it looks. Its expected and SQL columns hold
the same value by construction. The match flag is always TRUE. Real proof lives
in checks.py, where values are recomputed and pinned. Read the file as a
summary, not as evidence.

Some text in the repo is stale. The README top says the pack is published. The
README bottom says not published yet. The bottom line is the stale one. One SQL
comment calls May 2025 the weakest month of 2025. That is wrong. August 2025 was
weaker at PKR 773,570. May 2025 was second-weakest in H1 2025 only. The
generator docstring still mentions Mini #26 measure names like repeat-customer
rate. Those belong to the companion pack. None of these change any number. I
record them here for a later cleanup. I do not fix them in this documentation
pass.

The check suite pins the SAMPLE series. It will fail on real client data by
design. It also rewrites outputs when it runs. It rebuilds the database and re-
runs the build. PNG and PDF bytes depend on library versions. The shipped charts
were drawn with matplotlib 3.6.3. requirements.txt pins matplotlib 3.8.4.
Numbers stay the same across those versions. Image bytes do not. That is normal,
but a reader comparing hashes should know it.

Finally, one shop and eighteen months is small. There is no fiscal-year calendar
here. YTD resets on 1 January only. There is no week-to-date measure. There is
no prior-quarter measure. The ten measures here are the core set. They are not
the whole of time intelligence.

## 13. File structure

Root files:

- `README.md` — pack overview, key numbers, measure table.
- `DOCUMENTATION.md` — this full documentation.
- `LICENSE` — proprietary notice, all rights reserved.
- `requirements.txt` — pinned matplotlib, numpy, reportlab.
- `.gitignore` — excludes .db files, caches, and venvs.

Data files:

- `data/README.md` — data dictionary and planted story.
- `data/schema.sql` — five-table SQLite schema with keys.
- `data/demo.db` — local SQLite database, rebuilt by build.py.
- `data/raw/` — folder holding the five SAMPLE CSV files.
- `data/raw/products_SAMPLE.csv` — 9 products with price and cost.
- `data/raw/customers_SAMPLE.csv` — 300 fictional customers.
- `data/raw/orders_SAMPLE.csv` — 1,213 orders with discounts.
- `data/raw/order_items_SAMPLE.csv` — 2,224 order lines.
- `data/raw/targets_SAMPLE.csv` — 18 monthly revenue targets.

DAX files:

- `dax/time_intelligence.dax` — base measure, column, M01 to M10, Date table.

SQL cross-check files:

- `sql/m01_ytd_revenue.sql` — YTD running total by month.
- `sql/m02_qtd_revenue.sql` — QTD running total by quarter.
- `sql/m03_mtd_revenue.sql` — MTD, equal to monthly net here.
- `sql/m04_prior_year_revenue.sql` — same month last year.
- `sql/m05_yoy_revenue_growth.sql` — YoY percent by month.
- `sql/m06_rolling_3m_avg.sql` — rolling 3-month average.
- `sql/m07_rolling_12m_avg.sql` — rolling 12-month average.
- `sql/m08_ytd_vs_prior_ytd.sql` — YTD against prior YTD.
- `sql/m09_qtd_vs_prior_qtd.sql` — QTD against prior QTD.
- `sql/m10_trailing_12m_revenue.sql` — trailing 12M total and average.

Source files:

- `src/generate_data.py` — regenerates the SAMPLE CSV files.
- `src/build.py` — builds DB, runs SQL, writes all outputs.
- `src/checks.py` — 351 independent checks, standard library.
- `src/run_tests.py` — test runner printing PASS or FAIL.

Output files:

- `outputs/measure_01_ytd_revenue.csv` — M01 monthly output.
- `outputs/measure_02_qtd_revenue.csv` — M02 monthly output.
- `outputs/measure_03_mtd_revenue.csv` — M03 monthly output.
- `outputs/measure_04_prior_year_revenue.csv` — M04 monthly output.
- `outputs/measure_05_yoy_revenue_growth.csv` — M05 monthly output.
- `outputs/measure_06_rolling_3m_avg.csv` — M06 monthly output.
- `outputs/measure_07_rolling_12m_avg.csv` — M07 monthly output.
- `outputs/measure_08_ytd_vs_prior_ytd.csv` — M08 monthly output.
- `outputs/measure_09_qtd_vs_prior_qtd.csv` — M09 quarter output.
- `outputs/measure_10_trailing_12m_revenue.csv` — M10 monthly output.
- `outputs/measure_results.csv` — all ten measures in one file.
- `outputs/summary.json` — every headline number, machine-readable.
- `outputs/test_results.json` — check run result, 351 passed.
- `outputs/powerbi_build_guide.md` — step-by-step build guide.
- `outputs/powerbi_build_guide.pdf` — the same guide as PDF.
- `outputs/chart_ytd_vs_prior_ytd.png` — YTD against prior YTD chart.
- `outputs/chart_rolling_averages.png` — monthly bars with rolling lines.
- `outputs/chart_yoy_growth.png` — YoY percent by month chart.
- `outputs/chart_qtd_vs_prior_qtd.png` — quarter against prior quarter.
- `outputs/model_diagram.png` — star-schema model diagram.

Folders:

- `data/` — schema, dictionary, database, and raw data.
- `dax/` — the DAX measure file.
- `sql/` — the ten SQL cross-check files.
- `src/` — generator, builder, checks, and test runner.
- `outputs/` — measure CSVs, JSON, guide, charts, diagram.

That is every file and folder in the pack. The only file not uploaded to GitHub
is data/demo.db. It is rebuilt locally by src/build.py.
