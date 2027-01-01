import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import analyse_csv_text, clean_rows

CSV = """date,product,region,units,revenue
2026-01-05,Mouse,North,2,1000
2026-01-06,Mouse,North,2,1000
2026-01-05,Mouse,North,2,1000
2026-02-01,Keyboard,South,1,3000
2026-02-02,,South,1,500
2026-02-03,Hub,East,,900
"""


def test_cleaning_removes_duplicate_and_invalid():
    import csv as csvmod, io
    clean, report = clean_rows(list(csvmod.DictReader(io.StringIO(CSV))))
    assert report == {"input": 6, "duplicates_removed": 1, "invalid_removed": 2, "kept": 3}
    assert len(clean) == 3


def test_kpis_are_correct():
    kpis, _, _ = analyse_csv_text(CSV)
    assert kpis["total_revenue"] == 5000
    assert kpis["orders"] == 3
    assert kpis["by_product"][0][0] == "Keyboard"
    assert kpis["mom_growth_pct"] == 50.0  # Jan 2000 -> Feb 3000


def test_report_is_html_with_charts():
    _, _, page = analyse_csv_text(CSV)
    assert "<svg" in page and "Total revenue" in page and "Keyboard" in page


def test_sample_file_runs():
    text = (Path(__file__).resolve().parents[1] / "sample_data/sales_sample.csv").read_text()
    kpis, report, _ = analyse_csv_text(text)
    assert report["kept"] == 240 and kpis["orders"] == 240
    assert kpis["total_revenue"] > 0
