# Sales Analytics Dashboard

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![SQL](https://img.shields.io/badge/SQL-SQLite-orange)
![Tests](https://img.shields.io/badge/tests-4%20passing-brightgreen)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

An EDA + KPI report generator: give it a sales CSV and it cleans the data,
loads it into SQLite, computes KPIs with SQL, and produces a self-contained
HTML dashboard with charts and written insights.
By [Shreyash Bhatt](https://github.com/shreyashbhatt4644-sketch).

## Problem

Raw sales exports are messy — duplicates, blanks, inconsistent casing.
Analysts spend more time cleaning than analysing, and stakeholders still ask
"so what does this mean?". This tool automates cleaning (with an audit
report), KPI computation, and first-pass insights.

## Pipeline

```
sales CSV
  -> cleaning: dedupe, type coercion, invalid-row removal + cleaning report
  -> SQLite table
  -> SQL KPI queries (revenue/units/orders, by product / region / month)
  -> insights (top product share, strongest/weakest region, MoM growth,
     mean-vs-median skew warning)
  -> HTML report with inline SVG bar charts (no JS libraries)
```

## Run it

```bash
python3 app.py                       # uses sample_data/sales_sample.csv
python3 app.py path/to/your.csv      # your own file: date,product,region,units,revenue
# Cleaning: {'input': 243, 'duplicates_removed': 1, 'invalid_removed': 2, 'kept': 240}
# KPIs: total_revenue 1569485, orders 240, units 715, avg order value 6539.52
# - Top product is Mechanical Keyboard with ₹545,844 (34.8% of revenue).
# Wrote report.html
```

Open `report.html` in a browser. A pre-generated example is in
[`docs/sample-report.html`](docs/sample-report.html).
The sample CSV is synthetic data (240 valid rows + 1 duplicate + 2 invalid
rows planted to demonstrate cleaning).

## Tests

```bash
pip install pytest && python3 -m pytest tests -q   # 4 tests
```

Tests verify exact cleaning counts, KPI arithmetic (including month-on-month
growth), HTML/SVG report generation, and the bundled sample file.

## Tech stack

Python 3 standard library · SQLite (SQL aggregation) · HTML/SVG charts

## Limitations

- Expects the five documented columns; schema mapping for arbitrary exports
  is future work.
- Insights are rule-based templates, not statistical tests.
- Month bucketing assumes ISO dates (`YYYY-MM-DD`).

## Author

Shreyash Bhatt — BTech IT 2026 · Python, SQL, Excel, Power BI/Tableau ·
[Portfolio](https://delightful-pasca-c817c2.netlify.app) ·
[LinkedIn](https://www.linkedin.com/in/shreyash-bhatt-60360b368)
