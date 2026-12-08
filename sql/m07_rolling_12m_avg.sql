-- m07 — Rolling 12-Month Average Revenue: average monthly revenue
-- over the trailing 12 months
-- (Power BI DAX Time-Intelligence Pack, Mini #28 — SAMPLE data only)
--
-- PROBLEM: the 3-month average (M06) still jumps with the promo.
-- The 12-month average is the run-rate: June 2026's is
-- PKR 1,111,421.67, up from December 2025's PKR 902,630.83 — the
-- run-rate rose 23.13% in six months. But the 12-month window
-- still holds six quiet 2025 months, so it understates the
-- current level: read it with M06's 3-month average beside it
-- (PKR 1,597,960 at June) and the gap between the two averages
-- is the promo, measured as a level.
--
-- DAX (dax/time_intelligence.dax, M07):
--   Rolling 12-Month Average Revenue =
--   VAR LastDay = LASTDATE ( 'Date'[Date] )
--   VAR Window12M =
--       DATESINPERIOD ( 'Date'[Date], LastDay, -12, MONTH )
--   RETURN DIVIDE ( CALCULATE ( [Total Revenue], Window12M ), 12 )
--
-- PERIOD: Jan–Jun 2026, one row per month. Every 2026 month has a
-- full 12-month window because the pack ships 18 months.
--
-- RETURNS: 6 rows, one per month.
-- EXPECTED: Jan 913,164.17 · Feb 927,687.50 · Mar 939,667.50 ·
-- Apr 991,364.17 · May 1,049,846.67 · Jun 1,111,421.67.
-- (Dec 2025: PKR 902,630.83 — the 2025 full-year average.)
-- COMMON MISTAKE: dividing by 12 when the window holds fewer than
-- 12 months — early in a series (or with a Date table that starts
-- too late) the window is short and the average is overstated.
-- This pack's 18 months give every 2026 month a full 12-month
-- window. The same AVERAGEX-over-days trap as M06 applies: sum
-- the window, divide by 12.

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
-- before filtering to 2026 (see m06's note — a WHERE on the
-- same SELECT filters first and the window would see only
-- 2026 months).
rolled AS (
    SELECT
        month,
        net_pkr,
        ROUND(SUM(net_pkr) OVER (ORDER BY month
                                 ROWS BETWEEN 11 PRECEDING
                                          AND CURRENT ROW) / 12.0, 2)
            AS rolling_12m_avg_pkr
    FROM monthly
)
SELECT month, net_pkr, rolling_12m_avg_pkr
FROM rolled
WHERE month >= '2026-01'
ORDER BY month;
