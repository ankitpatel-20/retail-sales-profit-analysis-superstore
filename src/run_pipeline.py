"""End-to-end orchestrator for the Retail Sales & Profit Analysis pipeline."""

from __future__ import annotations

import json
import sys
from pathlib import Path

# Ensure src/ imports work whether invoked from repo root or src/
SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from analyze_kpis import analyze_kpis
from build_database import build_database
from build_excel_workbook import build_excel_workbook
from clean_and_transform import clean_and_transform
from fetch_data import collect_dataset
from generate_charts import generate_all_charts


def main(force_fetch: bool = False) -> None:
    print("[1/6] Collecting & verifying raw dataset...")
    fetch_info = collect_dataset(force=force_fetch)
    print(f"      -> Raw rows: {fetch_info['row_count']} ({fetch_info['source_url']})")

    print("[2/6] Cleaning & transforming dataset...")
    clean_info = clean_and_transform()
    print(
        f"      -> Clean rows: {clean_info['clean_orders_rows']} | "
        f"Removed exact dupes: {clean_info['exact_duplicate_orders_removed']} | "
        f"Imputed zips: {clean_info['missing_postal_codes_imputed']}"
    )

    print("[3/6] Building SQLite Star Schema & Power BI CSV exports...")
    db_info = build_database()
    print(
        f"      -> fact_sales: {db_info['fact_sales_rows']} rows | "
        f"SQL queries verified: {db_info['sql_queries_verified']}"
    )

    print("[4/6] Computing Pandas/NumPy KPIs & reconciling with SQLite...")
    kpi_info = analyze_kpis()
    ek = kpi_info["executive_kpis"]
    print(
        f"      -> Sales: ${ek['total_sales']:,.2f} | "
        f"Profit: ${ek['total_profit']:,.2f} ({ek['profit_margin_pct']}%)"
    )

    print("[5/6] Generating Matplotlib & Seaborn visual report figures...")
    chart_paths = generate_all_charts()
    print(f"      -> Saved {len(chart_paths)} figures to reports/figures/")

    print("[6/6] Building multi-sheet Excel executive workbook...")
    excel_path = build_excel_workbook()
    print(f"      -> Saved workbook: {excel_path}")

    print("\nPipeline complete.")
    summary_payload = {
        "clean_rows": clean_info["clean_orders_rows"],
        "db_queries_verified": db_info["sql_queries_verified"],
        "charts_generated": len(chart_paths),
        "excel_workbook": str(excel_path),
    }
    print(json.dumps(summary_payload, indent=2))


if __name__ == "__main__":
    main(force_fetch="--force-fetch" in sys.argv)
