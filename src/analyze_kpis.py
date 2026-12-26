"""Compute verified Retail Sales & Profit KPIs using Pandas, NumPy, and SQLite.

Reconciles Python metrics against the SQLite Star Schema database and saves a
single source-of-truth KPI artifact at data/processed/kpi_summary.json.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_CSV_PATH = PROJECT_ROOT / "data" / "processed" / "superstore_clean.csv"
DB_PATH = PROJECT_ROOT / "data" / "processed" / "retail_analytics.db"
KPI_SUMMARY_PATH = PROJECT_ROOT / "data" / "processed" / "kpi_summary.json"


def _margin_pct(profit: float, sales: float) -> float:
    return round(float((profit / sales) * 100.0), 2) if sales else 0.0


def analyze_kpis() -> dict[str, object]:
    """Compute comprehensive retail KPIs and verify totals against SQLite."""
    df = pd.read_csv(CLEAN_CSV_PATH, dtype={"postal_code": str})

    total_sales = float(df["sales"].sum())
    total_profit = float(df["profit"].sum())
    total_cost = float(df["estimated_cost"].sum())
    total_orders = int(df["order_id"].nunique())
    total_line_items = int(len(df))
    unique_customers = int(df["customer_id"].nunique())
    total_units = int(df["quantity"].sum())

    # Order-level aggregations
    order_agg = (
        df.groupby("order_id", as_index=False)
        .agg(
            order_sales=("sales", "sum"),
            order_profit=("profit", "sum"),
            is_returned=("is_returned", "max"),
            customer_id=("customer_id", "first"),
        )
    )
    returned_orders = int(order_agg["is_returned"].sum())
    return_rate_pct = round(returned_orders * 100.0 / total_orders, 2)

    # Customer repeat & Pareto 80/20 concentration using NumPy cumulative sums
    cust_agg = (
        df.groupby(["customer_id", "customer_name", "segment"], as_index=False)
        .agg(
            orders=("order_id", "nunique"),
            sales=("sales", "sum"),
            profit=("profit", "sum"),
        )
        .sort_values("sales", ascending=False)
        .reset_index(drop=True)
    )
    cust_agg["margin_pct"] = (cust_agg["profit"] / cust_agg["sales"] * 100.0).round(2)
    repeat_customers = int((cust_agg["orders"] > 1).sum())
    cum_sales_pct = np.cumsum(cust_agg["sales"].to_numpy()) / total_sales * 100.0
    cust_for_80_pct = int(np.searchsorted(cum_sales_pct, 80.0) + 1)
    top_20_count = max(1, int(len(cust_agg) * 0.20))
    top_20_sales_share = round(float(cust_agg.iloc[:top_20_count]["sales"].sum() / total_sales * 100.0), 2)

    # Yearly & YoY KPIs
    yearly = (
        df.groupby("order_year", as_index=False)
        .agg(
            orders=("order_id", "nunique"),
            customers=("customer_id", "nunique"),
            units=("quantity", "sum"),
            sales=("sales", "sum"),
            profit=("profit", "sum"),
            avg_discount_pct=("discount", lambda s: float(s.mean() * 100.0)),
        )
        .sort_values("order_year")
        .reset_index(drop=True)
    )
    yearly["margin_pct"] = (yearly["profit"] / yearly["sales"] * 100.0).round(2)
    yearly["yoy_sales_growth_pct"] = (yearly["sales"].pct_change() * 100.0).round(2)
    yearly["yoy_profit_growth_pct"] = (yearly["profit"].pct_change() * 100.0).round(2)

    # Category & Sub-Category KPIs
    category_df = (
        df.groupby("category", as_index=False)
        .agg(
            orders=("order_id", "nunique"),
            units=("quantity", "sum"),
            sales=("sales", "sum"),
            profit=("profit", "sum"),
            avg_discount_pct=("discount", lambda s: float(s.mean() * 100.0)),
        )
        .sort_values("sales", ascending=False)
    )
    category_df["sales_share_pct"] = (category_df["sales"] / total_sales * 100.0).round(2)
    category_df["profit_share_pct"] = (category_df["profit"] / total_profit * 100.0).round(2)
    category_df["margin_pct"] = (category_df["profit"] / category_df["sales"] * 100.0).round(2)

    subcat_df = (
        df.groupby(["category", "sub_category"], as_index=False)
        .agg(
            orders=("order_id", "nunique"),
            units=("quantity", "sum"),
            sales=("sales", "sum"),
            profit=("profit", "sum"),
            avg_discount_pct=("discount", lambda s: float(s.mean() * 100.0)),
            loss_lines=("profit", lambda s: int((s < 0).sum())),
        )
        .sort_values("profit", ascending=False)
    )
    subcat_df["margin_pct"] = (subcat_df["profit"] / subcat_df["sales"] * 100.0).round(2)

    # Region & State KPIs
    region_df = (
        df.groupby(["region", "regional_manager"], as_index=False)
        .agg(
            orders=("order_id", "nunique"),
            customers=("customer_id", "nunique"),
            sales=("sales", "sum"),
            profit=("profit", "sum"),
            avg_discount_pct=("discount", lambda s: float(s.mean() * 100.0)),
            returned_orders=("order_id", lambda s: int(df.loc[s.index].loc[df.loc[s.index, "is_returned"] == 1, "order_id"].nunique())),
        )
        .sort_values("profit", ascending=False)
    )
    region_df["sales_share_pct"] = (region_df["sales"] / total_sales * 100.0).round(2)
    region_df["margin_pct"] = (region_df["profit"] / region_df["sales"] * 100.0).round(2)
    region_df["return_rate_pct"] = (region_df["returned_orders"] / region_df["orders"] * 100.0).round(2)

    state_df = (
        df.groupby(["state", "region"], as_index=False)
        .agg(
            orders=("order_id", "nunique"),
            sales=("sales", "sum"),
            profit=("profit", "sum"),
            avg_discount_pct=("discount", lambda s: float(s.mean() * 100.0)),
        )
        .sort_values("profit", ascending=False)
    )
    state_df["margin_pct"] = (state_df["profit"] / state_df["sales"] * 100.0).round(2)

    # Segment KPIs
    segment_df = (
        df.groupby("segment", as_index=False)
        .agg(
            customers=("customer_id", "nunique"),
            orders=("order_id", "nunique"),
            sales=("sales", "sum"),
            profit=("profit", "sum"),
            avg_discount_pct=("discount", lambda s: float(s.mean() * 100.0)),
        )
        .sort_values("sales", ascending=False)
    )
    segment_df["sales_share_pct"] = (segment_df["sales"] / total_sales * 100.0).round(2)
    segment_df["margin_pct"] = (segment_df["profit"] / segment_df["sales"] * 100.0).round(2)
    segment_df["aov"] = (segment_df["sales"] / segment_df["orders"]).round(2)

    # Ship Mode KPIs
    ship_df = (
        df.groupby("ship_mode", as_index=False)
        .agg(
            orders=("order_id", "nunique"),
            line_items=("row_id", "count"),
            avg_ship_days=("ship_days", "mean"),
            sales=("sales", "sum"),
            profit=("profit", "sum"),
        )
        .sort_values("orders", ascending=False)
    )
    ship_df["margin_pct"] = (ship_df["profit"] / ship_df["sales"] * 100.0).round(2)
    ship_df["avg_ship_days"] = ship_df["avg_ship_days"].round(2)

    # Discount Band Impact & Correlation using NumPy
    band_order = ["No Discount (0%)", "Low (1%-15%)", "Moderate (16%-30%)", "High (>30%)"]
    discount_band_df = (
        df.groupby("discount_band", as_index=False)
        .agg(
            line_items=("row_id", "count"),
            avg_discount_pct=("discount", lambda s: float(s.mean() * 100.0)),
            sales=("sales", "sum"),
            profit=("profit", "sum"),
            loss_lines=("profit", lambda s: int((s < 0).sum())),
        )
    )
    discount_band_df["discount_band"] = pd.Categorical(
        discount_band_df["discount_band"], categories=band_order, ordered=True
    )
    discount_band_df = discount_band_df.sort_values("discount_band")
    discount_band_df["margin_pct"] = (
        discount_band_df["profit"] / discount_band_df["sales"] * 100.0
    ).round(2)
    discount_band_df["loss_line_rate_pct"] = (
        discount_band_df["loss_lines"] / discount_band_df["line_items"] * 100.0
    ).round(2)

    discount_profit_corr = float(
        np.corrcoef(df["discount"].to_numpy(), df["profit"].to_numpy())[0, 1]
    )
    discount_margin_corr = float(
        np.corrcoef(df["discount"].to_numpy(), df["profit_margin_pct"].to_numpy())[0, 1]
    )

    # Loss-making line items & products
    loss_lines_df = df[df["profit"] < 0]
    loss_products_df = (
        df.groupby(["product_id", "product_name", "category", "sub_category"], as_index=False)
        .agg(
            line_items=("row_id", "count"),
            sales=("sales", "sum"),
            profit=("profit", "sum"),
            avg_discount_pct=("discount", lambda s: float(s.mean() * 100.0)),
        )
    )
    loss_products_df = loss_products_df[loss_products_df["profit"] < 0].sort_values("profit")

    # Quarterly Seasonality
    quarter_df = (
        df.groupby("order_quarter", as_index=False)
        .agg(
            orders=("order_id", "nunique"),
            sales=("sales", "sum"),
            profit=("profit", "sum"),
        )
        .sort_values("order_quarter")
    )
    quarter_df["quarter_label"] = "Q" + quarter_df["order_quarter"].astype(str)
    quarter_df["sales_share_pct"] = (quarter_df["sales"] / total_sales * 100.0).round(2)
    quarter_df["margin_pct"] = (quarter_df["profit"] / quarter_df["sales"] * 100.0).round(2)

    # Cross-verify against SQLite Star Schema
    if DB_PATH.exists():
        with sqlite3.connect(DB_PATH) as conn:
            sql_sales, sql_profit, sql_orders = conn.execute(
                "SELECT SUM(sales), SUM(profit), COUNT(DISTINCT order_id) FROM fact_sales"
            ).fetchone()
        if abs(sql_sales - total_sales) > 0.05 or abs(sql_profit - total_profit) > 0.05:
            raise AssertionError(
                f"SQLite vs Pandas mismatch: SQL=({sql_sales}, {sql_profit}) vs Pandas=({total_sales}, {total_profit})"
            )
        if int(sql_orders) != total_orders:
            raise AssertionError(f"Order count mismatch: SQL={sql_orders} vs Pandas={total_orders}")

    def _records(frame: pd.DataFrame) -> list[dict[str, object]]:
        cleaned = frame.copy()
        for col in cleaned.select_dtypes(include=["float", "float64"]).columns:
            cleaned[col] = cleaned[col].round(2)
        return json.loads(cleaned.to_json(orient="records"))

    summary = {
        "executive_kpis": {
            "total_sales": round(total_sales, 2),
            "total_profit": round(total_profit, 2),
            "total_estimated_cost": round(total_cost, 2),
            "profit_margin_pct": _margin_pct(total_profit, total_sales),
            "total_orders": total_orders,
            "total_line_items": total_line_items,
            "unique_customers": unique_customers,
            "repeat_customers": repeat_customers,
            "repeat_customer_rate_pct": round(repeat_customers * 100.0 / unique_customers, 2),
            "total_units_sold": total_units,
            "avg_order_value": round(total_sales / total_orders, 2),
            "avg_profit_per_order": round(total_profit / total_orders, 2),
            "avg_discount_pct": round(float(df["discount"].mean() * 100.0), 2),
            "avg_ship_days": round(float(df["ship_days"].mean()), 2),
            "returned_orders": returned_orders,
            "order_return_rate_pct": return_rate_pct,
            "loss_making_line_items": int(len(loss_lines_df)),
            "loss_making_line_rate_pct": round(len(loss_lines_df) * 100.0 / total_line_items, 2),
            "gross_loss_on_unprofitable_lines": round(float(loss_lines_df["profit"].sum()), 2),
            "loss_making_products_count": int(len(loss_products_df)),
            "discount_profit_pearson_r": round(discount_profit_corr, 4),
            "discount_margin_pearson_r": round(discount_margin_corr, 4),
            "customers_for_80pct_sales": cust_for_80_pct,
            "pct_customers_for_80pct_sales": round(cust_for_80_pct * 100.0 / unique_customers, 2),
            "top_20pct_customers_sales_share_pct": top_20_sales_share,
        },
        "yearly_performance": _records(yearly),
        "quarterly_seasonality": _records(quarter_df),
        "category_performance": _records(category_df),
        "subcategory_performance": _records(subcat_df),
        "regional_performance": _records(region_df),
        "top_10_states_by_profit": _records(state_df.head(10)),
        "bottom_10_states_by_profit": _records(state_df.tail(10).sort_values("profit")),
        "segment_performance": _records(segment_df),
        "ship_mode_performance": _records(ship_df),
        "discount_band_impact": _records(discount_band_df),
        "top_10_loss_making_products": _records(loss_products_df.head(10)),
        "top_10_customers_by_sales": _records(cust_agg.head(10)),
    }

    KPI_SUMMARY_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    result = analyze_kpis()
    print(json.dumps(result["executive_kpis"], indent=2))
