-- m02 — Total Revenue QTD: revenue accumulated since the first
-- day of the current quarter
-- (Power BI DAX Time-Intelligence Pack, Mini #28 — SAMPLE data only)
--
-- PROBLEM: YTD answers "the year so far", but a quarterly review
-- asks "the quarter so far". QTD resets on 1 April, so Q2 2026
-- (Apr–Jun) is PKR 4,793,880 — the promo quarter, 62.13% of the
-- whole half, in three months — while the same measure shows Q1's
-- PKR 2,921,940 when the visual is filtered to March.
--
-- DAX (dax/time_intelligence.dax, M02):
--   Total Revenue QTD = TOTALQTD ( [Total Revenue], 'Date'[Date] )
-- TOTALQTD reads the Date table's calendar quarters; it resets on
-- 1 January, 1 April, 1 July and 1 October.
--
-- PERIOD: Jan–Jun 2026, one row per month, running total within
-- the quarter.
--
-- RETURNS: 6 rows, one per month.
-- EXPECTED: QTD at June 2026 (Q2) = PKR 4,793,880.
-- QTD at March 2026 (Q1) = PKR 2,921,940.
-- QTD at April 2026 (first month of Q2) = PKR 1,524,010 — the
-- quarter restarts, it does not carry March's total forward.
-- COMMON MISTAKE: TOTALYTD in a quarterly visual — YTD keeps
-- accumulating past the quarter boundary, so April shows the
-- whole year's PKR 4,445,950 instead of the quarter's
-- PKR 1,524,010. YTD and QTD reset on different boundaries; use
-- the one that matches the question.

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
    SUM(net_pkr) OVER (PARTITION BY substr(month, 1, 4),
                                    CASE WHEN substr(month, 6, 2)
                                              IN ('01', '02', '03')
                                         THEN 'Q1' ELSE 'Q2' END
                       ORDER BY month
                       ROWS BETWEEN UNBOUNDED PRECEDING
                                AND CURRENT ROW) AS qtd_revenue_pkr
FROM monthly
ORDER BY month;
