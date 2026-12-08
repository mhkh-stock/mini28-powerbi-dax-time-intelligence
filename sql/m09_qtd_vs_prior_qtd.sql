-- m09 — QTD vs Prior QTD %: this quarter so far vs the same
-- quarter last year
-- (Power BI DAX Time-Intelligence Pack, Mini #28 — SAMPLE data only)
--
-- PROBLEM: YTD vs prior YTD (M08) says the year is +48.09% ahead,
-- but it does not say WHERE the outperformance came from. QTD vs
-- prior QTD isolates the quarter: Q2 2026 is +75.42% on Q2 2025
-- (PKR 4,793,880 vs PKR 2,732,830) while Q1 2026 is only +17.94%
-- on Q1 2025 (PKR 2,921,940 vs PKR 2,477,500). The gap between
-- the two quarters is the promo quarter, measured cleanly — no
-- single month, no full half, just the quarter against its own
-- prior-year quarter.
--
-- DAX (dax/time_intelligence.dax, M09):
--   QTD vs Prior QTD % =
--   VAR CurrentQTD = [Total Revenue QTD]
--   VAR PriorQTD =
--       CALCULATE ( [Total Revenue QTD],
--                   SAMEPERIODLASTYEAR ( 'Date'[Date] ) )
--   RETURN DIVIDE ( CurrentQTD - PriorQTD, PriorQTD )
--
-- PERIOD: Q1 and Q2 2026 vs Q1 and Q2 2025.
--
-- RETURNS: 2 rows, one per quarter.
-- EXPECTED: Q1 +17.94% (PKR 2,921,940 vs PKR 2,477,500).
-- Q2 +75.42% (PKR 4,793,880 vs PKR 2,732,830).
-- COMMON MISTAKE: comparing the quarter with the prior QUARTER
-- (Q2 2026 vs Q1 2026) — that is a quarter-on-quarter change,
-- not a year-on-year one, and it answers a different question
-- (seasonality, not growth). SAMEPERIODLASTYEAR shifts by a year,
-- never by a quarter. The second classic mistake is comparing a
-- part-quarter with a full prior quarter — both sides must be
-- quarter-to-date at the same point.

WITH mart AS (
    SELECT
        CASE WHEN substr(o.order_date, 6, 2) IN ('01', '02', '03')
             THEN 'Q1' ELSE 'Q2' END AS quarter,
        substr(o.order_date, 1, 4) AS year,
        CAST(ROUND(i.quantity * i.unit_price_pkr
                   * (1.0 - o.discount_pct)) AS INTEGER) AS net_pkr
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    WHERE (o.order_date >= '2026-01-01'
           AND o.order_date <= '2026-06-30')
       OR (o.order_date >= '2025-01-01'
           AND o.order_date <= '2025-06-30')
),
quarterly AS (
    SELECT year, quarter, SUM(net_pkr) AS net_pkr
    FROM mart
    GROUP BY year, quarter
)
SELECT
    '2026 ' || cur.quarter AS quarter,
    cur.net_pkr AS revenue_current_pkr,
    pri.net_pkr AS revenue_prior_pkr,
    ROUND((cur.net_pkr - pri.net_pkr) * 100.0 / pri.net_pkr, 2)
        AS qtd_vs_prior_qtd_pct
FROM quarterly AS cur
JOIN quarterly AS pri
  ON pri.year = '2025' AND pri.quarter = cur.quarter
WHERE cur.year = '2026'
ORDER BY cur.quarter;
