"""Sales Analytics Dashboard — EDA + KPI report generator (Python + SQLite).

Pipeline: CSV -> cleaning (dedupe, type coercion, missing-value handling with
a report of what was dropped/fixed) -> load into SQLite -> KPI queries in SQL
-> self-contained HTML report with inline SVG charts and written insights.
No third-party packages needed.
"""
import csv
import html
import io
import sqlite3
import statistics
import sys
from collections import defaultdict
from pathlib import Path


def clean_rows(raw_rows):
    """Return (clean_rows, report). A row needs date, product, region, units, revenue."""
    clean, seen = [], set()
    report = {"input": len(raw_rows), "duplicates_removed": 0, "invalid_removed": 0}
    for row in raw_rows:
        key = tuple(sorted((k, str(v).strip()) for k, v in row.items()))
        if key in seen:
            report["duplicates_removed"] += 1
            continue
        seen.add(key)
        try:
            units = int(float(str(row["units"]).replace(",", "")))
            revenue = float(str(row["revenue"]).replace(",", "").replace("₹", "").strip())
            date = str(row["date"]).strip()
            product = str(row["product"]).strip().title()
            region = str(row["region"]).strip().title()
            if not date or not product or not region or units <= 0 or revenue < 0:
                raise ValueError
        except (KeyError, ValueError, AttributeError):
            report["invalid_removed"] += 1
            continue
        clean.append({"date": date, "month": date[:7], "product": product,
                      "region": region, "units": units, "revenue": revenue})
    report["kept"] = len(clean)
    return clean, report


def load_sqlite(rows):
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE sales(date TEXT, month TEXT, product TEXT, region TEXT, units INT, revenue REAL)")
    db.executemany("INSERT INTO sales VALUES(:date,:month,:product,:region,:units,:revenue)", rows)
    return db


def compute_kpis(db):
    q = lambda sql: db.execute(sql).fetchall()
    total_revenue, total_units, orders = q(
        "SELECT COALESCE(SUM(revenue),0), COALESCE(SUM(units),0), COUNT(*) FROM sales")[0]
    by_product = q("SELECT product, SUM(revenue), SUM(units) FROM sales GROUP BY product ORDER BY 2 DESC")
    by_region = q("SELECT region, SUM(revenue) FROM sales GROUP BY region ORDER BY 2 DESC")
    by_month = q("SELECT month, SUM(revenue) FROM sales GROUP BY month ORDER BY month")
    revenues = [r[0] for r in q("SELECT revenue FROM sales")]
    growth = None
    if len(by_month) >= 2 and by_month[-2][1]:
        growth = round(100 * (by_month[-1][1] - by_month[-2][1]) / by_month[-2][1], 1)
    return {
        "total_revenue": round(total_revenue, 2), "total_units": total_units, "orders": orders,
        "avg_order_value": round(total_revenue / orders, 2) if orders else 0,
        "median_order_value": round(statistics.median(revenues), 2) if revenues else 0,
        "by_product": [(p, round(r, 2), u) for p, r, u in by_product],
        "by_region": [(r, round(v, 2)) for r, v in by_region],
        "by_month": [(m, round(v, 2)) for m, v in by_month],
        "mom_growth_pct": growth,
    }


def insights(kpis):
    out = []
    if kpis["by_product"]:
        name, rev, _ = kpis["by_product"][0]
        share = 100 * rev / kpis["total_revenue"] if kpis["total_revenue"] else 0
        out.append(f"Top product is {name} with ₹{rev:,.0f} ({share:.1f}% of revenue).")
    if kpis["by_region"]:
        out.append(f"Strongest region is {kpis['by_region'][0][0]}; weakest is {kpis['by_region'][-1][0]}.")
    if kpis["mom_growth_pct"] is not None:
        direction = "grew" if kpis["mom_growth_pct"] >= 0 else "fell"
        out.append(f"Revenue {direction} {abs(kpis['mom_growth_pct'])}% month-on-month in the latest month.")
    if kpis["avg_order_value"] > kpis["median_order_value"] * 1.5 and kpis["median_order_value"]:
        out.append("Average order value is well above the median, so a few large orders skew the mean.")
    return out


def bar_chart_svg(pairs, width=640, bar_h=26):
    if not pairs:
        return "<p>No data</p>"
    peak = max(v for _, v in pairs) or 1
    rows = []
    for i, (label, value) in enumerate(pairs):
        w = int((width - 220) * value / peak)
        y = i * (bar_h + 8)
        rows.append(f'<text x="0" y="{y + 17}" font-size="13">{html.escape(str(label))}</text>'
                    f'<rect x="160" y="{y}" width="{w}" height="{bar_h}" fill="#2563eb" rx="4"/>'
                    f'<text x="{168 + w}" y="{y + 17}" font-size="13">₹{value:,.0f}</text>')
    return f'<svg width="{width}" height="{len(pairs) * (bar_h + 8)}" role="img">{"".join(rows)}</svg>'


def render_report(kpis, report):
    cards = "".join(
        f'<div class="card"><span>{label}</span><strong>{value}</strong></div>'
        for label, value in [
            ("Total revenue", f"₹{kpis['total_revenue']:,.0f}"), ("Orders", kpis["orders"]),
            ("Units sold", kpis["total_units"]), ("Avg order value", f"₹{kpis['avg_order_value']:,.0f}")])
    bullets = "".join(f"<li>{html.escape(i)}</li>" for i in insights(kpis))
    return f"""<!doctype html><html><head><meta charset=utf-8><title>Sales Analytics Dashboard</title>
<style>body{{font-family:system-ui;max-width:860px;margin:32px auto;padding:0 16px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}}
.card{{background:#eff6ff;border-radius:12px;padding:16px}}.card span{{color:#555;display:block}}
.card strong{{font-size:24px}}</style></head><body>
<h1>Sales Analytics Dashboard</h1>
<p>Cleaning report: {report['input']} rows in, {report['kept']} kept,
{report['duplicates_removed']} duplicates and {report['invalid_removed']} invalid rows removed.</p>
<div class="cards">{cards}</div>
<h2>Revenue by product</h2>{bar_chart_svg([(p, r) for p, r, _ in kpis['by_product']])}
<h2>Revenue by region</h2>{bar_chart_svg(kpis['by_region'])}
<h2>Revenue by month</h2>{bar_chart_svg(kpis['by_month'])}
<h2>Insights</h2><ul>{bullets}</ul></body></html>"""


def analyse_csv_text(text):
    rows = list(csv.DictReader(io.StringIO(text)))
    clean, report = clean_rows(rows)
    kpis = compute_kpis(load_sqlite(clean))
    return kpis, report, render_report(kpis, report)


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "sample_data/sales_sample.csv"
    kpis, report, page = analyse_csv_text(Path(src).read_text(encoding="utf-8"))
    Path("report.html").write_text(page, encoding="utf-8")
    print("Cleaning:", report)
    print("KPIs:", {k: kpis[k] for k in ("total_revenue", "orders", "total_units", "avg_order_value", "mom_growth_pct")})
    for line in insights(kpis):
        print("-", line)
    print("Wrote report.html")
