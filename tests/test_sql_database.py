"""SQLite Star Schema integrity, views, and analytical query verification tests."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "processed" / "retail_analytics.db"
CLEAN_CSV = PROJECT_ROOT / "data" / "processed" / "superstore_clean.csv"
QUERIES_SQL = PROJECT_ROOT / "sql" / "03_business_queries.sql"


def test_star_schema_tables_and_foreign_keys() -> None:
    assert DB_PATH.exists()
    with sqlite3.connect(DB_PATH) as conn:
        fk_violations = conn.execute("PRAGMA foreign_key_check;").fetchall()
        assert fk_violations == []

        counts = {
            tbl: conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
            for tbl in ("dim_customer", "dim_product", "dim_geography", "dim_date", "fact_sales")
        }
    assert counts["dim_customer"] == 793
    assert counts["dim_product"] == 1894
    assert counts["dim_geography"] == 632
    assert counts["fact_sales"] == 9993


def test_fact_sales_reconciles_with_clean_csv() -> None:
    df = pd.read_csv(CLEAN_CSV, dtype={"postal_code": str})
    with sqlite3.connect(DB_PATH) as conn:
        sql_sales, sql_profit, sql_orders, sql_units = conn.execute(
            "SELECT SUM(sales), SUM(profit), COUNT(DISTINCT order_id), SUM(quantity) FROM fact_sales"
        ).fetchone()

    assert abs(sql_sales - float(df["sales"].sum())) < 0.05
    assert abs(sql_profit - float(df["profit"].sum())) < 0.05
    assert int(sql_orders) == int(df["order_id"].nunique())
    assert int(sql_units) == int(df["quantity"].sum())


def test_all_analytical_views_and_business_queries_execute() -> None:
    views = (
        "vw_monthly_kpis",
        "vw_category_profitability",
        "vw_regional_performance",
        "vw_discount_impact",
        "vw_loss_making_products",
        "vw_customer_rfm",
    )
    sql_text = QUERIES_SQL.read_text(encoding="utf-8")
    with sqlite3.connect(DB_PATH) as conn:
        for view in views:
            rows = conn.execute(f"SELECT * FROM {view} LIMIT 5").fetchall()
            assert len(rows) > 0, f"View {view} returned no rows"

        executed = 0
        for stmt in sql_text.split(";"):
            lines = [ln for ln in stmt.splitlines() if not ln.strip().startswith("--")]
            cleaned_stmt = "\n".join(lines).strip()
            if not cleaned_stmt:
                continue
            rows = conn.execute(cleaned_stmt).fetchall()
            assert len(rows) > 0
            executed += 1

    assert executed == 12
