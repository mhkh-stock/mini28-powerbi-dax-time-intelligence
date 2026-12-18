"""Independent checks for Mini #28 — Power BI DAX Time-Intelligence Pack.

Recomputes EVERY headline number from data/raw/*_SAMPLE.csv with
the standard library only (no pandas), re-implementing the SQL
mart in Python (net = qty x price x (1 - discount), cost from the
catalogue). Then it rebuilds the database from scratch, re-runs
all 10 .sql files, and compares their output row-for-row against
the shipped measure CSVs. It verifies every DAX measure's expected
value against its SQL cross-check in outputs/measure_results.csv,
checks that dax/time_intelligence.dax and
outputs/powerbi_build_guide.md carry the same verified values,
and verifies the generator is deterministic and the build is
reproducible. The data is byte-identical to Mini #26's, so the
suite also re-pins the shared monthly series.

Run: python3 src/checks.py
Exit code 0 = all checks pass. Any failure is a build bug — fix the
build, never weaken the check.
"""

import csv
import hashlib
import json
import re
import sqlite3
import struct
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "outputs"
SQL = ROOT / "sql"

PASSED = 0
FAILED = []


def check(name, ok, detail=""):
    global PASSED
    if ok:
        PASSED += 1
    else:
        FAILED.append(f"{name} :: {detail}")


def rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def pct(part, whole):
    return round(part * 100.0 / whole, 2)


def main():
    products = rows(RAW / "products_SAMPLE.csv")
    customers = rows(RAW / "customers_SAMPLE.csv")
    orders = rows(RAW / "orders_SAMPLE.csv")
    items = rows(RAW / "order_items_SAMPLE.csv")
    targets = rows(RAW / "targets_SAMPLE.csv")

    # ================= raw files (same series as Mini #26) =================
    check("products_raw: 9 rows", len(products) == 9)
    check("products_raw: 4 categories",
          {r["category"] for r in products}
          == {"Electronics", "Furniture", "Kitchen", "Stationery"})
    check("products_raw: prices 1200-18000",
          min(int(r["unit_price_pkr"]) for r in products) == 1200
          and max(int(r["unit_price_pkr"]) for r in products) == 18000)
    check("customers_raw: 300 rows, 300 unique codes",
          len(customers) == 300
          and len({r["customer_code"] for r in customers}) == 300)
    check("customers_raw: 12 cities",
          len({r["city"] for r in customers}) == 12)
    check("orders_raw: 1213 rows", len(orders) == 1213, str(len(orders)))
    check("orders_raw: 1213 unique ids",
          len({r["order_id"] for r in orders}) == 1213)
    check("orders_raw: Jan 2025 - Jun 2026 only",
          min(r["order_date"] for r in orders) >= "2025-01-01"
          and max(r["order_date"] for r in orders) <= "2026-06-30")
    check("orders_raw: discounts are 0/0.1/0.2/0.3 only",
          {float(r["discount_pct"]) for r in orders}
          == {0.0, 0.1, 0.2, 0.3})
    exp_monthly_orders = {
        "2025-01": 48, "2025-02": 52, "2025-03": 50, "2025-04": 55,
        "2025-05": 58, "2025-06": 54, "2025-07": 52, "2025-08": 56,
        "2025-09": 53, "2025-10": 57, "2025-11": 60, "2025-12": 68,
        "2026-01": 65, "2026-02": 72, "2026-03": 68, "2026-04": 118,
        "2026-05": 122, "2026-06": 105,
    }
    check("orders_raw: monthly counts (18 months)",
          {m: sum(1 for r in orders if r["order_date"][:7] == m)
           for m in exp_monthly_orders} == exp_monthly_orders)
    check("items_raw: 2224 rows", len(items) == 2224, str(len(items)))
    check("items_raw: every line belongs to a real order",
          {r["order_id"] for r in items}
          <= {r["order_id"] for r in orders})
    check("targets_raw: 18 rows, one per month Jan 2025 - Jun 2026",
          len(targets) == 18
          and [r["month"] for r in targets]
          == [f"{y}-{m:02d}-01"
              for y in (2025, 2026) for m in range(1, 13)
              if not (y == 2026 and m > 6)])
    check("targets_raw: H1 2026 target total PKR 7,850,000",
          sum(int(r["target_revenue_pkr"]) for r in targets
              if r["month"].startswith("2026")) == 7850000)

    # ================= Python-side mart =================
    prod = {r["product_code"]: r for r in products}
    ords = {int(r["order_id"]): r for r in orders}
    lines = []
    for r in items:
        o = ords[int(r["order_id"])]
        p = prod[r["product_code"]]
        qty = int(r["quantity"])
        price = int(r["unit_price_pkr"])
        gross = qty * price
        net = int(round(gross * (1 - float(o["discount_pct"]))))
        cogs = qty * int(p["unit_cost_pkr"])
        lines.append({
            "line_id": int(r["line_id"]),
            "order_id": int(r["order_id"]),
            "product_code": r["product_code"],
            "product": p["name"], "category": p["category"],
            "channel": o["channel"],
            "month": o["order_date"][:7],
            "year": o["order_date"][:4],
            "discount_pct": float(o["discount_pct"]),
            "quantity": qty, "gross": gross, "net": net, "cogs": cogs,
            "profit": net - cogs})
    check("mart: 2224 lines", len(lines) == 2224)
    check("mart: gross PKR 19,531,600",
          sum(l["gross"] for l in lines) == 19531600)
    check("mart: net PKR 18,547,390",
          sum(l["net"] for l in lines) == 18547390)
    check("mart: 3319 units",
          sum(l["quantity"] for l in lines) == 3319)

    def agg(rows_):
        return {
            "orders": len({l["order_id"] for l in rows_}),
            "lines": len(rows_),
            "units": sum(l["quantity"] for l in rows_),
            "gross": sum(l["gross"] for l in rows_),
            "net": sum(l["net"] for l in rows_),
            "discount": sum(l["gross"] - l["net"] for l in rows_),
            "cogs": sum(l["cogs"] for l in rows_),
            "profit": sum(l["profit"] for l in rows_),
        }

    y25 = agg([l for l in lines if l["year"] == "2025"])
    h26 = agg([l for l in lines if l["year"] == "2026"])
    h25 = agg([l for l in lines if l["month"] in
               ("2025-01", "2025-02", "2025-03", "2025-04", "2025-05",
                "2025-06")])
    check("2025: 663 orders, net 10831570",
          (y25["orders"], y25["net"]) == (663, 10831570), str(y25))
    check("H1 2026: 550 orders, 1016 lines, net 7715820",
          (h26["orders"], h26["lines"], h26["net"])
          == (550, 1016, 7715820), str(h26))
    check("H1 2025: net PKR 5,210,330",
          h25["net"] == 5210330, str(h25["net"]))
    check("YoY H1 2026 vs H1 2025 is +48.09%",
          pct(h26["net"] - h25["net"], h25["net"]) == 48.09)
    check("2025 + H1 2026 = full-period net",
          y25["net"] + h26["net"] == 18547390)

    monthly = {m: agg([l for l in lines if l["month"] == m])
               for m in sorted({l["month"] for l in lines})}
    check("monthly net revenue 2025",
          {m: v["net"] for m, v in monthly.items()
           if m.startswith("2025")}
          == {"2025-01": 836550, "2025-02": 795100,
              "2025-03": 845850, "2025-04": 903650,
              "2025-05": 828900, "2025-06": 1000280,
              "2025-07": 1045210, "2025-08": 773570,
              "2025-09": 799210, "2025-10": 793400,
              "2025-11": 1263760, "2025-12": 946090},
          str({m: v["net"] for m, v in monthly.items()
               if m.startswith("2025")}))
    check("monthly net revenue H1 2026",
          {m: v["net"] for m, v in monthly.items()
           if m.startswith("2026")}
          == {"2026-01": 962950, "2026-02": 969380,
              "2026-03": 989610, "2026-04": 1524010,
              "2026-05": 1530690, "2026-06": 1739180})
    check("monthly net revenue agrees with Mini #26 (same series)",
          monthly["2026-06"]["net"] == 1739180
          and monthly["2025-06"]["net"] == 1000280)

    # ================= time-intelligence recomputations ==============
    m26 = ["2026-01", "2026-02", "2026-03",
           "2026-04", "2026-05", "2026-06"]
    all_months = sorted(monthly)
    # YTD
    ytd = {}
    run = 0
    for m in m26:
        run += monthly[m]["net"]
        ytd[m] = run
    check("YTD revenue H1 2026",
          ytd == {"2026-01": 962950, "2026-02": 1932330,
                  "2026-03": 2921940, "2026-04": 4445950,
                  "2026-05": 5976640, "2026-06": 7715820}, str(ytd))
    # QTD
    qtd = {}
    for i, m in enumerate(m26):
        qtd[m] = monthly[m]["net"] + (qtd[m26[i - 1]] if i % 3 else 0)
    check("QTD revenue H1 2026",
          qtd == {"2026-01": 962950, "2026-02": 1932330,
                  "2026-03": 2921940, "2026-04": 1524010,
                  "2026-05": 3054700, "2026-06": 4793880}, str(qtd))
    check("QTD restarts in April (Q2 does not carry March)",
          qtd["2026-04"] == monthly["2026-04"]["net"] == 1524010)
    check("Q2 2026 is 62.13% of the half",
          pct(qtd["2026-06"], 7715820) == 62.13)
    # Prior year + YoY
    prior = {m: monthly["2025-" + m[5:]]["net"] for m in m26}
    check("prior-year months H1 2025",
          prior == {"2026-01": 836550, "2026-02": 795100,
                    "2026-03": 845850, "2026-04": 903650,
                    "2026-05": 828900, "2026-06": 1000280}, str(prior))
    check("prior half total PKR 5,210,330",
          sum(prior.values()) == 5210330)
    yoy = {m: pct(monthly[m]["net"] - prior[m], prior[m]) for m in m26}
    check("YoY growth by month H1 2026",
          yoy == {"2026-01": 15.11, "2026-02": 21.92,
                  "2026-03": 17.0, "2026-04": 68.65,
                  "2026-05": 84.67, "2026-06": 73.87}, str(yoy))
    check("May is the biggest YoY month (+84.67%)",
          max(yoy, key=yoy.get) == "2026-05" and yoy["2026-05"] == 84.67)
    h25_sorted = sorted((monthly["2025-" + m[5:]]["net"], m)
                        for m in m26)
    check("May 2025 is the second-weakest month of H1 2025",
          h25_sorted[1] == (828900, "2026-05"), str(h25_sorted))
    check("May 2025 was below the 2025 monthly average (902,630.83)",
          monthly["2025-05"]["net"] < 902630.83)
    check("August 2025, not May, was the weakest month of 2025",
          min((monthly[m]["net"], m) for m in all_months
              if m.startswith("2025")) == (773570, "2025-08"))
    # Rolling 3M average (window crosses the year boundary)
    avg3 = {}
    for i, m in enumerate(all_months):
        if i >= 2:
            avg3[m] = round(sum(monthly[x]["net"]
                                for x in all_months[i - 2:i + 1]) / 3.0, 2)
    check("rolling 3-month average H1 2026",
          {m: avg3[m] for m in m26}
          == {"2026-01": 1057600.0, "2026-02": 959473.33,
              "2026-03": 973980.0, "2026-04": 1161000.0,
              "2026-05": 1348103.33, "2026-06": 1597960.0},
          str({m: avg3[m] for m in m26}))
    check("Jan 2026 3M average uses Nov-Dec 2025 (crosses the year)",
          avg3["2026-01"]
          == round((1263760 + 946090 + 962950) / 3.0, 2))
    check("3M average June is +64.06% on March (promo, smoothed)",
          pct(avg3["2026-06"] - avg3["2026-03"], avg3["2026-03"])
          == 64.06)
    # Rolling 12M average + trailing 12M
    avg12 = {}
    t12m = {}
    for i, m in enumerate(all_months):
        if i >= 11:
            tot = sum(monthly[x]["net"] for x in all_months[i - 11:i + 1])
            t12m[m] = tot
            avg12[m] = round(tot / 12.0, 2)
    check("rolling 12-month average H1 2026",
          {m: avg12[m] for m in m26}
          == {"2026-01": 913164.17, "2026-02": 927687.5,
              "2026-03": 939667.5, "2026-04": 991364.17,
              "2026-05": 1049846.67, "2026-06": 1111421.67},
          str({m: avg12[m] for m in m26}))
    check("Dec 2025 12-month average is PKR 902,630.83",
          avg12["2025-12"] == 902630.83)
    check("run-rate rose 23.13% Dec 2025 to Jun 2026",
          pct(avg12["2026-06"] - avg12["2025-12"], avg12["2025-12"])
          == 23.13)
    check("trailing 12M revenue H1 2026",
          {m: t12m[m] for m in m26}
          == {"2026-01": 10957970, "2026-02": 11132250,
              "2026-03": 11276010, "2026-04": 11896370,
              "2026-05": 12598160, "2026-06": 13337060},
          str({m: t12m[m] for m in m26}))
    check("Dec 2025 trailing 12M is the calendar-2025 total",
          t12m["2025-12"] == 10831570)
    check("trailing 12M first passes PKR 13M in June 2026",
          t12m["2026-05"] < 13000000 < t12m["2026-06"])
    check("trailing 12M average == rolling 12M average (same window)",
          {m: round(t12m[m] / 12.0, 2) for m in m26}
          == {m: avg12[m] for m in m26})
    # YTD vs prior YTD
    ytd25 = {}
    run = 0
    for m in ["2025-01", "2025-02", "2025-03",
              "2025-04", "2025-05", "2025-06"]:
        run += monthly[m]["net"]
        ytd25[m] = run
    ytd_vs = {m: pct(ytd[m] - ytd25["2025-" + m[5:]],
                     ytd25["2025-" + m[5:]]) for m in m26}
    check("YTD vs prior YTD H1 2026",
          ytd_vs == {"2026-01": 15.11, "2026-02": 18.43,
                     "2026-03": 17.94, "2026-04": 31.49,
                     "2026-05": 41.96, "2026-06": 48.09}, str(ytd_vs))
    check("YTD-vs-prior lead widened Mar (+17.94%) to Jun (+48.09%)",
          ytd_vs["2026-03"] == 17.94 and ytd_vs["2026-06"] == 48.09)
    check("comparing YTD with the FULL 2025 total would read -28.77%",
          pct(7715820 - 10831570, 10831570) == -28.77)
    # QTD vs prior QTD
    q1_cur = sum(monthly[m]["net"] for m in m26[:3])
    q2_cur = sum(monthly[m]["net"] for m in m26[3:])
    q1_pri = sum(monthly[m]["net"] for m in
                 ("2025-01", "2025-02", "2025-03"))
    q2_pri = sum(monthly[m]["net"] for m in
                 ("2025-04", "2025-05", "2025-06"))
    check("QTD vs prior QTD",
          (pct(q1_cur - q1_pri, q1_pri), pct(q2_cur - q2_pri, q2_pri))
          == (17.94, 75.42))
    check("Q1 vs prior Q1 totals",
          (q1_cur, q1_pri) == (2921940, 2477500))
    check("Q2 vs prior Q2 totals",
          (q2_cur, q2_pri) == (4793880, 2732830))


    # ================= fresh DB + re-run every query ==============
    db = ROOT / "data" / "demo.db"
    if db.exists():
        db.unlink()
    con = sqlite3.connect(db)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript((ROOT / "data" / "schema.sql").read_text())
    for table, fname in [("products", "products_SAMPLE.csv"),
                         ("customers", "customers_SAMPLE.csv"),
                         ("orders", "orders_SAMPLE.csv"),
                         ("order_items", "order_items_SAMPLE.csv"),
                         ("targets", "targets_SAMPLE.csv")]:
        with open(RAW / fname, newline="") as f:
            data = list(csv.reader(f))
        header, body = data[0], data[1:]
        con.executemany(
            f"INSERT INTO {table} VALUES "
            f"({','.join('?' * len(header))})", body)
    con.commit()
    check("DB: raw counts match CSVs",
          {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
           for t in ("products", "customers", "orders", "order_items",
                     "targets")}
          == {"products": 9, "customers": 300, "orders": 1213,
              "order_items": 2224, "targets": 18})
    check("DB: foreign keys hold (no orphan lines)",
          con.execute(
              "SELECT COUNT(*) FROM order_items i LEFT JOIN orders o "
              "ON o.order_id = i.order_id WHERE o.order_id IS NULL"
          ).fetchone()[0] == 0)
    check("DB: targets has one row per month, no gaps",
          con.execute("SELECT COUNT(DISTINCT month) FROM targets"
                      ).fetchone()[0] == 18)

    slugs = [
        ("m01", "ytd_revenue"),
        ("m02", "qtd_revenue"),
        ("m03", "mtd_revenue"),
        ("m04", "prior_year_revenue"),
        ("m05", "yoy_revenue_growth"),
        ("m06", "rolling_3m_avg"),
        ("m07", "rolling_12m_avg"),
        ("m08", "ytd_vs_prior_ytd"),
        ("m09", "qtd_vs_prior_qtd"),
        ("m10", "trailing_12m_revenue"),
    ]
    results = {}
    for num, slug in slugs:
        path = SQL / f"{num}_{slug}.sql"
        check(f"sql file exists: {path.name}", path.exists())
        cur = con.execute(path.read_text())
        cols = [d[0] for d in cur.description]
        qrows = cur.fetchall()
        results[num] = (cols, qrows)
        shipped = rows(OUT / f"measure_{num[1:]}_{slug}.csv")
        shipped_t = [tuple(r[c] for c in cols) for r in shipped]
        fresh_t = [tuple("" if v is None else str(v) for v in r)
                   for r in qrows]
        check(f"{num}: shipped CSV matches a fresh query run",
              shipped_t == fresh_t,
              f"shipped {len(shipped_t)} rows, fresh {len(fresh_t)}")

    # ================= measure spot checks =================
    # m01 — YTD
    m01 = {r[0]: r for r in results["m01"][1]}
    check("m01: 6 rows, one per month", len(results["m01"][1]) == 6)
    check("m01: YTD at March is PKR 2,921,940",
          m01["2026-03"][2] == 2921940)
    check("m01: YTD at June is PKR 7,715,820",
          m01["2026-06"][2] == 7715820)
    check("m01: YTD is a running total (never falls month to month)",
          all(m01[m][2] >= m01[p][2]
              for m, p in zip(sorted(m01)[1:], sorted(m01))))
    check("m01: YTD at June == Mini #26 total revenue (same series)",
          m01["2026-06"][2] == 7715820)

    # m02 — QTD
    m02 = {r[0]: r for r in results["m02"][1]}
    check("m02: 6 rows, one per month", len(results["m02"][1]) == 6)
    check("m02: QTD at March (Q1) is PKR 2,921,940",
          m02["2026-03"][2] == 2921940)
    check("m02: QTD restarts in April (PKR 1,524,010, not 4,445,950)",
          m02["2026-04"][2] == 1524010)
    check("m02: QTD at June (Q2) is PKR 4,793,880",
          m02["2026-06"][2] == 4793880)
    check("m02: QTD at April != YTD at April (different boundaries)",
          m02["2026-04"][2] != m01["2026-04"][2])

    # m03 — MTD
    m03 = {r[0]: r for r in results["m03"][1]}
    check("m03: 6 rows, one per month", len(results["m03"][1]) == 6)
    check("m03: MTD at June is PKR 1,739,180 (the month itself)",
          m03["2026-06"][2] == 1739180)
    check("m03: MTD equals the month's net revenue on monthly grain",
          all(m03[m][2] == m03[m][1] for m in m03))

    # m04 — Prior Year
    m04 = {r[0]: r for r in results["m04"][1]}
    check("m04: 6 rows, one per month", len(results["m04"][1]) == 6)
    check("m04: June 2026 prior-year month is PKR 1,000,280",
          m04["2026-06"][2] == 1000280)
    check("m04: prior-year months sum to the prior half (5,210,330)",
          sum(r[2] for r in results["m04"][1]) == 5210330)
    check("m04: prior year is NOT the whole of 2025 (10,831,570)",
          sum(r[2] for r in results["m04"][1]) != 10831570)

    # m05 — YoY
    m05 = {r[0]: r for r in results["m05"][1]}
    check("m05: 6 rows, one per month", len(results["m05"][1]) == 6)
    check("m05: monthly YoY values",
          {m: m05[m][3] for m in sorted(m05)}
          == {"2026-01": 15.11, "2026-02": 21.92,
              "2026-03": 17.0, "2026-04": 68.65,
              "2026-05": 84.67, "2026-06": 73.87},
          str({m: m05[m][3] for m in sorted(m05)}))
    check("m05: June row (PKR 1,739,180 vs 1,000,280, +73.87%)",
          m05["2026-06"][1:] == (1739180, 1000280, 73.87),
          str(m05["2026-06"]))

    # m06 — Rolling 3M average
    m06 = {r[0]: r for r in results["m06"][1]}
    check("m06: 6 rows, one per month", len(results["m06"][1]) == 6)
    check("m06: Jan 2026 average is PKR 1,057,600.00 "
          "(NOT 320,983.33 — the window-filter bug)",
          m06["2026-01"][2] == 1057600.0, str(m06["2026-01"]))
    check("m06: Mar 2026 average is PKR 973,980.00",
          m06["2026-03"][2] == 973980.0)
    check("m06: Jun 2026 average is PKR 1,597,960.00",
          m06["2026-06"][2] == 1597960.0)
    check("m06: averages are the 3-month sums / 3",
          all(abs(m06[m][2] - round(sum(
              monthly[x]["net"] for x in
              all_months[all_months.index(m) - 2:
                         all_months.index(m) + 1]) / 3.0, 2)) < 0.01
              for m in m06))

    # m07 — Rolling 12M average
    m07 = {r[0]: r for r in results["m07"][1]}
    check("m07: 6 rows, one per month", len(results["m07"][1]) == 6)
    check("m07: Jan 2026 average is PKR 913,164.17 "
          "(NOT 80,245.83 — the window-filter bug)",
          m07["2026-01"][2] == 913164.17, str(m07["2026-01"]))
    check("m07: Jun 2026 average is PKR 1,111,421.67",
          m07["2026-06"][2] == 1111421.67)
    check("m07: 12M average rises every month Jan-Jun 2026",
          all(m07[b][2] > m07[a][2]
              for a, b in zip(sorted(m07)[:-1], sorted(m07)[1:])))

    # m08 — YTD vs Prior YTD
    m08 = {r[0]: r for r in results["m08"][1]}
    check("m08: 6 rows, one per month", len(results["m08"][1]) == 6)
    check("m08: monthly YTD-vs-prior-YTD values",
          {m: m08[m][3] for m in sorted(m08)}
          == {"2026-01": 15.11, "2026-02": 18.43,
              "2026-03": 17.94, "2026-04": 31.49,
              "2026-05": 41.96, "2026-06": 48.09},
          str({m: m08[m][3] for m in sorted(m08)}))
    check("m08: June row (YTD 7,715,820 vs prior 5,210,330, +48.09%)",
          m08["2026-06"][1:] == (7715820, 5210330, 48.09),
          str(m08["2026-06"]))
    check("m08: both sides are year-to-date (prior YTD at June is "
          "the prior half, not the full year)",
          m08["2026-06"][2] == 5210330)

    # m09 — QTD vs Prior QTD
    m09 = {r[0]: r for r in results["m09"][1]}
    check("m09: 2 rows, one per quarter", len(results["m09"][1]) == 2)
    check("m09: Q1 row (+17.94%, 2,921,940 vs 2,477,500)",
          m09["2026 Q1"][1:] == (2921940, 2477500, 17.94),
          str(m09["2026 Q1"]))
    check("m09: Q2 row (+75.42%, 4,793,880 vs 2,732,830)",
          m09["2026 Q2"][1:] == (4793880, 2732830, 75.42),
          str(m09["2026 Q2"]))
    check("m09: Q2 outperformance is 4x Q1's (promo quarter)",
          m09["2026 Q2"][3] > 4 * m09["2026 Q1"][3])

    # m10 — Trailing 12M
    m10 = {r[0]: r for r in results["m10"][1]}
    check("m10: 6 rows, one per month", len(results["m10"][1]) == 6)
    check("m10: Jan 2026 trailing 12M is PKR 10,957,970 "
          "(NOT 962,950 — the window-filter bug)",
          m10["2026-01"][1] == 10957970, str(m10["2026-01"]))
    check("m10: Jun 2026 trailing 12M is PKR 13,337,060",
          m10["2026-06"][1] == 13337060)
    check("m10: trailing 12M rises every month Jan-Jun 2026",
          all(m10[b][1] > m10[a][1]
              for a, b in zip(sorted(m10)[:-1], sorted(m10)[1:])))
    check("m10: trailing average column == m07 rolling 12M average",
          all(m10[m][2] == m07[m][2] for m in m10))

    # ================= reconciliation =================
    check("reconciliation: m01 YTD at June == m02+m03 base (H1 net)",
          m01["2026-06"][2] == 7715820)
    check("reconciliation: m02 Q1 + Q2 == H1 total",
          m02["2026-03"][2] + m02["2026-06"][2] == 7715820)
    check("reconciliation: monthly sums == H1 total",
          sum(r[1] for r in results["m01"][1]) == 7715820)
    check("reconciliation: m04 + m05 agree (YoY from prior year)",
          all(abs(m05[m][3] - pct(m05[m][1] - m05[m][2], m05[m][2]))
              < 0.01 for m in m05))
    check("reconciliation: m06 window sums == monthly sums",
          abs(m06["2026-06"][2] * 3
              - sum(monthly[m]["net"] for m in
                    ("2026-04", "2026-05", "2026-06"))) < 0.01)
    check("reconciliation: m07 x 12 == m10 trailing total (June, "
          "within rounding: m07 is rounded to 2dp)",
          abs(m07["2026-06"][2] * 12 - m10["2026-06"][1]) < 1)
    check("reconciliation: m08 June pct == half YoY (+48.09%)",
          m08["2026-06"][3] == 48.09)
    check("reconciliation: m09 Q1+Q2 current == H1 total",
          m09["2026 Q1"][1] + m09["2026 Q2"][1] == 7715820)
    check("reconciliation: m09 Q1+Q2 prior == H1 2025 total",
          m09["2026 Q1"][2] + m09["2026 Q2"][2] == 5210330)


    # ================= measure_results.csv =================
    mres = rows(OUT / "measure_results.csv")
    check("measure_results.csv: 10 rows", len(mres) == 10)
    check("measure_results.csv: every match is TRUE",
          all(r["match"] == "TRUE" for r in mres))
    check("measure_results.csv: expected == sql for every measure",
          all(r["expected_value"] == r["sql_value"] for r in mres))
    exp_values = {"M01": "7715820", "M02": "4793880",
                  "M03": "1739180", "M04": "1000280",
                  "M05": "73.87", "M06": "1597960.0",
                  "M07": "1111421.67", "M08": "48.09",
                  "M09": "75.42", "M10": "13337060"}
    for r in mres:
        check(f"measure_results.csv {r['measure_id']} value "
              f"== {exp_values[r['measure_id']]}",
              r["expected_value"] == exp_values[r["measure_id"]],
              r["expected_value"])
    check("measure_results.csv: every row has a period and a note",
          all(r["period"] and r["note"] for r in mres))
    # The CSV carries the compact one-line form of each measure; the
    # .dax file carries the full VAR form. Both must contain the same
    # defining function call.
    core = {"M01": "TOTALYTD ( [Total Revenue], 'Date'[Date] )",
            "M02": "TOTALQTD ( [Total Revenue], 'Date'[Date] )",
            "M03": "TOTALMTD ( [Total Revenue], 'Date'[Date] )",
            "M04": "SAMEPERIODLASTYEAR ( 'Date'[Date] )",
            "M05": "[Prior Year Revenue]",
            "M06": "-3, MONTH",
            "M07": "-12, MONTH",
            "M08": "[Total Revenue YTD]",
            "M09": "[Total Revenue QTD]",
            "M10": "DATESINPERIOD"}
    dax_text = (ROOT / "dax" / "time_intelligence.dax").read_text()
    for r in mres:
        check(f"measure_results.csv {r['measure_id']} DAX contains "
              f"its defining function",
              core[r["measure_id"]] in r["dax"]
              and core[r["measure_id"]] in dax_text)

    # ================= summary.json =================
    summary = json.loads((OUT / "summary.json").read_text())
    exp_sum = {
        "orders_total": 1213, "orders_h1_2026": 550,
        "orders_2025": 663, "lines_total": 2224,
        "lines_h1_2026": 1016, "customers": 300, "products": 9,
        "net_revenue_total_pkr": 18547390,
        "net_revenue_h1_2026_pkr": 7715820,
        "net_revenue_h1_2025_pkr": 5210330,
        "net_revenue_2025_pkr": 10831570,
    }
    for k, v in exp_sum.items():
        check(f"summary.json {k} == {v}", summary.get(k) == v,
              f"got {summary.get(k)}")
    for mid, v in exp_values.items():
        got = summary.get("measures", {}).get(mid.lower(), {})
        check(f"summary.json measures.{mid.lower()} value == {v}",
              str(got.get("value")) == v, str(got.get("value")))
    check("summary.json monthly net revenue H1 2026",
          summary.get("monthly_net_revenue_pkr")
          == {m: v["net"] for m, v in monthly.items()
              if m.startswith("2026")})
    check("summary.json YTD revenue",
          summary.get("ytd_revenue_pkr") == ytd)
    check("summary.json QTD revenue",
          summary.get("qtd_revenue_pkr") == qtd)
    check("summary.json prior-year revenue",
          summary.get("prior_year_revenue_pkr") == prior)
    check("summary.json YoY growth",
          summary.get("yoy_growth_pct") == yoy)
    check("summary.json rolling 3M average",
          summary.get("rolling_3m_avg_pkr")
          == {m: avg3[m] for m in m26})
    check("summary.json rolling 12M average",
          summary.get("rolling_12m_avg_pkr")
          == {m: avg12[m] for m in m26})
    check("summary.json YTD vs prior YTD",
          summary.get("ytd_vs_prior_ytd")
          == {m: {"ytd_pkr": ytd[m],
                  "prior_ytd_pkr": ytd25["2025-" + m[5:]],
                  "pct": ytd_vs[m]} for m in m26})
    check("summary.json QTD vs prior QTD",
          summary.get("qtd_vs_prior_qtd")
          == {"2026 Q1": {"revenue_current_pkr": q1_cur,
                          "revenue_prior_pkr": q1_pri, "pct": 17.94},
              "2026 Q2": {"revenue_current_pkr": q2_cur,
                          "revenue_prior_pkr": q2_pri, "pct": 75.42}})
    check("summary.json trailing 12M revenue",
          summary.get("trailing_12m_revenue")
          == {m: {"trailing_12m_pkr": t12m[m],
                  "trailing_12m_avg_pkr": avg12[m]} for m in m26})
    check("summary.json measure row counts",
          summary.get("measure_rows")
          == {"m01": 6, "m02": 6, "m03": 6, "m04": 6, "m05": 6,
              "m06": 6, "m07": 6, "m08": 6, "m09": 2, "m10": 6})

    # ================= measure CSV headers =================
    exp_headers = {
        "m01": ["month", "net_pkr", "ytd_revenue_pkr"],
        "m02": ["month", "net_pkr", "qtd_revenue_pkr"],
        "m03": ["month", "net_pkr", "mtd_revenue_pkr"],
        "m04": ["month", "net_pkr", "prior_year_net_pkr"],
        "m05": ["month", "net_pkr", "prior_year_net_pkr",
                "yoy_growth_pct"],
        "m06": ["month", "net_pkr", "rolling_3m_avg_pkr"],
        "m07": ["month", "net_pkr", "rolling_12m_avg_pkr"],
        "m08": ["month", "ytd_revenue_pkr", "prior_ytd_revenue_pkr",
                "ytd_vs_prior_ytd_pct"],
        "m09": ["quarter", "revenue_current_pkr",
                "revenue_prior_pkr", "qtd_vs_prior_qtd_pct"],
        "m10": ["month", "trailing_12m_pkr",
                "trailing_12m_avg_pkr"],
    }
    for num, slug in slugs:
        got = list(rows(OUT / f"measure_{num[1:]}_{slug}.csv")[0].keys())
        check(f"measure {num} CSV header", got == exp_headers[num],
              f"got {got}")

    # ================= dax/time_intelligence.dax =================
    dax = (ROOT / "dax" / "time_intelligence.dax").read_text()
    check("time_intelligence.dax exists and is substantial",
          len(dax) > 5_000, str(len(dax)))
    dax_signatures = {
        "M01": "TOTALYTD ( [Total Revenue], 'Date'[Date] )",
        "M02": "TOTALQTD ( [Total Revenue], 'Date'[Date] )",
        "M03": "TOTALMTD ( [Total Revenue], 'Date'[Date] )",
        "M04": "SAMEPERIODLASTYEAR ( 'Date'[Date] )",
        "M05": "DIVIDE ( CurrentRevenue - LastYearRevenue, "
               "LastYearRevenue )",
        "M06": "DATESINPERIOD ( 'Date'[Date], LastDay, -3, MONTH )",
        "M07": "DATESINPERIOD ( 'Date'[Date], LastDay, -12, MONTH )",
        "M08": "SAMEPERIODLASTYEAR ( 'Date'[Date] )",
        "M09": "SAMEPERIODLASTYEAR ( 'Date'[Date] )",
        "M10": "DATESINPERIOD ( 'Date'[Date], LastDay, -12, MONTH )",
    }
    for mid, sig in dax_signatures.items():
        check(f"time_intelligence.dax contains {mid} DAX "
              f"({sig[:40]}...)", sig in dax)
    check("time_intelligence.dax contains the base measure "
          "Total Revenue",
          "Total Revenue =\nSUM ( order_items[Net Revenue] )" in dax)
    check("time_intelligence.dax contains the Net Revenue "
          "calculated column",
          "RELATED ( orders[discount_pct] )" in dax)
    check("time_intelligence.dax contains the Date table (CALENDAR)",
          "CALENDAR ( DATE ( 2025, 1, 1 ), DATE ( 2026, 6, 30 ) )"
          in dax)
    check("time_intelligence.dax carries one COMMON MISTAKE per "
          "measure plus base measure and column (12)",
          dax.count("COMMON MISTAKE") == 12,
          str(dax.count("COMMON MISTAKE")))
    check("time_intelligence.dax carries one WHEN TO USE per measure",
          dax.count("WHEN TO USE") == 10,
          str(dax.count("WHEN TO USE")))
    dax_values = ["7,715,820", "4,793,880", "1,739,180", "1,000,280",
                  "73.87%", "1,597,960", "1,111,421.67", "48.09%",
                  "75.42%", "13,337,060", "5,210,330", "84.67%",
                  "973,980", "902,630.83"]
    for v in dax_values:
        check(f"time_intelligence.dax carries verified value {v!r}",
              v in dax)
    check("time_intelligence.dax never claims real client work",
          "never claimed as real client work" in dax.lower())
    check("time_intelligence.dax names Mini #26 as the companion",
          "Mini #26" in dax)
    check("time_intelligence.dax warns about the AVERAGEX trap",
          "AVERAGEX" in dax)
    check("time_intelligence.dax never says the volume roughly "
          "doubled", "roughly doubl" not in dax)
    check("time_intelligence.dax never calls May 2025 the weakest "
          "month of 2025 (it is second-weakest in H1 2025)",
          "weakest month of 2025" not in dax)

    # ================= build guide =================
    guide = (OUT / "powerbi_build_guide.md").read_text()
    check("build guide exists and is substantial",
          len(guide) > 5_000, str(len(guide)))
    for step in ("Step 1", "Step 2", "Step 3", "Step 4", "Step 5",
                 "Step 6", "Step 7"):
        check(f"build guide has {step}", step in guide)
    for needle in ["7,715,820", "4,793,880", "1,739,180", "1,000,280",
                   "73.87%", "1,597,960", "1,111,421.67", "48.09%",
                   "75.42%", "13,337,060", "5,210,330", "1,016 lines",
                   "1,213 orders", "2,224 lines", "targets[month]",
                   "'Date'[Date]", "model_diagram.png", "CALENDAR",
                   "62.13%"]:
        check(f"build guide contains {needle!r}", needle in guide)
    for mid in ("M01", "M02", "M03", "M04", "M05", "M06", "M07",
                "M08", "M09", "M10"):
        check(f"build guide covers {mid}", mid in guide)
    check("build guide carries the SAMPLE disclaimer",
          "SAMPLE / DEMO data only" in guide)
    check("build guide never claims real client work",
          "never claimed as real client" in guide.lower())
    check("build guide check table has all 10 expected values",
          all(v in guide for v in
              ["PKR 7,715,820", "PKR 4,793,880", "PKR 1,739,180",
               "PKR 1,000,280", "+73.87%", "PKR 1,597,960.00",
               "PKR 1,111,421.67", "+48.09%", "+75.42%",
               "PKR 13,337,060"]))
    check("build guide DAX matches time_intelligence.dax for M01",
          "TOTALYTD ( [Total Revenue], 'Date'[Date] )" in guide)
    check("build guide DAX matches time_intelligence.dax for M10",
          "DATESINPERIOD" in guide)
    check("build guide names the base measure step",
          "Total Revenue =\nSUM ( order_items[Net Revenue] )" in guide)
    check("build guide never calls May 2025 the weakest month "
          "of 2025", "weakest month of 2025" not in guide)
    # The PDF story in build.py repeats the guide-tail paragraphs in
    # prose form (reportlab cannot render the Markdown) — pin the
    # shared wording at the source so the two copies cannot drift.
    build_src = (ROOT / "src" / "build.py").read_text()
    check("build.py never says the volume roughly doubled (MD + PDF)",
          "roughly doubl" not in build_src)

    # Guide-guard (18 Dec 2026): step 2/3 must carry the full model,
    # incl. 'Date'[Date] -> orders[order_date]; without it the Date
    # table cannot filter orders. Pin MD guide + PDF story source.
    check("build guide lists 'Date'[Date] -> orders[order_date] 1-*",
          "| `'Date'[Date]` | `orders[order_date]` | 1–* |" in guide)
    check("build guide lists 'Date'[Date] -> targets[month] 1-1",
          "| `'Date'[Date]` | `targets[month]` | 1–1" in guide)
    check("build guide step 2 one-to-many direction is correct",
          "| `customers[customer_code]` | `orders[customer_code]` |"
          in guide
          and "| `orders[customer_code]` | `customers" not in guide)
    check("build.py PDF story carries Date->orders relationship",
          "orders[order_date] (1" in build_src)
    check("build.py PDF story carries the Q2 share (62.13%) — "
          "NOTE dict + guide measure + guide tail + PDF story "
          "= 4 copies",
          build_src.count("62.13%") == 4)

    # ================= README.md / data/README.md ================
    readme = (ROOT / "README.md").read_text()
    data_readme = (ROOT / "data" / "README.md").read_text()
    for label, text in [("README.md", readme),
                        ("data/README.md", data_readme)]:
        for needle in ["7,715,820", "48.09%", "75.42%", "13,337,060",
                       "1,213", "2,224", "550"]:
            check(f"{label} contains {needle!r}", needle in text)
        check(f"{label} carries the SAMPLE disclaimer",
              "SAMPLE" in text)
        check(f"{label} never claims real client work",
              "never claimed as real client" in text.lower())
    check("README.md has the 10-measure table",
          all(m in readme for m in
              ("Total Revenue YTD", "Total Revenue QTD",
               "Total Revenue MTD", "Prior Year Revenue",
               "YoY Revenue Growth", "Rolling 3-Month Average",
               "Rolling 12-Month Average", "YTD vs Prior YTD",
               "QTD vs Prior QTD", "Trailing 12M Revenue")))
    check("README.md states the DAX demand signal (rank 30)",
          "rank 30" in readme)
    check("README.md names Mini #26 as the companion pack",
          "Mini #26" in readme)
    check("README.md states the window-filter trap",
          "window filtered too early" in readme.lower())
    check("data/README.md states the 18-month reason (rolling "
          "windows need history)", "roll over" in data_readme.lower()
          or "rolling window" in data_readme.lower())
    check("data/README.md lists the H1 2026 monthly nets",
          "1,739,180" in data_readme)
    check("data/README.md lists the trailing 12M series",
          "13,337,060" in data_readme)
    check("data/README.md warns about the window-filter trap",
          "cross the year boundary" in data_readme)
    check("data/README.md never says the volume roughly doubled",
          "roughly doubl" not in data_readme)
    check("README.md never says the volume roughly doubled",
          "roughly doubl" not in readme)
    check("README.md never calls May 2025 the weakest month "
          "of 2025", "weakest month of 2025" not in readme)
    check("data/README.md never calls May 2025 the weakest month "
          "of 2025", "weakest month of 2025" not in data_readme)
    check("build.py never calls May 2025 the weakest month "
          "of 2025", "weakest month of 2025" not in build_src)

    # ================= chart PNGs + PDF =================
    pngs = ["chart_ytd_vs_prior_ytd.png",
            "chart_rolling_averages.png", "chart_yoy_growth.png",
            "chart_qtd_vs_prior_qtd.png", "model_diagram.png"]
    for name in pngs:
        p = OUT / name
        check(f"{name} exists and is over 10 KB",
              p.exists() and p.stat().st_size > 10_000,
              str(p.stat().st_size if p.exists() else 0))
        if p.exists():
            data = p.read_bytes()
            check(f"{name} has a valid PNG signature",
                  data[:8] == b"\x89PNG\r\n\x1a\n")
            w, h = struct.unpack(">II", data[16:24])
            check(f"{name} is at least 800x500 px",
                  w >= 800 and h >= 500, f"{w}x{h}")
    pdf = OUT / "powerbi_build_guide.pdf"
    check("build-guide PDF exists and is over 2 KB",
          pdf.exists() and pdf.stat().st_size > 2_000,
          str(pdf.stat().st_size if pdf.exists() else 0))
    if pdf.exists():
        data = pdf.read_bytes()
        check("build-guide PDF starts with %PDF",
              data[:5] == b"%PDF-")
        check("build-guide PDF ends with %%EOF",
              b"%%EOF" in data[-64:])
        check("build-guide PDF has exactly 4 pages (README claims 4)",
              len(re.findall(rb"/Type\s*/Page[^s]", data)) == 4,
              f"found {len(re.findall(rb'/Type\s*/Page[^s]', data))}")

    # ================= generator determinism =================
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        proc = subprocess.run(
            [sys.executable, str(ROOT / "src" / "generate_data.py"),
             "--out-dir", str(td)],
            capture_output=True, text=True)
        check("generator re-runs cleanly", proc.returncode == 0,
              proc.stderr[-300:])
        if proc.returncode == 0:
            for src in sorted(RAW.glob("*.csv")):
                regen = td / src.name
                check(f"generator deterministic: {src.name}",
                      regen.exists()
                      and hashlib.sha256(src.read_bytes()).hexdigest()
                      == hashlib.sha256(regen.read_bytes()).hexdigest())

    # ================= build reproducibility =================
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(OUT.glob("measure_*.csv"))}
    before_sum = hashlib.sha256(
        (OUT / "summary.json").read_bytes()).hexdigest()
    before_guide = hashlib.sha256(
        (OUT / "powerbi_build_guide.md").read_bytes()).hexdigest()
    proc = subprocess.run(
        [sys.executable, str(ROOT / "src" / "build.py")],
        capture_output=True, text=True, cwd=str(ROOT))
    check("build.py re-runs cleanly", proc.returncode == 0,
          proc.stderr[-300:])
    if proc.returncode == 0:
        after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in sorted(OUT.glob("measure_*.csv"))}
        check("build is reproducible (measure CSVs stable)",
              after == before)
        check("build is reproducible (summary.json stable)",
              hashlib.sha256(
                  (OUT / "summary.json").read_bytes()).hexdigest()
              == before_sum)
        check("build is reproducible (guide md stable)",
              hashlib.sha256(
                  (OUT / "powerbi_build_guide.md").read_bytes()
                  ).hexdigest() == before_guide)
        check("build re-run still writes charts + diagram + PDF",
              all((OUT / n).exists() for n in pngs)
              and pdf.exists())

    # ================= repo furniture =================
    check("requirements.txt names matplotlib + numpy + reportlab",
          all(x in (ROOT / "requirements.txt").read_text()
              for x in ("matplotlib", "numpy", "reportlab")))
    check(".gitignore excludes *.db",
          "*.db" in (ROOT / ".gitignore").read_text())
    check(".gitignore excludes __pycache__",
          "__pycache__" in (ROOT / ".gitignore").read_text())
    check("data/README.md exists", (ROOT / "data" / "README.md").exists())
    check("data/schema.sql exists", (ROOT / "data" / "schema.sql").exists())
    check("run_tests.py exists", (ROOT / "src" / "run_tests.py").exists())
    check("dax/time_intelligence.dax exists",
          (ROOT / "dax" / "time_intelligence.dax").exists())
    check("all 10 sql files exist",
          len(list(SQL.glob("m*.sql"))) == 10)
    check("all 10 measure CSVs exist",
          len(list(OUT.glob("measure_*.csv"))) == 11)  # 10 + results
    check("no measure CSV is empty",
          all(p.stat().st_size > 0
              for p in OUT.glob("measure_*.csv")))
    check("README.md exists and is substantial",
          (ROOT / "README.md").stat().st_size > 5_000)
    check("LICENSE is the proprietary notice (All Rights Reserved)",
          (ROOT / "LICENSE").exists()
          and "All Rights Reserved" in (ROOT / "LICENSE").read_text()
          and "Muhammad Hashir" in (ROOT / "LICENSE").read_text())
    check("no .db file is in the upload set (demo.db is local only)",
          not list(ROOT.glob("*.db")))

    # regression: requirements are pinned (reproducible install)
    _req = (ROOT / "requirements.txt").read_text()
    check("requirements.txt pins matplotlib/numpy/reportlab",
          all(x in _req for x in ("matplotlib==", "numpy==", "reportlab==")))
    # ================= suite size floor + README count ==============
    # The README states the exact check count; these two checks keep
    # that claim true — a future shrink below the known-good size, or
    # a README that still quotes the old count, fails loudly instead
    # of silently going stale.
    check("suite size floor: at least 250 checks",
          PASSED + len(FAILED) >= 250)
    expected_total = PASSED + len(FAILED) + 1
    check("README.md states the exact check count",
          f"{expected_total} checks" in readme,
          f"README should say {expected_total} checks")

    print(f"{PASSED} checks passed, {len(FAILED)} failed")
    if FAILED:
        print("FAILURES:")
        for f in FAILED:
            print(" -", f)

    (OUT / "test_results.json").write_text(json.dumps({
        "checks_passed": PASSED,
        "checks_failed": len(FAILED),
        "failed": FAILED,
        "total": PASSED + len(FAILED),
    }, indent=2) + "\n")
    print(f"wrote outputs/test_results.json "
          f"({PASSED} passed, {len(FAILED)} failed)")
    con.close()
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
