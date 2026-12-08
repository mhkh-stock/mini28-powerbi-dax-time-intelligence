-- m03 — Total Revenue MTD: revenue accumulated since the first
-- day of the current month
-- (Power BI DAX Time-Intelligence Pack, Mini #28 — SAMPLE data only)
--
-- PROBLEM: YTD and QTD answer the year and the quarter, but an
-- in-month dashboard asks "so far this month". MTD accumulates
-- from the 1st of the month, so a dashboard opened on the 20th
-- shows the month to date, not the whole month's (not yet known)
-- total. On this pack's monthly grain MTD equals the month's own
-- revenue — which is the point, and the check that the measure
-- is wired to the right boundary.
--
-- DAX (dax/time_intelligence.dax, M03):
--   Total Revenue MTD = TOTALMTD ( [Total Revenue], 'Date'[Date] )
--
-- PERIOD: Jan–Jun 2026, one row per month.
--
-- RETURNS: 6 rows, one per month.
-- EXPECTED: MTD at June 2026 = PKR 1,739,180 (June's own net
-- revenue). MTD at April 2026 = PKR 1,524,010.
-- COMMON MISTAKE: expecting MTD to differ from the month total on
-- a monthly visual and "fixing" it — on monthly grain MTD IS the
-- month. The difference only appears on daily grain. A measure
-- that hard-codes the month start (order_date >= '2026-06-01')
-- breaks the moment the visual moves to July; TOTALMTD moves
-- with the filter context.

WITH mart AS (
    SELECT
        strftime('%Y-%m', o.order_date) AS month,
        CAST(ROUND(i.quantity * i.unit_price_pkr
                   * (1.0 - o.discount_pct)) AS INTEGER) AS net_pkr
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    WHERE o.order_date >= '2026-01-01'
      AND o.order_date <= '2026-06-30'
),
monthly AS (
    SELECT month, SUM(net_pkr) AS net_pkr
    FROM mart
    GROUP BY month
)
SELECT
    month,
    net_pkr,
    net_pkr AS mtd_revenue_pkr
FROM monthly
ORDER BY month;
