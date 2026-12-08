-- m08 — YTD vs Prior YTD %: this year's revenue so far vs last
-- year's revenue so far (same month)
-- (Power BI DAX Time-Intelligence Pack, Mini #28 — SAMPLE data only)
--
-- PROBLEM: YoY on a single month (M05) is noisy and YoY on a half
-- (Mini #26 M05) is one number. YTD vs prior YTD is the fairest
-- year-on-year comparison, because both sides are year-to-date at
-- the same point in the year — and its monthly path is the story:
-- at March 2026 the shop was only +17.94% ahead of last year's
-- Q1, but at June it was +48.09% ahead, so most of the year's
-- outperformance was bought in the promo quarter, not earned
-- steadily.
--
-- DAX (dax/time_intelligence.dax, M08):
--   YTD vs Prior YTD % =
--   VAR CurrentYTD = [Total Revenue YTD]
--   VAR PriorYTD =
--       CALCULATE ( [Total Revenue YTD],
--                   SAMEPERIODLASTYEAR ( 'Date'[Date] ) )
--   RETURN DIVIDE ( CurrentYTD - PriorYTD, PriorYTD )
-- The shift applies to the YTD measure itself — shift the raw
-- revenue and then accumulate, and the answer is wrong.
--
-- PERIOD: Jan–Jun 2026, one row per month.
--
-- RETURNS: 6 rows, one per month.
-- EXPECTED: Jan +15.11% · Feb +18.43% · Mar +17.94% ·
-- Apr +31.49% · May +41.96% · Jun +48.09%.
-- YTD at June: PKR 7,715,820 vs prior YTD PKR 5,210,330.
-- COMMON MISTAKE: comparing this year's YTD with last year's
-- FULL-year total (PKR 10,831,570) — that makes the shop look
-- 28.77% behind when it is actually 48.09% ahead. Both sides
-- must be year-to-date at the same month.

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
),
ytd AS (
    SELECT
        month,
        net_pkr,
        SUM(net_pkr) OVER (PARTITION BY substr(month, 1, 4)
                           ORDER BY month
                           ROWS BETWEEN UNBOUNDED PRECEDING
                                    AND CURRENT ROW) AS ytd_pkr
    FROM monthly
)
SELECT
    cur.month,
    cur.ytd_pkr AS ytd_revenue_pkr,
    pri.ytd_pkr AS prior_ytd_revenue_pkr,
    ROUND((cur.ytd_pkr - pri.ytd_pkr) * 100.0 / pri.ytd_pkr, 2)
        AS ytd_vs_prior_ytd_pct
FROM ytd AS cur
JOIN ytd AS pri
  ON pri.month = '2025-' || substr(cur.month, 6, 2)
WHERE cur.month >= '2026-01'
ORDER BY cur.month;
