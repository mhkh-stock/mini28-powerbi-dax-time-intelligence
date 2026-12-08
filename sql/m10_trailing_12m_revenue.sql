-- m10 — Trailing 12M Revenue: total revenue of the last 12 months
-- ending in the current month (LTM)
-- (Power BI DAX Time-Intelligence Pack, Mini #28 — SAMPLE data only)
--
-- PROBLEM: YTD resets every January, so it cannot be compared
-- across months of different years — a June YTD and a March YTD
-- are different lengths. Trailing 12M never resets: at June 2026
-- it is PKR 13,337,060 (Jul 2025 – Jun 2026), the first time the
-- shop's trailing year passes PKR 13 million, up from
-- PKR 10,831,570 for calendar 2025. It is the only measure in
-- this pack that reads the same way in every month of the year.
--
-- DAX (dax/time_intelligence.dax, M10):
--   Trailing 12M Revenue =
--   VAR LastDay = LASTDATE ( 'Date'[Date] )
--   RETURN CALCULATE ( [Total Revenue],
--       DATESINPERIOD ( 'Date'[Date], LastDay, -12, MONTH ) )
-- DATESINPERIOD with -12 MONTH is exactly one 12-month window
-- ending in the current month.
--
-- PERIOD: Jan–Jun 2026, one row per month. The trailing average
-- (M07) is carried beside the total so the two sit together.
--
-- RETURNS: 6 rows, one per month.
-- EXPECTED: Jan 10,957,970 · Feb 11,132,250 · Mar 11,276,010 ·
-- Apr 11,896,370 · May 12,598,160 · Jun 13,337,060.
-- (Dec 2025: PKR 10,831,570 — the calendar-2025 total.)
-- COMMON MISTAKE: building the trailing 12 months as "this year
-- + last year" — YTD plus the prior full year double-counts the
-- overlap and overstates the total. The second classic mistake is
-- a window that ends on the last day of the DATA instead of the
-- current filter context — LASTDATE keeps the window anchored to
-- the visual, so the measure moves when the visual moves.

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
-- before filtering to 2026 (see m06's note).
rolled AS (
    SELECT
        month,
        SUM(net_pkr) OVER (ORDER BY month
                           ROWS BETWEEN 11 PRECEDING
                                    AND CURRENT ROW)
            AS trailing_12m_pkr,
        ROUND(SUM(net_pkr) OVER (ORDER BY month
                                 ROWS BETWEEN 11 PRECEDING
                                          AND CURRENT ROW) / 12.0, 2)
            AS trailing_12m_avg_pkr
    FROM monthly
)
SELECT month, trailing_12m_pkr, trailing_12m_avg_pkr
FROM rolled
WHERE month >= '2026-01'
ORDER BY month;
