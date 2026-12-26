"""Build the SQLite Star Schema database and export Power BI-ready dimension/fact CSVs.

Executes DDL and analytical views from sql/, populates normalized dimensions and
fact_sales using deterministic surrogate keys, verifies SQL business queries, and
writes Power BI Star Schema CSV files to data/processed/powerbi/.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_CSV_PATH = PROJECT_ROOT / "data" / "processed" / "superstore_clean.csv"
DB_PATH = PROJECT_ROOT / "data" / "processed" / "retail_analytics.db"
POWERBI_DATA_DIR = PROJECT_ROOT / "data" / "processed" / "powerbi"
SQL_DIR = PROJECT_ROOT / "sql"
SCHEMA_SQL = SQL_DIR / "01_schema_star.sql"
VIEWS_SQL = SQL_DIR / "02_analytical_views.sql"
QUERIES_SQL = SQL_DIR / "03_business_queries.sql"


def _build_dim_date(df: pd.DataFrame) -> pd.DataFrame:
    min_dt = pd.to_datetime(df[["order_date", "ship_date"]].min().min())
    max_dt = pd.to_datetime(df[["order_date", "ship_date"]].max().max())
    all_dates = pd.date_range(start=min_dt, end=max_dt, freq="D")

    dim_date = pd.DataFrame({"dt": all_dates})
    dim_date["date_key"] = dim_date["dt"].dt.strftime("%Y%m%d").astype(int)
    dim_date["full_date"] = dim_date["dt"].dt.strftime("%Y-%m-%d")
    dim_date["year"] = dim_date["dt"].dt.year
    dim_date["quarter"] = dim_date["dt"].dt.quarter
    dim_date["quarter_label"] = "Q" + dim_date["quarter"].astype(str)
    dim_date["month"] = dim_date["dt"].dt.month
    dim_date["month_name"] = dim_date["dt"].dt.strftime("%b")
    dim_date["year_month"] = dim_date["dt"].dt.strftime("%Y-%m")
    dim_date["day_of_week"] = dim_date["dt"].dt.strftime("%A")
    dim_date["is_weekend"] = dim_date["dt"].dt.day_of_week.isin([5, 6]).astype(int)
    return dim_date.drop(columns=["dt"])


def _run_business_query_smoke_check(conn: sqlite3.Connection) -> int:
    sql_text = QUERIES_SQL.read_text(encoding="utf-8")
    executed = 0
    for stmt in sql_text.split(";"):
        lines = [ln for ln in stmt.splitlines() if not ln.strip().startswith("--")]
        cleaned_stmt = "\n".join(lines).strip()
        if not cleaned_stmt:
            continue
        rows = conn.execute(cleaned_stmt).fetchall()
        if not rows:
            raise AssertionError(f"Business query returned 0 rows:\n{cleaned_stmt[:200]}")
        executed += 1
    return executed


def build_database() -> dict[str, object]:
    """Build SQLite Star Schema DB, export Power BI tables, and verify SQL queries."""
    if not CLEAN_CSV_PATH.exists():
        raise FileNotFoundError(
            f"Clean dataset missing at {CLEAN_CSV_PATH}. Run src/clean_and_transform.py first."
        )

    POWERBI_DATA_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(CLEAN_CSV_PATH, dtype={"postal_code": str})
    df["postal_code"] = df["postal_code"].str.zfill(5)

    # Dimension tables
    dim_customer = (
        df[["customer_id", "customer_name", "segment"]]
        .drop_duplicates()
        .sort_values("customer_id")
        .reset_index(drop=True)
    )

    dim_product = (
        df[["product_id", "product_name", "category", "sub_category"]]
        .drop_duplicates(subset=["product_id", "product_name"])
        .sort_values(["category", "sub_category", "product_id", "product_name"])
        .reset_index(drop=True)
    )
    dim_product.insert(0, "product_key", range(1, len(dim_product) + 1))

    dim_geography = (
        df[["country", "region", "regional_manager", "state", "city", "postal_code"]]
        .drop_duplicates(subset=["country", "region", "state", "city", "postal_code"])
        .sort_values(["region", "state", "city", "postal_code"])
        .reset_index(drop=True)
    )
    dim_geography.insert(0, "geo_key", range(1, len(dim_geography) + 1))

    dim_date = _build_dim_date(df)

    # Fact table resolution via surrogate keys
    fact_df = df.merge(
        dim_product[["product_key", "product_id", "product_name"]],
        on=["product_id", "product_name"],
        how="left",
        validate="many_to_one",
    ).merge(
        dim_geography[["geo_key", "country", "region", "state", "city", "postal_code"]],
        on=["country", "region", "state", "city", "postal_code"],
        how="left",
        validate="many_to_one",
    )

    if fact_df["product_key"].isna().any() or fact_df["geo_key"].isna().any():
        raise ValueError("Surrogate key lookup failed while constructing fact_sales.")

    fact_df["order_date_key"] = pd.to_datetime(fact_df["order_date"]).dt.strftime("%Y%m%d").astype(int)
    fact_df["ship_date_key"] = pd.to_datetime(fact_df["ship_date"]).dt.strftime("%Y%m%d").astype(int)

    fact_sales = fact_df[
        [
            "row_id",
            "order_id",
            "order_date_key",
            "ship_date_key",
            "customer_id",
            "product_key",
            "geo_key",
            "ship_mode",
            "ship_days",
            "sales",
            "quantity",
            "unit_price",
            "discount",
            "discount_band",
            "profit",
            "estimated_cost",
            "profit_margin_pct",
            "is_profitable",
            "is_returned",
        ]
    ].copy()

    # Recreate SQLite database cleanly
    if DB_PATH.exists():
        DB_PATH.unlink()

    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript(SCHEMA_SQL.read_text(encoding="utf-8"))
        dim_customer.to_sql("dim_customer", conn, if_exists="append", index=False)
        dim_product.to_sql("dim_product", conn, if_exists="append", index=False)
        dim_geography.to_sql("dim_geography", conn, if_exists="append", index=False)
        dim_date.to_sql("dim_date", conn, if_exists="append", index=False)
        fact_sales.to_sql("fact_sales", conn, if_exists="append", index=False)
        conn.executescript(VIEWS_SQL.read_text(encoding="utf-8"))

        fk_violations = conn.execute("PRAGMA foreign_key_check;").fetchall()
        if fk_violations:
            raise AssertionError(f"Foreign key violations detected: {fk_violations}")

        queries_verified = _run_business_query_smoke_check(conn)

    # Export Star Schema CSVs for Power BI import
    dim_customer.to_csv(POWERBI_DATA_DIR / "dim_customer.csv", index=False, encoding="utf-8")
    dim_product.to_csv(POWERBI_DATA_DIR / "dim_product.csv", index=False, encoding="utf-8")
    dim_geography.to_csv(POWERBI_DATA_DIR / "dim_geography.csv", index=False, encoding="utf-8")
    dim_date.to_csv(POWERBI_DATA_DIR / "dim_date.csv", index=False, encoding="utf-8")
    fact_sales.to_csv(POWERBI_DATA_DIR / "fact_sales.csv", index=False, encoding="utf-8")

    return {
        "database_path": str(DB_PATH.relative_to(PROJECT_ROOT)).replace("\\", "/"),
        "dim_customer_rows": int(len(dim_customer)),
        "dim_product_rows": int(len(dim_product)),
        "dim_geography_rows": int(len(dim_geography)),
        "dim_date_rows": int(len(dim_date)),
        "fact_sales_rows": int(len(fact_sales)),
        "foreign_key_violations": 0,
        "sql_queries_verified": queries_verified,
        "powerbi_csv_dir": str(POWERBI_DATA_DIR.relative_to(PROJECT_ROOT)).replace("\\", "/"),
    }


if __name__ == "__main__":
    summary = build_database()
    print(json.dumps(summary, indent=2))
