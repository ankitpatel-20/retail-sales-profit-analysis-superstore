"""Verify computed KPIs, Power BI exports, Excel workbook, charts, and Streamlit app."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import openpyxl
import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

KPI_JSON = PROJECT_ROOT / "data" / "processed" / "kpi_summary.json"
POWERBI_DIR = PROJECT_ROOT / "data" / "processed" / "powerbi"
EXCEL_FILE = PROJECT_ROOT / "excel" / "Retail_Sales_Profit_Analysis.xlsx"
FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"


def test_kpi_summary_metrics_and_consistency() -> None:
    data = json.loads(KPI_JSON.read_text(encoding="utf-8"))
    ek = data["executive_kpis"]
    assert ek["total_line_items"] == 9993
    assert ek["total_orders"] == 5009
    assert ek["unique_customers"] == 793
    assert ek["returned_orders"] == 296
    assert abs(ek["total_sales"] - 2296919.49) < 0.05
    assert abs(ek["total_profit"] - 286409.08) < 0.05
    assert abs(ek["profit_margin_pct"] - 12.47) < 0.05
    assert ek["discount_margin_pearson_r"] < -0.80

    # Category totals must sum back to grand totals
    cat_sales = sum(c["sales"] for c in data["category_performance"])
    cat_profit = sum(c["profit"] for c in data["category_performance"])
    assert abs(cat_sales - ek["total_sales"]) < 0.1
    assert abs(cat_profit - ek["total_profit"]) < 0.1


def test_powerbi_csv_exports_and_assets_exist() -> None:
    expected_csvs = [
        "fact_sales.csv",
        "dim_customer.csv",
        "dim_product.csv",
        "dim_geography.csv",
        "dim_date.csv",
    ]
    for fname in expected_csvs:
        path = POWERBI_DIR / fname
        assert path.exists(), f"Missing Power BI CSV: {path}"
        assert len(pd.read_csv(path)) > 0

    for asset in ("dax_measures.dax", "power_query_m_scripts.pq", "retail_theme.json", "POWERBI_BUILD_GUIDE.md"):
        assert (PROJECT_ROOT / "powerbi" / asset).exists()

    # Ensure theme JSON is valid JSON
    theme = json.loads((PROJECT_ROOT / "powerbi" / "retail_theme.json").read_text(encoding="utf-8"))
    assert "dataColors" in theme and len(theme["dataColors"]) >= 5


def test_excel_workbook_structure_formulas_and_charts() -> None:
    assert EXCEL_FILE.exists()
    wb = openpyxl.load_workbook(EXCEL_FILE)
    assert wb.sheetnames == [
        "Executive_Dashboard",
        "SubCategory_Analysis",
        "Discount_&_Returns",
        "State_Performance",
        "Clean_Data",
    ]
    dash = wb["Executive_Dashboard"]
    assert str(dash["A6"].value).startswith("=SUM(")
    assert str(dash["C6"].value).startswith("=SUM(")
    assert dash["E6"].value == "=C6/A6"
    assert '"<0"' in str(dash["E9"].value)
    assert len(dash._charts) == 2
    assert len(wb["SubCategory_Analysis"]._charts) == 1
    assert len(wb["Discount_&_Returns"]._charts) == 1
    assert wb["Clean_Data"].max_row == 9994


def test_chart_figures_generated_and_nonempty() -> None:
    expected_figs = [
        "01_monthly_sales_profit_trend.png",
        "02_category_subcategory_profitability.png",
        "03_discount_profit_cliff.png",
        "04_regional_and_state_performance.png",
        "05_quarterly_seasonality_heatmap.png",
        "06_customer_pareto_and_shipping.png",
    ]
    for fig_name in expected_figs:
        fig_path = FIGURES_DIR / fig_name
        assert fig_path.exists(), f"Missing figure: {fig_path}"
        # PNG magic bytes check
        header = fig_path.read_bytes()[:8]
        assert header == b"\x89PNG\r\n\x1a\n"
        assert fig_path.stat().st_size > 20_000


def test_dashboard_sql_guard_allows_select_and_blocks_writes() -> None:
    from dashboard.app import run_readonly_sql

    res = run_readonly_sql("SELECT COUNT(*) AS cnt FROM fact_sales;")
    assert int(res["cnt"].iloc[0]) == 9993

    with pytest.raises(ValueError):
        run_readonly_sql("DELETE FROM fact_sales;")
    with pytest.raises(ValueError):
        run_readonly_sql("DROP TABLE fact_sales;")


def test_streamlit_app_smoke_renders_without_exceptions() -> None:
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(PROJECT_ROOT / "dashboard" / "app.py"), default_timeout=20)
    at.run()
    assert not at.exception
    assert len(at.metric) >= 5

