-- m05 — YoY Revenue Growth %: this month vs the same month last
-- year
-- (Power BI DAX Time-Intelligence Pack, Mini #28 — SAMPLE data only)
--
-- PROBLEM: MoM growth is noisy — a promo month makes the next
-- month look like a collapse. YoY growth compares like with
-- like (the same month, one year apart), so seasonality and the
-- promo calendar cancel out. This is the measure a manager
-- actually asks for, and it is the reason this pack ships 18
-- months of data: a YoY measure needs a prior year, not an
-- invented baseline.
--
-- DAX (dax/time_intelligence.dax, M05):
--   YoY Revenue Growth % =
--   VAR CurrentRevenue = [Total Revenue]
--   VAR LastYearRevenue = [Prior Year Revenue]
--   RETURN DIVIDE ( CurrentRevenue - LastYearRevenue,
--                   LastYearRevenue )
--
-- PERIOD: Jan–Jun 2026 vs Jan–Jun 2025, one row per month.
--
-- RETURNS: 6 rows, one per month.
-- EXPECTED: Jan +15.11% · Feb +21.92% · Mar +17.00% ·
-- Apr +68.65% · May +84.67% · Jun +73.87%.
-- May is the biggest YoY month of the half — because May 2025
-- was the second-weakest month of H1 2025 (PKR 828,900; August
-- 2025 was weaker at PKR 773,570) while May 2026
-- was a promo month. The percent alone hides the base; read it
-- with M04's prior-year number.
-- COMMON MISTAKE: comparing H1 2026 with the WHOLE of 2025
-- (all 12 months, PKR 10,831,570) — that makes growth look
-- negative and is the most common YoY error in the wild. YoY
-- compares the SAME period, never a half with a full year. The
-- second classic mistake is DIVIDE by the current period
-- instead of the prior one — (Current − Prior) / Current
-- understates every growth number.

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
    pri.net_pkr AS prior_year_net_pkr,
    ROUND((cur.net_pkr - pri.net_pkr) * 100.0 / pri.net_pkr, 2)
        AS yoy_growth_pct
FROM monthly AS cur
JOIN monthly AS pri
  ON pri.month = '2025-' || substr(cur.month, 6, 2)
WHERE cur.month >= '2026-01'
ORDER BY cur.month;
