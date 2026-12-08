-- m04 — Prior Year Revenue: the same period, one year ago
-- (Power BI DAX Time-Intelligence Pack, Mini #28 — SAMPLE data only)
--
-- PROBLEM: every YoY comparison starts from a raw number — the
-- same month last year — and a percent without that number beside
-- it hides the base. Prior Year Revenue is that number: filter
-- the visual to Jan–Jun 2026 and SAMEPERIODLASTYEAR shifts it to
-- Jan–Jun 2025 (PKR 5,210,330 for the half, PKR 1,000,280 for
-- June alone). Show it beside the current period and the reader
-- can see the gap before any percent is computed.
--
-- DAX (dax/time_intelligence.dax, M04):
--   Prior Year Revenue =
--   CALCULATE ( [Total Revenue],
--               SAMEPERIODLASTYEAR ( 'Date'[Date] ) )
-- SAMEPERIODLASTYEAR shifts the current filter context back
-- exactly one year — so the visual must be filtered to Jan–Jun
-- 2026 for the measure to compare with Jan–Jun 2025.
--
-- PERIOD: Jan–Jun 2026, one row per month, with the same month
-- in 2025 beside it.
--
-- RETURNS: 6 rows, one per month.
-- EXPECTED: June 2026 PKR 1,739,180 vs June 2025 PKR 1,000,280.
-- Prior half total: PKR 5,210,330.
-- COMMON MISTAKE: a Date table that starts in 2026 —
-- SAMEPERIODLASTYEAR then has no 2025 to shift to, returns
-- blank, and the measure silently shows nothing (no error, no
-- warning). This pack ships Jan 2025 – Jun 2026 precisely so
-- the prior year exists. The second classic mistake is comparing
-- with the whole prior year instead of the same period — that
-- is M05's mistake, not this measure's, but it starts with this
-- number being read wrong.

WITH mart AS (
    SELECT
        strftime('%Y-%m', o.order_date) AS month,
        CAST(ROUND(i.quantity * i.unit_price_pkr
                   * (1.0 - o.discount_pct)) AS INTEGER) AS net_pkr
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    WHERE (o.order_date >= '2026-01-01'
           AND o.order_date <= '2026-06-30')
       OR (o.order_date >= '2025-01-01'
           AND o.order_date <= '2025-06-30')
),
monthly AS (
    SELECT month, SUM(net_pkr) AS net_pkr
    FROM mart
    GROUP BY month
)
SELECT
    cur.month,
    cur.net_pkr,
    pri.net_pkr AS prior_year_net_pkr
FROM monthly AS cur
JOIN monthly AS pri
  ON pri.month = '2025-' || substr(cur.month, 6, 2)
WHERE cur.month >= '2026-01'
ORDER BY cur.month;
