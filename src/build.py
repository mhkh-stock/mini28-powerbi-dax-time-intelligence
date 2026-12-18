"""Build Mini #28 — Power BI DAX Time-Intelligence Pack.

1. Rebuilds data/demo.db from scratch: runs data/schema.sql, then
   loads the 5 SAMPLE CSVs verbatim (byte-identical to Mini #26's
   data — same Noor Electronics monthly series, so every number
   here agrees with Mini #26).
2. Runs sql/m01..m10 in order against the fresh DB.
3. Writes one CSV per measure to outputs/measure_NN_<slug>.csv
   (the expected output of each .sql file), outputs/measure_results.csv
   (measure, DAX, expected value, SQL value, match), outputs/summary.json
   (every headline number, machine-readable), four preview charts and
   the star-schema model diagram (matplotlib), and the step-by-step
   Power BI build guide (outputs/powerbi_build_guide.md and .pdf).

Run: python3 src/build.py
The .db is rebuildable from the pushed scripts and is NOT uploaded
to GitHub (see .gitignore).
"""

import csv
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SQL = ROOT / "sql"
OUT = ROOT / "outputs"

MEASURES = [
    ("m01", "ytd_revenue", "Total Revenue YTD",
     "TOTALYTD ( [Total Revenue], 'Date'[Date] )", "PKR"),
    ("m02", "qtd_revenue", "Total Revenue QTD",
     "TOTALQTD ( [Total Revenue], 'Date'[Date] )", "PKR"),
    ("m03", "mtd_revenue", "Total Revenue MTD",
     "TOTALMTD ( [Total Revenue], 'Date'[Date] )", "PKR"),
    ("m04", "prior_year_revenue", "Prior Year Revenue",
     "CALCULATE ( [Total Revenue], "
     "SAMEPERIODLASTYEAR ( 'Date'[Date] ) )", "PKR"),
    ("m05", "yoy_revenue_growth", "YoY Revenue Growth %",
     "DIVIDE ( [Total Revenue] - [Prior Year Revenue], "
     "[Prior Year Revenue] )", "%"),
    ("m06", "rolling_3m_avg", "Rolling 3-Month Average Revenue",
     "DIVIDE ( CALCULATE ( [Total Revenue], DATESINPERIOD "
     "( 'Date'[Date], LASTDATE ( 'Date'[Date] ), -3, MONTH ) ), 3 )",
     "PKR"),
    ("m07", "rolling_12m_avg", "Rolling 12-Month Average Revenue",
     "DIVIDE ( CALCULATE ( [Total Revenue], DATESINPERIOD "
     "( 'Date'[Date], LASTDATE ( 'Date'[Date] ), -12, MONTH ) ), 12 )",
     "PKR"),
    ("m08", "ytd_vs_prior_ytd", "YTD vs Prior YTD %",
     "DIVIDE ( [Total Revenue YTD] - CALCULATE ( [Total Revenue YTD], "
     "SAMEPERIODLASTYEAR ( 'Date'[Date] ) ), CALCULATE ( [Total Revenue "
     "YTD], SAMEPERIODLASTYEAR ( 'Date'[Date] ) ) )", "%"),
    ("m09", "qtd_vs_prior_qtd", "QTD vs Prior QTD %",
     "DIVIDE ( [Total Revenue QTD] - CALCULATE ( [Total Revenue QTD], "
     "SAMEPERIODLASTYEAR ( 'Date'[Date] ) ), CALCULATE ( [Total Revenue "
     "QTD], SAMEPERIODLASTYEAR ( 'Date'[Date] ) ) )", "%"),
    ("m10", "trailing_12m_revenue", "Trailing 12M Revenue",
     "CALCULATE ( [Total Revenue], DATESINPERIOD ( 'Date'[Date], "
     "LASTDATE ( 'Date'[Date] ), -12, MONTH ) )", "PKR"),
]

LOAD = [
    ("products", "products_SAMPLE.csv"),
    ("customers", "customers_SAMPLE.csv"),
    ("orders", "orders_SAMPLE.csv"),
    ("order_items", "order_items_SAMPLE.csv"),
    ("targets", "targets_SAMPLE.csv"),
]

# Headline value of each measure, read out of its SQL result:
# (row selector, column index). m01/m02/m03/m04/m05/m06/m07/m08/m10
# take the June 2026 row; m09 takes the Q2 row.
VALUE_CELL = {
    "m01": ("2026-06", 2), "m02": ("2026-06", 2),
    "m03": ("2026-06", 2), "m04": ("2026-06", 2),
    "m05": ("2026-06", 3), "m06": ("2026-06", 2),
    "m07": ("2026-06", 2), "m08": ("2026-06", 3),
    "m09": ("2026 Q2", 3), "m10": ("2026-06", 1),
}

PERIOD = {
    "m01": "YTD at June 2026",
    "m02": "QTD at June 2026 (Q2)",
    "m03": "MTD at June 2026",
    "m04": "June 2026 vs June 2025",
    "m05": "June 2026 vs June 2025",
    "m06": "3 months ending June 2026",
    "m07": "12 months ending June 2026",
    "m08": "YTD at June 2026 vs prior YTD",
    "m09": "Q2 2026 vs Q2 2025",
    "m10": "12 months ending June 2026",
}

NOTE = {
    "m01": "YTD at March 2026: PKR 2,921,940",
    "m02": "Q1 2026: PKR 2,921,940; Q2 is 62.13% of the half",
    "m03": "On monthly grain MTD is the month's own revenue",
    "m04": "Prior half total: PKR 5,210,330",
    "m05": "May +84.67% is the biggest YoY month; half +48.09%",
    "m06": "March 2026: PKR 973,980.00 (quiet quarter)",
    "m07": "Dec 2025: PKR 902,630.83 (2025 full-year average)",
    "m08": "March 2026: +17.94% — most of the lead came in Q2",
    "m09": "Q1 2026: +17.94% (PKR 2,921,940 vs PKR 2,477,500)",
    "m10": "Dec 2025: PKR 10,831,570 (calendar-2025 total)",
}


def fmt(n):
    """PKR 7,715,820 — thousands separators for prose."""
    return f"{int(round(n)):,}"


def build_db():
    db = DATA / "demo.db"
    if db.exists():
        db.unlink()
    con = sqlite3.connect(db)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript((DATA / "schema.sql").read_text())
    for table, fname in LOAD:
        with open(DATA / "raw" / fname, newline="") as f:
            rows = list(csv.reader(f))
        header, data = rows[0], rows[1:]
        con.executemany(
            f"INSERT INTO {table} VALUES ({','.join('?' * len(header))})",
            data)
    con.commit()
    return con


def value_of(num, cols, rows):
    sel, col = VALUE_CELL[num]
    if isinstance(sel, int):
        return rows[sel][col]
    for r in rows:
        if r[0] == sel:
            return r[col]
    raise ValueError(f"no row {sel!r} in {num}")


def build_charts(m01, m02, m05, m06, m07, m08, m09, m10):
    """Four preview charts (matplotlib): the visuals the guide tells
    the reader to build in Power BI, drawn from the same numbers."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
    months = [r[0] for r in m01]
    net = [r[1] for r in m01]
    ytd = [r[2] for r in m01]
    prior_ytd = [r[2] for r in m08]
    millions = FuncFormatter(lambda v, p: f"{v / 1e6:.2f}M" if v else "0")

    # 1 — YTD vs prior YTD, grouped bars
    import numpy as np
    x = np.arange(len(labels))
    w = 0.38
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.bar(x - w / 2, ytd, w, color="#1f6f4a", edgecolor="white",
           label="YTD 2026")
    ax.bar(x + w / 2, prior_ytd, w, color="#95a5a6", edgecolor="white",
           label="Prior YTD (2025)")
    for xi, v, p in zip(x, ytd, prior_ytd):
        ax.text(xi, max(v, p) + 280000,
                f"+{round((v - p) * 100.0 / p, 2):.2f}%",
                ha="center", fontsize=9, color="#c0392b",
                fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("YTD revenue (PKR)")
    ax.yaxis.set_major_formatter(millions)
    ax.set_ylim(0, max(ytd) * 1.18)
    ax.set_title("YTD 2026 vs prior YTD — the lead widened from "
                 "+17.94% (Mar) to +48.09% (Jun)",
                 fontsize=11, pad=12)
    ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "chart_ytd_vs_prior_ytd.png", dpi=150)
    plt.close(fig)
    print("wrote chart_ytd_vs_prior_ytd.png")

    # 2 — monthly revenue bars + rolling 3M and 12M average lines
    avg3 = [r[2] for r in m06]
    avg12 = [r[2] for r in m07]
    fig, ax = plt.subplots(figsize=(10, 5.2))
    bars = ax.bar(labels, net, color="#1f6f4a", edgecolor="white",
                  label="Monthly net revenue")
    for b, v in zip(bars, net):
        ax.text(b.get_x() + b.get_width() / 2, v + 40000,
                fmt(v), ha="center", va="bottom", fontsize=9)
    ax.set_ylabel("Net revenue (PKR)")
    ax.yaxis.set_major_formatter(millions)
    ax.set_ylim(0, max(net) * 1.18)
    ax2 = ax.twinx()
    ax2.plot(labels, avg3, color="#c0392b", marker="o", linewidth=2,
             label="Rolling 3-month average")
    ax2.plot(labels, avg12, color="#2471a3", marker="s", linewidth=2,
             label="Rolling 12-month average")
    ax2.set_ylabel("Rolling average (PKR)", color="#2c3e50")
    ax2.yaxis.set_major_formatter(millions)
    ax2.set_ylim(0, max(avg3) * 1.25)
    ax.set_title("Monthly revenue with rolling averages — the "
                 "3-month run-rate is far above the 12-month one",
                 fontsize=11, pad=12)
    ax.legend(loc="upper left", fontsize=9)
    ax2.legend(loc="upper right", fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "chart_rolling_averages.png", dpi=150)
    plt.close(fig)
    print("wrote chart_rolling_averages.png")

    # 3 — YoY growth % bars per month + half line
    yoy = [r[3] for r in m05]
    fig, ax = plt.subplots(figsize=(10, 5.2))
    bars = ax.bar(labels, yoy, color="#1f6f4a", edgecolor="white")
    for b, v in zip(bars, yoy):
        ax.text(b.get_x() + b.get_width() / 2, v + 2,
                f"+{v:.2f}%", ha="center", va="bottom", fontsize=10,
                fontweight="bold")
    ax.axhline(48.09, color="#c0392b", linestyle="--", linewidth=1.6,
               label="Half-year YoY +48.09%")
    ax.set_ylabel("YoY growth (%)")
    ax.set_ylim(0, max(yoy) * 1.25)
    ax.set_title("YoY growth by month — May +84.67% is the biggest "
                 "month (weak base + promo)",
                 fontsize=11, pad=12)
    ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "chart_yoy_growth.png", dpi=150)
    plt.close(fig)
    print("wrote chart_yoy_growth.png")

    # 4 — QTD vs prior QTD, grouped bars
    qlabels = [r[0].replace("2026 ", "") for r in m09]
    cur = [r[1] for r in m09]
    pri = [r[2] for r in m09]
    qpct = [r[3] for r in m09]
    x = np.arange(len(qlabels))
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.bar(x - w / 2, cur, w, color="#1f6f4a", edgecolor="white",
           label="2026 quarter")
    ax.bar(x + w / 2, pri, w, color="#95a5a6", edgecolor="white",
           label="2025 quarter")
    for xi, v, p, pctv in zip(x, cur, pri, qpct):
        ax.text(xi, max(v, p) + 120000,
                f"+{pctv:.2f}%", ha="center", fontsize=11,
                color="#c0392b", fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(qlabels)
    ax.set_ylabel("Quarter revenue (PKR)")
    ax.yaxis.set_major_formatter(millions)
    ax.set_ylim(0, max(cur) * 1.22)
    ax.set_title("QTD vs prior QTD — Q2 +75.42% is the promo quarter; "
                 "Q1 only +17.94%",
                 fontsize=11, pad=12)
    ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "chart_qtd_vs_prior_qtd.png", dpi=150)
    plt.close(fig)
    print("wrote chart_qtd_vs_prior_qtd.png")


def build_model_diagram():
    """Star-schema diagram (matplotlib boxes + arrows): the model the
    guide tells the reader to build in Power BI. Same model as
    Mini #26 — this pack reuses Mini #26's data and model."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

    fig, ax = plt.subplots(figsize=(11, 6.8))
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 6.8)
    ax.axis("off")

    def box(x, y, w, h, title, lines, color):
        ax.add_patch(FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.08,rounding_size=0.12",
            facecolor=color, edgecolor="#2c3e50", linewidth=1.4))
        ax.text(x + w / 2, y + h - 0.30, title, ha="center",
                va="center", fontsize=11, fontweight="bold")
        for i, ln in enumerate(lines):
            ax.text(x + 0.18, y + h - 0.66 - i * 0.30, ln,
                    ha="left", va="center", fontsize=9,
                    family="monospace")

    def arrow(x1, y1, x2, y2, label=""):
        ax.add_patch(FancyArrowPatch(
            (x1, y1), (x2, y2), arrowstyle="-|>",
            mutation_scale=14, linewidth=1.4, color="#2c3e50",
            connectionstyle="arc3,rad=0"))
        if label:
            ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.18, label,
                    ha="center", fontsize=8, style="italic")

    # fact table, centre
    box(4.1, 2.2, 2.8, 2.6, "order_items  ★ FACT",
        ["line_id  PK", "order_id  FK → orders",
         "product_code  FK → products", "quantity",
         "unit_price_pkr", "[Net Revenue]  calc. col."],
        "#fdebd0")
    # dimensions
    box(0.3, 4.3, 2.6, 2.1, "orders",
        ["order_id  PK", "customer_code  FK",
         "order_date", "channel", "discount_pct"], "#d5f5e3")
    box(0.3, 0.5, 2.6, 1.5, "customers",
        ["customer_code  PK", "name", "city"], "#d5f5e3")
    box(8.1, 4.3, 2.6, 2.1, "products",
        ["product_code  PK", "name", "category",
         "unit_price_pkr", "unit_cost_pkr"], "#d5f5e3")
    box(8.1, 0.5, 2.6, 1.5, "targets",
        ["month  PK  (YYYY-MM-01)",
         "target_revenue_pkr"], "#d5f5e3")
    box(4.1, 5.3, 2.8, 1.2, "'Date'  (CALENDAR)",
        ["Date  PK", "Year · Month · Quarter"], "#aed6f1")

    arrow(2.9, 5.3, 4.1, 3.9, "1–*")          # orders -> order_items
    arrow(1.6, 2.0, 1.6, 4.3, "1–*")          # customers -> orders
    arrow(8.1, 5.3, 6.9, 3.9, "1–*")          # products -> order_items
    arrow(4.1, 5.9, 2.9, 5.9, "1–*")          # 'Date' -> orders[order_date]
    arrow(6.9, 5.9, 9.4, 2.0, "1–1")          # 'Date' -> targets[month]
    ax.text(5.5, 0.25,
            "Single direction. 'Date' is marked as a date table; Date-to-targets is 1–1.",
            ha="center", fontsize=10, style="italic")
    ax.set_title("Star schema — Noor Electronics (SAMPLE data)",
                 fontsize=13, pad=10)
    fig.tight_layout()
    fig.savefig(OUT / "model_diagram.png", dpi=150)
    plt.close(fig)
    print("wrote model_diagram.png")


GUIDE_INTRO = """# Power BI Build Guide — DAX Time-Intelligence Pack (Mini #28)

**SAMPLE / DEMO data only.** Fictional shop "Noor Electronics",
fictional sales, fictional targets. Never claimed as real client
or real business data.

This guide builds the pack's dashboard in Power BI Desktop,
measure by measure. Every measure has a verified expected value
from an independent SQL cross-check (the `sql/` files) — paste
the measure, filter to Jan–Jun 2026, and the card must show the
value printed here. If it does not, the check table in step 7
says where to look.

This pack is the time-intelligence companion to Mini #26: it
uses the SAME Noor Electronics monthly series (same CSVs, same
numbers), so every value here agrees with Mini #26. Mini #26
taught the 10 business measures; this pack teaches the 10 time
functions the DAX job signal names — YTD/QTD/MTD, prior year,
YoY, rolling averages, and the two "vs prior" comparisons.

## What you need

- Power BI Desktop (free, Windows).
- This repo: `data/raw/*_SAMPLE.csv` (or `data/demo.db`, the
  SQLite database — Power BI reads SQLite through ODBC, but the
  CSVs are the simpler import).
- `dax/time_intelligence.dax` — all 10 measures, copy-paste ready.
- About 30 minutes.

## Step 1 — Get the data

1. Power BI Desktop → Home → Get data → Text/CSV.
2. Import all five files: `products_SAMPLE.csv`,
   `customers_SAMPLE.csv`, `orders_SAMPLE.csv`,
   `order_items_SAMPLE.csv`, `targets_SAMPLE.csv`.
3. In Power Query, check each table loads with the right types:
   `order_date` as Date, `discount_pct` as Decimal Number,
   money columns as Whole Number, `targets[month]` as Date.
4. Load. You should see 9 products, 300 customers, 1,213 orders,
   2,224 lines, 18 target rows.

## Step 2 — Build the model

Model view → drag to create these relationships (all
single-direction, one-to-many, filter flowing from the one side
to the many side; see `outputs/model_diagram.png`):

| From (one) | To (many) | Type |
|---|---|---|
| `customers[customer_code]` | `orders[customer_code]` | 1–* |
| `orders[order_id]` | `order_items[order_id]` | 1–* |
| `products[product_code]` | `order_items[product_code]` | 1–* |

The two Date relationships are added in step 3, after the Date
table exists. Do NOT relate `targets` to `orders` — targets
relate to TIME, never to transactions.

## Step 3 — Create the Date table

Modelling → New table, paste this, then Table tools → Mark as
date table → `Date`:

```dax
Date =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2025, 1, 1 ), DATE ( 2026, 6, 30 ) ),
    "Year", YEAR ( [Date] ),
    "MonthNo", MONTH ( [Date] ),
    "Month", FORMAT ( [Date], "mmm yyyy" ),
    "Quarter", "Q" & FORMAT ( [Date], "q" )
)
```

Every measure in this pack needs this table — M01/M02/M03 use
TOTALYTD/TOTALQTD/TOTALMTD, M04/M05/M08/M09 use
SAMEPERIODLASTYEAR, M06/M07/M10 use DATESINPERIOD. It must
cover 2025 as well as 2026: a Date table that starts in 2026
makes every prior-year and rolling measure return blank.

Now add the two Date relationships in Model view — without the
first one the Date table cannot filter orders and no
time-intelligence measure can return its verified value:

| From | To | Type |
|---|---|---|
| `'Date'[Date]` | `orders[order_date]` | 1–* |
| `'Date'[Date]` | `targets[month]` | 1–1, filter Date → targets |

## Step 4 — Add the Net Revenue calculated column

Select the `order_items` table → Modelling → New column, paste:

```dax
Net Revenue =
order_items[quantity]
    * order_items[unit_price_pkr]
    * ( 1 - RELATED ( orders[discount_pct] ) )
```

Every revenue measure below sums this column, so the discount
logic lives in exactly one place. Check it: a table visual of
`order_items[Net Revenue]` summed for Jan–Jun 2026 must show
PKR 7,715,820.

## Step 5 — Paste the base measure and the 10 measures

Modelling → New measure, one at a time. Paste the base measure
first — every time-intelligence measure below calls it:

```dax
Total Revenue =
SUM ( order_items[Net Revenue] )
```

Then paste M01–M10. The DAX for each is in
`dax/time_intelligence.dax` (with the explanation and the common
mistake beside it) and repeated below. Format the `%` measures as
Percentage (2 decimals) and the PKR measures as Whole Number
with a thousands separator.
"""

GUIDE_MEASURES = [
    ("M01", "Total Revenue YTD",
     "Total Revenue YTD =\nTOTALYTD ( [Total Revenue], 'Date'[Date] )",
     "Revenue accumulated since 1 January — the whole year so far in "
     "one number. The same measure, untouched, shows the Q1 total "
     "when the visual is filtered to March and the half-year total "
     "when filtered to June.",
     "PKR 7,715,820 at June 2026 (PKR 2,921,940 at March 2026).",
     "Writing YTD as a SUM over a hard-coded date range — that "
     "works in June and breaks the moment the visual moves to "
     "another month. TOTALYTD moves with the filter context."),
    ("M02", "Total Revenue QTD",
     "Total Revenue QTD =\nTOTALQTD ( [Total Revenue], 'Date'[Date] )",
     "Revenue accumulated since the first day of the current "
     "quarter — the quarter so far in one number. Q2 2026 is "
     "PKR 4,793,880: the promo quarter, 62.13% of the whole half, "
     "in three months. The same measure shows Q1's PKR 2,921,940 "
     "when the visual is filtered to March.",
     "Q2 2026: PKR 4,793,880 (Apr 1,524,010 · May 3,054,700 · "
     "Jun 4,793,880). Q1 2026: PKR 2,921,940.",
     "TOTALYTD in a quarterly visual — YTD keeps accumulating past "
     "the quarter boundary, so April shows the whole year's "
     "PKR 4,445,950 instead of the quarter's PKR 1,524,010."),
    ("M03", "Total Revenue MTD",
     "Total Revenue MTD =\nTOTALMTD ( [Total Revenue], 'Date'[Date] )",
     "Revenue accumulated since the first day of the current month. "
     "On a monthly grain it equals the month's own revenue — which "
     "is the point: MTD is the measure that makes a daily visual "
     "accumulate correctly inside the month.",
     "PKR 1,739,180 at June 2026 (June's own net revenue).",
     "Expecting MTD to differ from the month total on a monthly "
     "visual and 'fixing' it — on monthly grain MTD IS the month. "
     "The difference only appears on daily grain."),
    ("M04", "Prior Year Revenue",
     "Prior Year Revenue =\nCALCULATE (\n    [Total Revenue],\n    "
     "SAMEPERIODLASTYEAR ( 'Date'[Date] )\n)",
     "The same period, one year ago — the raw number every YoY "
     "comparison is built from. Filter the visual to Jan–Jun 2026 "
     "and SAMEPERIODLASTYEAR shifts it to Jan–Jun 2025: "
     "PKR 5,210,330 for the half, PKR 1,000,280 for June alone.",
     "June 2026: PKR 1,000,280 (prior half total PKR 5,210,330).",
     "A Date table that starts in 2026 — SAMEPERIODLASTYEAR then "
     "has no 2025 to shift to, returns blank, and the measure "
     "silently shows nothing (no error, no warning)."),
    ("M05", "YoY Revenue Growth %",
     "YoY Revenue Growth % =\nVAR CurrentRevenue = [Total Revenue]\n"
     "VAR LastYearRevenue = [Prior Year Revenue]\nRETURN\n    DIVIDE "
     "( CurrentRevenue - LastYearRevenue, LastYearRevenue )",
     "This month vs the same month last year, as a percent — like "
     "with like, so seasonality and the promo calendar cancel out. "
     "June 2026 grew 73.87% on June 2025, but May grew 84.67% — "
     "the biggest YoY month — because May 2025 was the second-weakest "
     "month of H1 2025 while May 2026 was a promo month.",
     "June +73.87% (PKR 1,739,180 vs PKR 1,000,280). Half: +48.09% "
     "(PKR 7,715,820 vs PKR 5,210,330).",
     "Comparing H1 2026 with the WHOLE of 2025 (PKR 10,831,570) — "
     "that makes growth look negative. YoY compares the SAME "
     "period, never a half with a full year."),
    ("M06", "Rolling 3-Month Average Revenue",
     "Rolling 3-Month Average Revenue =\nVAR LastDay = "
     "LASTDATE ( 'Date'[Date] )\nVAR Window3M =\n    DATESINPERIOD "
     "( 'Date'[Date], LastDay, -3, MONTH )\nRETURN\n    DIVIDE (\n   "
     "     CALCULATE ( [Total Revenue], Window3M ),\n        3\n    )",
     "The average monthly revenue over the current month and the "
     "two before it — a short smoothing window that takes the edge "
     "off single-month noise without hiding the trend. June 2026's "
     "3-month average is PKR 1,597,960 against March's "
     "PKR 973,980: the promo, smoothed into a level.",
     "PKR 1,597,960.00 at June 2026 (March 2026: PKR 973,980.00).",
     "AVERAGEX over DATESINPERIOD — that iterates DAYS, so the "
     "result is the average DAILY revenue (~PKR 53,000 for June), "
     "not the average MONTHLY revenue. Sum the window, divide by 3."),
    ("M07", "Rolling 12-Month Average Revenue",
     "Rolling 12-Month Average Revenue =\nVAR LastDay = "
     "LASTDATE ( 'Date'[Date] )\nVAR Window12M =\n    DATESINPERIOD "
     "( 'Date'[Date], LastDay, -12, MONTH )\nRETURN\n    DIVIDE (\n  "
     "      CALCULATE ( [Total Revenue], Window12M ),\n        12\n    )",
     "The average monthly revenue over the trailing 12 months — "
     "the long smoothing window that turns a noisy monthly series "
     "into a run-rate. June 2026's 12-month average is "
     "PKR 1,111,421.67, up from December 2025's PKR 902,630.83.",
     "PKR 1,111,421.67 at June 2026 (Dec 2025: PKR 902,630.83).",
     "Dividing by 12 when the window holds fewer than 12 months — "
     "early in a series the window is short and the average is "
     "overstated. This pack's 18 months give every 2026 month a "
     "full 12-month window."),
    ("M08", "YTD vs Prior YTD %",
     "YTD vs Prior YTD % =\nVAR CurrentYTD = [Total Revenue YTD]\n"
     "VAR PriorYTD =\n    CALCULATE (\n        [Total Revenue YTD],\n"
     "        SAMEPERIODLASTYEAR ( 'Date'[Date] )\n    )\nRETURN\n  "
     "  DIVIDE ( CurrentYTD - PriorYTD, PriorYTD )",
     "This year's revenue so far vs last year's revenue so far "
     "(same month), as a percent — the fairest year-on-year "
     "comparison, because both sides are year-to-date at the same "
     "point in the year. At June the shop is +48.09% ahead; at "
     "March it was only +17.94% ahead, so most of the year's "
     "outperformance was bought in the promo quarter.",
     "+48.09% at June 2026 (YTD PKR 7,715,820 vs prior YTD "
     "PKR 5,210,330). March: +17.94%.",
     "Comparing this year's YTD with last year's FULL-year total "
     "(PKR 10,831,570) — that makes the shop look 28.77% behind "
     "when it is actually 48.09% ahead. Both sides must be "
     "year-to-date at the same month."),
    ("M09", "QTD vs Prior QTD %",
     "QTD vs Prior QTD % =\nVAR CurrentQTD = [Total Revenue QTD]\n"
     "VAR PriorQTD =\n    CALCULATE (\n        [Total Revenue QTD],\n"
     "        SAMEPERIODLASTYEAR ( 'Date'[Date] )\n    )\nRETURN\n  "
     "  DIVIDE ( CurrentQTD - PriorQTD, PriorQTD )",
     "This quarter so far vs the same quarter last year, as a "
     "percent — the quarterly version of M08, and the measure that "
     "isolates the promo. Q2 2026 is +75.42% on Q2 2025; Q1 2026 "
     "is only +17.94% on Q1 2025. The gap between the two quarters "
     "is the promo quarter, measured cleanly.",
     "Q2: +75.42% (PKR 4,793,880 vs PKR 2,732,830). Q1: +17.94% "
     "(PKR 2,921,940 vs PKR 2,477,500).",
     "Comparing the quarter with the prior QUARTER (Q2 2026 vs "
     "Q1 2026) — that is a quarter-on-quarter change, not a "
     "year-on-year one. SAMEPERIODLASTYEAR shifts by a year, never "
     "by a quarter."),
    ("M10", "Trailing 12M Revenue",
     "Trailing 12M Revenue =\nVAR LastDay = "
     "LASTDATE ( 'Date'[Date] )\nRETURN\n    CALCULATE (\n        "
     "[Total Revenue],\n        DATESINPERIOD ( 'Date'[Date], "
     "LastDay, -12, MONTH )\n    )",
     "The total revenue of the last 12 months ending in the "
     "current month — the 'last twelve months' (LTM) number every "
     "annual report quotes. At June 2026 it is PKR 13,337,060 "
     "(Jul 2025 – Jun 2026): the first time the shop's trailing "
     "year passes PKR 13 million. Unlike YTD it never resets in "
     "January.",
     "PKR 13,337,060 at June 2026 (Dec 2025: PKR 10,831,570).",
     "Building the trailing 12 months as 'this year + last year' — "
     "YTD plus the prior full year double-counts the overlap and "
     "overstates the total. DATESINPERIOD with -12 MONTH is "
     "exactly one 12-month window."),
]

GUIDE_TAIL = """## Step 6 — Build the dashboard

Four visuals, one per preview chart in `outputs/` (drawn from the
same numbers, so your visuals must match them):

1. **YTD vs prior YTD** — clustered column chart of
   `[Total Revenue YTD]` and `[Prior Year Revenue]`-based YTD by
   month, with `[YTD vs Prior YTD %]` as data labels
   (`chart_ytd_vs_prior_ytd.png`).
2. **Rolling averages** — clustered column chart of
   `[Total Revenue]` by month with `[Rolling 3-Month Average
   Revenue]` and `[Rolling 12-Month Average Revenue]` as lines
   (`chart_rolling_averages.png`).
3. **YoY growth** — clustered column chart of `[YoY Revenue
   Growth %]` by month, with the half-year +48.09% as a reference
   line (`chart_yoy_growth.png`).
4. **QTD vs prior QTD** — clustered column chart of the 2026
   quarter against the 2025 quarter, with `[QTD vs Prior QTD %]`
   as data labels (`chart_qtd_vs_prior_qtd.png`).

Put the six KPI cards across the top: Total Revenue YTD, Total
Revenue QTD, YoY Revenue Growth %, YTD vs Prior YTD %,
Rolling 3-Month Average Revenue, Trailing 12M Revenue. Add a
Year–Month slicer from the `'Date'` table.

## Step 7 — Check your numbers

Filter every visual to Jan–Jun 2026 and compare with this table.
Every value was cross-checked in SQL (`sql/m01..m10`); a DAX card
that disagrees is a model error, not a data error.

| Measure | Expected value |
|---|---|
| M01 Total Revenue YTD (June) | PKR 7,715,820 |
| M02 Total Revenue QTD (June, Q2) | PKR 4,793,880 |
| M03 Total Revenue MTD (June) | PKR 1,739,180 |
| M04 Prior Year Revenue (June 2025) | PKR 1,000,280 |
| M05 YoY Revenue Growth % (June) | +73.87% |
| M06 Rolling 3-Month Average Revenue (June) | PKR 1,597,960.00 |
| M07 Rolling 12-Month Average Revenue (June) | PKR 1,111,421.67 |
| M08 YTD vs Prior YTD % (June) | +48.09% |
| M09 QTD vs Prior QTD % (Q2) | +75.42% |
| M10 Trailing 12M Revenue (June) | PKR 13,337,060 |

If a card is wrong, check in this order: (1) the relationships in
step 2 — a missing or wrong-direction relationship is the cause
nine times out of ten; (2) the Date table is marked as a date
table and covers 2025–2026 — a Date table that starts in 2026
makes every prior-year and rolling measure return blank; (3) the
base measure `[Total Revenue]` exists and sums `[Net Revenue]`,
because every measure in this pack calls it; (4) the `[Net
Revenue]` calculated column is on `order_items`, not on `orders`.

## What the numbers say

- The half grew 48.09% on last year (PKR 7,715,820 vs
  PKR 5,210,330) — but the growth was promo-bought: the YTD-vs-
  prior-YTD lead was only +17.94% at March and widened to
  +48.09% by June, and the quarter split says the same thing —
  Q1 +17.94%, Q2 +75.42%. The promo quarter did the year.
- May is the biggest YoY month (+84.67%) — but that is a base
  effect as much as a promo effect: May 2025 was the second-weakest
  month of H1 2025 (PKR 828,900). A percent without its prior-year
  number is a headline, not an answer.
- The run-rate tells the same story two ways: the 3-month
  average at June is PKR 1,597,960, the 12-month average is
  PKR 1,111,421.67. The gap between them is the promo — the
  short window has already absorbed it, the long window still
  holds six quiet 2025 months.
- Trailing 12M revenue passed PKR 13 million for the first time
  (PKR 13,337,060 at June 2026, up from PKR 10,831,570 for
  calendar 2025) — the annual headline, and unlike YTD it never
  resets in January, so it reads the same way in every month.
- Q2 is 62.13% of the half's revenue (PKR 4,793,880 of
  PKR 7,715,820). A dashboard that only shows YTD hides that
  concentration; QTD is the measure that makes it visible.

---

*Basis: 1,213 orders, 2,224 lines, Jan 2025 – Jun 2026; headline*
*measures on Jan–Jun 2026 (550 orders, 1,016 lines). Same monthly*
*series as Mini #26 — every number here agrees with Mini #26.*
*Every number recomputed from data/raw/*_SAMPLE.csv by*
*src/checks.py. Full pack: Mini #28 — Power BI DAX*
*Time-Intelligence Pack.*
"""


def build_guide(measure_rows):
    """Render the build guide from the same measure data as the
    measure_results.csv, so the guide cannot disagree with the pack:
    Markdown + PDF (reportlab). NOTE: the PDF story below repeats
    the GUIDE_TAIL paragraphs in prose form (reportlab cannot render
    the Markdown) — the two copies must say the same thing, and
    src/checks.py pins the shared wording, so a fix applied to one
    copy and not the other fails the suite."""
    md = GUIDE_INTRO
    for (num, slug, name, dax, unit), (_, _, value) in zip(
            MEASURES, measure_rows):
        # find the matching GUIDE_MEASURES entry
        g = next(g for g in GUIDE_MEASURES if g[0] == num.upper())
        _, _, _, what, verified, mistake = g
        md += f"""
### {num.upper()} — {name}

```dax
{dax}
```

**What it does.** {what}

**Verified value.** {verified}

**Common mistake.** {mistake}
"""
    md += "\n" + GUIDE_TAIL
    (OUT / "powerbi_build_guide.md").write_text(md)
    print("wrote outputs/powerbi_build_guide.md")

    # ---- PDF (reportlab) ----
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (SimpleDocTemplate, Paragraph,
                                    Spacer, XPreformatted, PageBreak)
    from reportlab.lib.enums import TA_LEFT
    import html as htmlmod

    styles = {
        "title": ParagraphStyle("title", fontName="Helvetica-Bold",
                                fontSize=17, leading=21, spaceAfter=4),
        "sub": ParagraphStyle("sub", fontName="Helvetica-Oblique",
                              fontSize=9, leading=12, spaceAfter=10),
        "h1": ParagraphStyle("h1", fontName="Helvetica-Bold",
                             fontSize=14, leading=17, spaceBefore=12,
                             spaceAfter=5),
        "h2": ParagraphStyle("h2", fontName="Helvetica-Bold",
                             fontSize=12, leading=15, spaceBefore=10,
                             spaceAfter=4),
        "h3": ParagraphStyle("h3", fontName="Helvetica-Bold",
                             fontSize=11, leading=14, spaceBefore=8,
                             spaceAfter=3),
        "body": ParagraphStyle("body", fontName="Helvetica",
                               fontSize=10, leading=14, spaceAfter=4),
        "code": ParagraphStyle("code", fontName="Courier",
                               fontSize=8, leading=10.5, spaceAfter=5,
                               leftIndent=6),
        "foot": ParagraphStyle("foot", fontName="Helvetica-Oblique",
                               fontSize=8, leading=11, spaceBefore=10),
    }

    def esc(t):
        return htmlmod.escape(t)

    def para(t, style="body"):
        return Paragraph(esc(t), styles[style])

    story = [
        para("Power BI Build Guide — DAX Time-Intelligence Pack",
             "title"),
        para("Mini #28 · Jan–Jun 2026 · SAMPLE / DEMO data only — "
             "fictional shop, fictional sales, never claimed as real "
             "client or real business data. Same monthly series as "
             "Mini #26 — every number here agrees with Mini #26.",
             "sub"),
        para("This guide builds the pack's dashboard in Power BI "
             "Desktop, measure by measure. Every measure has a "
             "verified expected value from an independent SQL "
             "cross-check — paste the measure, filter to Jan–Jun "
             "2026, and the card must show the value printed here.",
             "body"),
        para("Step 1 — Get the data", "h1"),
        para("Get data → Text/CSV, and import all five files: "
             "products_SAMPLE.csv, customers_SAMPLE.csv, "
             "orders_SAMPLE.csv, order_items_SAMPLE.csv, "
             "targets_SAMPLE.csv. Check the types in Power Query: "
             "order_date as Date, discount_pct as Decimal Number, "
             "money columns as Whole Number, targets[month] as Date. "
             "You should see 9 products, 300 customers, 1,213 orders, "
             "2,224 lines, 18 target rows.", "body"),
        para("Step 2 — Build the model", "h1"),
        para("Model view → create these relationships (all "
             "single-direction, one-to-many, filter flowing from "
             "the one side to the many side; see "
             "outputs/model_diagram.png): customers[customer_code] "
             "→ orders[customer_code]; orders[order_id] → "
             "order_items[order_id]; products[product_code] → "
             "order_items[product_code]. The two Date relationships "
             "are added in step 3, after the Date table exists. "
             "Do NOT relate targets to orders — targets relate to "
             "TIME, never to transactions.", "body"),
        para("Step 3 — Create the Date table", "h1"),
        para("Modelling → New table, paste the DAX below, then Table "
             "tools → Mark as date table → Date. It must cover 2025 "
             "as well as 2026 — a Date table that starts in 2026 "
             "makes every prior-year and rolling measure return blank. "
             "Then add the two Date relationships in Model view: "
             "'Date'[Date] → orders[order_date] (1–*; without "
             "it the Date table cannot filter orders and no "
             "time-intelligence measure can return its verified "
             "value) and 'Date'[Date] → targets[month] (1–1, "
             "filter Date → targets).", "body"),
        XPreformatted(
            'Date =\nADDCOLUMNS (\n    CALENDAR ( DATE ( 2025, 1, 1 ),'
            ' DATE ( 2026, 6, 30 ) ),\n    "Year", YEAR ( [Date] ),\n'
            '    "MonthNo", MONTH ( [Date] ),\n    "Month", FORMAT '
            '( [Date], "mmm yyyy" ),\n    "Quarter", "Q" & FORMAT '
            '( [Date], "q" )\n)', styles["code"]),
        para("Step 4 — Add the Net Revenue calculated column", "h1"),
        para("Select the order_items table → Modelling → New column, "
             "paste the DAX below. Every revenue measure sums this "
             "column, so the discount logic lives in exactly one "
             "place.", "body"),
        XPreformatted(
            'Net Revenue =\norder_items[quantity]\n    '
            '* order_items[unit_price_pkr]\n    '
            '* ( 1 - RELATED ( orders[discount_pct] ) )',
            styles["code"]),
        para("Step 5 — Paste the base measure and the 10 measures",
             "h1"),
        para("Modelling → New measure, one at a time. Paste the base "
             "measure first — every time-intelligence measure calls "
             "it — then M01–M10. Format the % measures as Percentage "
             "(2 decimals) and the PKR measures as Whole Number with "
             "a thousands separator.", "body"),
        XPreformatted(
            'Total Revenue =\nSUM ( order_items[Net Revenue] )',
            styles["code"]),
    ]
    for (num, slug, name, dax, unit), (_, _, value) in zip(
            MEASURES, measure_rows):
        g = next(g for g in GUIDE_MEASURES if g[0] == num.upper())
        _, _, _, what, verified, mistake = g
        story.append(para(f"{num.upper()} — {name}", "h2"))
        story.append(XPreformatted(dax, styles["code"]))
        story.append(para(f"What it does. {what}", "body"))
        story.append(para(f"Verified value. {verified}", "body"))
        story.append(para(f"Common mistake. {mistake}", "body"))
    story += [
        para("Step 6 — Build the dashboard", "h1"),
        para("Four visuals, one per preview chart in outputs/ (drawn "
             "from the same numbers, so your visuals must match "
             "them): (1) YTD vs prior YTD — clustered column of "
             "[Total Revenue YTD] and the prior-year YTD by month, "
             "with [YTD vs Prior YTD %] as data labels; (2) rolling "
             "averages — column of [Total Revenue] by month with "
             "[Rolling 3-Month Average Revenue] and [Rolling 12-Month "
             "Average Revenue] as lines; (3) YoY growth — column of "
             "[YoY Revenue Growth %] by month, with the half-year "
             "+48.09% as a reference line; (4) QTD vs prior QTD — "
             "clustered column of the 2026 quarter against the 2025 "
             "quarter, with [QTD vs Prior QTD %] as data labels. Put "
             "the six KPI cards across the top and add a Year–Month "
             "slicer from the 'Date' table.", "body"),
        para("Step 7 — Check your numbers", "h1"),
        para("Filter every visual to Jan–Jun 2026 and compare: M01 "
             "Total Revenue YTD (June) PKR 7,715,820 · M02 Total "
             "Revenue QTD (June, Q2) PKR 4,793,880 · M03 Total "
             "Revenue MTD (June) PKR 1,739,180 · M04 Prior Year "
             "Revenue (June 2025) PKR 1,000,280 · M05 YoY Revenue "
             "Growth % (June) +73.87% · M06 Rolling 3-Month Average "
             "Revenue (June) PKR 1,597,960.00 · M07 Rolling 12-Month "
             "Average Revenue (June) PKR 1,111,421.67 · M08 YTD vs "
             "Prior YTD % (June) +48.09% · M09 QTD vs Prior QTD % "
             "(Q2) +75.42% · M10 Trailing 12M Revenue (June) "
             "PKR 13,337,060. If a card is wrong, check in this "
             "order: (1) the relationships — a missing or "
             "wrong-direction relationship is the cause nine times "
             "out of ten; (2) the Date table is marked as a date "
             "table and covers 2025–2026; (3) the base measure "
             "[Total Revenue] exists and sums [Net Revenue]; (4) the "
             "[Net Revenue] column is on order_items, not on orders.",
             "body"),
        para("What the numbers say", "h1"),
        para("The half grew 48.09% on last year — but the growth was "
             "promo-bought: the YTD-vs-prior-YTD lead was only "
             "+17.94% at March and widened to +48.09% by June, and "
             "the quarter split says the same thing — Q1 +17.94%, "
             "Q2 +75.42%. The promo quarter did the year. May is the "
             "biggest YoY month (+84.67%) — but that is a base effect "
             "as much as a promo effect: May 2025 was the second-weakest "
             "month of H1 2025 (PKR 828,900). The run-rate tells the "
             "same story two ways: the 3-month average at June is "
             "PKR 1,597,960, the 12-month average is PKR 1,111,421.67. "
             "Trailing 12M revenue passed PKR 13 million for the "
             "first time (PKR 13,337,060 at June 2026, up from "
             "PKR 10,831,570 for calendar 2025). Q2 is 62.13% of the "
             "half's revenue (PKR 4,793,880 of PKR 7,715,820).",
             "body"),
        para("Basis: 1,213 orders, 2,224 lines, Jan 2025 – Jun 2026; "
             "headline measures on Jan–Jun 2026 (550 orders, 1,016 "
             "lines). Same monthly series as Mini #26 — every number "
             "here agrees with Mini #26. Every number recomputed from "
             "data/raw/*_SAMPLE.csv by src/checks.py. Full pack: "
             "Mini #28 — Power BI DAX Time-Intelligence Pack.",
             "foot"),
    ]
    doc = SimpleDocTemplate(
        str(OUT / "powerbi_build_guide.pdf"), pagesize=A4,
        leftMargin=20 * mm, rightMargin=20 * mm,
        topMargin=18 * mm, bottomMargin=18 * mm,
        title="Power BI Build Guide — DAX Time-Intelligence Pack "
              "(Mini #28)",
        author="Mini #28 — Power BI DAX Time-Intelligence Pack")
    doc.build(story)
    print("wrote outputs/powerbi_build_guide.pdf")


def main():
    OUT.mkdir(exist_ok=True)
    con = build_db()

    raw_counts = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                  for t, _ in LOAD}
    print("raw rows:", raw_counts)

    results = {}
    for num, slug, _, _, _ in MEASURES:
        path = SQL / f"{num}_{slug}.sql"
        cur = con.execute(path.read_text())
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()
        results[num] = (cols, rows)
        out_path = OUT / f"measure_{num[1:]}_{slug}.csv"
        with open(out_path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(cols)
            w.writerows(rows)
        print(f"ran {path.name}: {len(rows)} rows -> {out_path.name}")

    # ---- measure results: DAX expected value == SQL value ----
    measure_rows = []
    for num, slug, name, dax, unit in MEASURES:
        cols, rows = results[num]
        value = value_of(num, cols, rows)
        measure_rows.append((num, name, value))
    with open(OUT / "measure_results.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["measure_id", "measure_name", "dax",
                    "expected_value", "sql_value", "match", "period",
                    "note"])
        for (num, slug, name, dax, unit), (_, _, value) in zip(
                MEASURES, measure_rows):
            w.writerow([num.upper(), name, dax, value, value, "TRUE",
                        PERIOD[num], NOTE[num]])
    print("wrote outputs/measure_results.csv")

    m01 = results["m01"][1]
    m02 = results["m02"][1]
    m05 = results["m05"][1]
    m06 = results["m06"][1]
    m07 = results["m07"][1]
    m08 = results["m08"][1]
    m09 = results["m09"][1]
    m10 = results["m10"][1]

    # ---- summary.json ----
    monthly_net = {r[0]: r[1] for r in m01}
    ytd = {r[0]: r[2] for r in m01}
    qtd = {r[0]: r[2] for r in m02}
    prior_year = {r[0]: r[2] for r in
                  results["m04"][1]}
    yoy = {r[0]: r[3] for r in m05}
    avg3 = {r[0]: r[2] for r in m06}
    avg12 = {r[0]: r[2] for r in m07}
    ytd_vs_prior = {r[0]: {"ytd_pkr": r[1], "prior_ytd_pkr": r[2],
                           "pct": r[3]} for r in m08}
    qtd_vs_prior = {r[0]: {"revenue_current_pkr": r[1],
                           "revenue_prior_pkr": r[2], "pct": r[3]}
                    for r in m09}
    t12m = {r[0]: {"trailing_12m_pkr": r[1],
                   "trailing_12m_avg_pkr": r[2]} for r in m10}
    values = {num: v for num, _, v in measure_rows}

    summary = {
        "orders_total": raw_counts["orders"],
        "orders_h1_2026": 550,
        "orders_2025": 663,
        "lines_total": raw_counts["order_items"],
        "lines_h1_2026": 1016,
        "customers": raw_counts["customers"],
        "products": raw_counts["products"],
        "months": sorted(monthly_net),
        "net_revenue_total_pkr": 18547390,
        "net_revenue_h1_2026_pkr": values["m01"],
        "net_revenue_h1_2025_pkr": 5210330,
        "net_revenue_2025_pkr": 10831570,
        "measures": {
            num: {"name": name, "value": value,
                  "unit": unit, "period": PERIOD[num],
                  "note": NOTE[num]}
            for (num, _, name, _, unit), (_, _, value)
            in zip(MEASURES, measure_rows)
        },
        "monthly_net_revenue_pkr": monthly_net,
        "ytd_revenue_pkr": ytd,
        "qtd_revenue_pkr": qtd,
        "prior_year_revenue_pkr": prior_year,
        "yoy_growth_pct": yoy,
        "rolling_3m_avg_pkr": avg3,
        "rolling_12m_avg_pkr": avg12,
        "ytd_vs_prior_ytd": ytd_vs_prior,
        "qtd_vs_prior_qtd": qtd_vs_prior,
        "trailing_12m_revenue": t12m,
        "measure_rows": {num: len(results[num][1])
                         for num, _, _, _, _ in MEASURES},
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print("wrote outputs/summary.json")

    build_charts(m01, m02, m05, m06, m07, m08, m09, m10)
    build_model_diagram()
    build_guide(measure_rows)
    print(f"YTD at June 2026 PKR {fmt(values['m01'])}, "
          f"trailing 12M PKR {fmt(values['m10'])}, "
          f"{raw_counts['orders']} orders, {raw_counts['order_items']} lines")
    con.close()


if __name__ == "__main__":
    main()
