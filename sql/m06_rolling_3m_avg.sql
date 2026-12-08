-- m06 — Rolling 3-Month Average Revenue: average monthly revenue
-- over the current month and the two before it
-- (Power BI DAX Time-Intelligence Pack, Mini #28 — SAMPLE data only)
--
-- PROBLEM: a single month is noise — April 2026 looks like a
-- cliff-edge jump (+54.00% MoM) and June looks like a second one.
-- A 3-month rolling average smooths the series just enough to
-- read as a level: June 2026's 3-month average is PKR 1,597,960
-- (the three promo months averaged) against March's PKR 973,980
-- (the quiet quarter). The jump between them (+64.06%) is the
-- promo, smoothed into a level instead of a spike.
--
-- DAX (dax/time_intelligence.dax, M06):
--   Rolling 3-Month Average Revenue =
--   VAR LastDay = LASTDATE ( 'Date'[Date] )
--   VAR Window3M =
--       DATESINPERIOD ( 'Date'[Date], LastDay, -3, MONTH )
--   RETURN DIVIDE ( CALCULATE ( [Total Revenue], Window3M ), 3 )
-- Sum the window, divide by the number of months — do NOT average
-- the days (see the common mistake).
--
-- PERIOD: Jan–Jun 2026, one row per month. The window reaches back
-- into 2025 (Jan 2026 uses Nov–Dec 2025 + Jan 2026), which is why
-- the pack ships 18 months.
--
-- RETURNS: 6 rows, one per month.
-- EXPECTED: Jan 1,057,600.00 · Feb 959,473.33 · Mar 973,980.00 ·
-- Apr 1,161,000.00 · May 1,348,103.33 · Jun 1,597,960.00.
-- COMMON MISTAKE: AVERAGEX over DATESINPERIOD — that iterates
-- DAYS, so [Total Revenue] is evaluated per day and the result is
-- the average DAILY revenue (~PKR 53,000 for June), not the average
-- MONTHLY revenue. Sum the window with CALCULATE and DIVIDE by
-- the number of months (3) instead. The second classic mistake is
-- a window that stops at the year boundary — DATESINPERIOD
-- crosses it correctly, a hand-rolled filter on "same year" does
-- not.

WITH mart AS (
    SELECT
        strftime('%Y-%m', o.order_date) AS month,
        CAST(ROUND(i.quantity * i.unit_price_pkr
                   * (1.0 - o.discount_pct)) AS INTEGER) AS net_pkr
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    WHERE o.order_date >= '2025-01-01'
      AND o.order_date <= '2026-06-30'
),
monthly AS (
    SELECT month, SUM(net_pkr) AS net_pkr
    FROM mart
    GROUP BY month
),
-- The window MUST be computed over the full 18-month series
-- before filtering to 2026: a WHERE on the same SELECT filters
-- first, and the window would then see only 2026 months (Jan
-- 2026's 3-month average would be its own month divided by 3).
rolled AS (
    SELECT
        month,
        net_pkr,
        ROUND(SUM(net_pkr) OVER (ORDER BY month
                                 ROWS BETWEEN 2 PRECEDING
                                          AND CURRENT ROW) / 3.0, 2)
            AS rolling_3m_avg_pkr
    FROM monthly
)
SELECT month, net_pkr, rolling_3m_avg_pkr
FROM rolled
WHERE month >= '2026-01'
ORDER BY month;
