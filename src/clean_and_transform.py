"""Clean, validate, and engineer analytical features for the Superstore dataset.

Handles the multi-section raw CSV structure (Orders, People/Managers, Returns),
repairs missing Burlington VT postal codes, removes exact duplicate line items,
standardizes column names/types, and outputs processed CSVs + an audit report.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_CSV_PATH = PROJECT_ROOT / "data" / "raw" / "sample_superstore_raw.csv"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
CLEAN_CSV_PATH = PROCESSED_DIR / "superstore_clean.csv"
MANAGERS_CSV_PATH = PROCESSED_DIR / "superstore_managers.csv"
RETURNS_CSV_PATH = PROCESSED_DIR / "superstore_returns.csv"
CLEANING_REPORT_PATH = PROCESSED_DIR / "cleaning_report.json"

BURLINGTON_VT_POSTAL_CODE = "05401"


def _split_raw_sections(
    raw_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split concatenated Orders, People, and Returns sections dynamically."""
    row_id_series = raw_df["Row ID"].astype(str).str.strip()

    person_headers = raw_df.index[row_id_series == "Person"].tolist()
    returned_headers = raw_df.index[row_id_series == "Returned"].tolist()

    orders_end = person_headers[0] if person_headers else len(raw_df)
    orders_df = raw_df.iloc[:orders_end].copy()
    orders_df = orders_df[orders_df["Order Date"].notna()].copy()

    if person_headers:
        p_start = person_headers[0] + 1
        p_end = returned_headers[0] if returned_headers else len(raw_df)
        managers_df = (
            raw_df.iloc[p_start:p_end][["Row ID", "Order ID"]]
            .dropna()
            .rename(columns={"Row ID": "regional_manager", "Order ID": "region"})
            .copy()
        )
        managers_df["regional_manager"] = managers_df["regional_manager"].astype(str).str.strip()
        managers_df["region"] = managers_df["region"].astype(str).str.strip()
        managers_df = managers_df.drop_duplicates(subset=["region"]).reset_index(drop=True)
    else:
        managers_df = pd.DataFrame(columns=["regional_manager", "region"])

    if returned_headers:
        r_start = returned_headers[0] + 1
        returns_df = (
            raw_df.iloc[r_start:][["Row ID", "Order ID"]]
            .dropna()
            .rename(columns={"Row ID": "returned_flag", "Order ID": "order_id"})
            .copy()
        )
        returns_df["returned_flag"] = returns_df["returned_flag"].astype(str).str.strip()
        returns_df["order_id"] = returns_df["order_id"].astype(str).str.strip()
        returns_df = (
            returns_df[returns_df["returned_flag"].str.lower() == "yes"][["order_id"]]
            .drop_duplicates()
            .reset_index(drop=True)
        )
    else:
        returns_df = pd.DataFrame(columns=["order_id"])

    return orders_df, managers_df, returns_df


def _assign_discount_band(discount: float) -> str:
    if discount <= 0.0:
        return "No Discount (0%)"
    if discount <= 0.15:
        return "Low (1%-15%)"
    if discount <= 0.30:
        return "Moderate (16%-30%)"
    return "High (>30%)"


def clean_and_transform() -> dict[str, object]:
    """Execute end-to-end cleaning, imputation, deduplication, and feature engineering."""
    if not RAW_CSV_PATH.exists():
        raise FileNotFoundError(
            f"Raw dataset missing at {RAW_CSV_PATH}. Run src/fetch_data.py first."
        )

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    raw_df = pd.read_csv(RAW_CSV_PATH, dtype={"Row ID": str, "Postal Code": str})
    raw_total_rows = int(len(raw_df))

    orders_df, managers_df, returns_df = _split_raw_sections(raw_df)
    raw_orders_rows = int(len(orders_df))

    # Standardize column names to snake_case for SQL/Python interoperability
    orders_df = orders_df.rename(
        columns={
            "Row ID": "row_id",
            "Order ID": "order_id",
            "Order Date": "order_date",
            "Ship Date": "ship_date",
            "Ship Mode": "ship_mode",
            "Customer ID": "customer_id",
            "Customer Name": "customer_name",
            "Segment": "segment",
            "Country": "country",
            "City": "city",
            "State": "state",
            "Postal Code": "postal_code",
            "Region": "region",
            "Product ID": "product_id",
            "Category": "category",
            "Sub-Category": "sub_category",
            "Product Name": "product_name",
            "Sales": "sales",
            "Quantity": "quantity",
            "Discount": "discount",
            "Profit": "profit",
        }
    )

    # Trim whitespace on text columns
    text_cols = [
        "order_id",
        "ship_mode",
        "customer_id",
        "customer_name",
        "segment",
        "country",
        "city",
        "state",
        "region",
        "product_id",
        "category",
        "sub_category",
        "product_name",
    ]
    for col in text_cols:
        orders_df[col] = orders_df[col].astype(str).str.strip()

    orders_df["row_id"] = pd.to_numeric(orders_df["row_id"], errors="raise").astype(int)

    # Parse dates and enforce temporal validity
    orders_df["order_date"] = pd.to_datetime(orders_df["order_date"], format="mixed")
    orders_df["ship_date"] = pd.to_datetime(orders_df["ship_date"], format="mixed")
    invalid_ship_dates = int((orders_df["ship_date"] < orders_df["order_date"]).sum())
    if invalid_ship_dates > 0:
        raise ValueError(f"Found {invalid_ship_dates} rows where ship_date < order_date.")

    # Repair missing Postal Code (Burlington, VT) and preserve 5-digit zero-padding
    missing_postal_before = int(orders_df["postal_code"].isna().sum())
    orders_df["postal_code"] = (
        orders_df["postal_code"]
        .astype("string")
        .str.replace(r"\.0$", "", regex=True)
        .str.strip()
    )
    burlington_mask = (
        orders_df["postal_code"].isna()
        & (orders_df["city"] == "Burlington")
        & (orders_df["state"] == "Vermont")
    )
    orders_df.loc[burlington_mask, "postal_code"] = BURLINGTON_VT_POSTAL_CODE
    orders_df["postal_code"] = orders_df["postal_code"].str.zfill(5)
    missing_postal_after = int(orders_df["postal_code"].isna().sum())

    # Remove exact duplicate business rows (excluding synthetic row_id)
    business_cols = [c for c in orders_df.columns if c != "row_id"]
    exact_dupes_removed = int(orders_df.duplicated(subset=business_cols, keep="first").sum())
    orders_df = (
        orders_df.drop_duplicates(subset=business_cols, keep="first")
        .sort_values("row_id")
        .reset_index(drop=True)
    )

    # Numeric enforcement
    orders_df["sales"] = pd.to_numeric(orders_df["sales"], errors="raise").round(4)
    orders_df["quantity"] = pd.to_numeric(orders_df["quantity"], errors="raise").astype(int)
    orders_df["discount"] = pd.to_numeric(orders_df["discount"], errors="raise").round(4)
    orders_df["profit"] = pd.to_numeric(orders_df["profit"], errors="raise").round(4)

    # Join Regional Manager & Returned Order flags
    if not managers_df.empty:
        orders_df = orders_df.merge(managers_df, on="region", how="left")
    else:
        orders_df["regional_manager"] = "Unassigned"

    returned_order_ids = set(returns_df["order_id"].tolist())
    orders_df["is_returned"] = orders_df["order_id"].isin(returned_order_ids).astype(int)
    orders_df["returned_status"] = np.where(orders_df["is_returned"] == 1, "Returned", "Not Returned")

    # Feature engineering
    orders_df["order_year"] = orders_df["order_date"].dt.year
    orders_df["order_quarter"] = orders_df["order_date"].dt.quarter
    orders_df["order_month"] = orders_df["order_date"].dt.month
    orders_df["order_month_name"] = orders_df["order_date"].dt.strftime("%b")
    orders_df["order_year_month"] = orders_df["order_date"].dt.strftime("%Y-%m")
    orders_df["ship_days"] = (orders_df["ship_date"] - orders_df["order_date"]).dt.days
    orders_df["unit_price"] = (orders_df["sales"] / orders_df["quantity"]).round(4)
    orders_df["estimated_cost"] = (orders_df["sales"] - orders_df["profit"]).round(4)
    orders_df["profit_margin_pct"] = np.where(
        orders_df["sales"] > 0,
        (orders_df["profit"] / orders_df["sales"]) * 100.0,
        0.0,
    ).round(2)
    orders_df["discount_band"] = orders_df["discount"].map(_assign_discount_band)
    orders_df["is_profitable"] = (orders_df["profit"] > 0).astype(int)

    # Format dates cleanly as ISO YYYY-MM-DD for CSV & SQLite compatibility
    orders_df["order_date"] = orders_df["order_date"].dt.strftime("%Y-%m-%d")
    orders_df["ship_date"] = orders_df["ship_date"].dt.strftime("%Y-%m-%d")

    # Persist cleaned outputs
    orders_df.to_csv(CLEAN_CSV_PATH, index=False, encoding="utf-8")
    managers_df.to_csv(MANAGERS_CSV_PATH, index=False, encoding="utf-8")
    returns_df.to_csv(RETURNS_CSV_PATH, index=False, encoding="utf-8")

    audit_report = {
        "raw_csv_total_rows": raw_total_rows,
        "raw_orders_rows": raw_orders_rows,
        "embedded_people_rows": int(len(managers_df)),
        "embedded_unique_returned_orders": int(len(returns_df)),
        "missing_postal_codes_imputed": missing_postal_before,
        "missing_postal_codes_remaining": missing_postal_after,
        "exact_duplicate_orders_removed": exact_dupes_removed,
        "clean_orders_rows": int(len(orders_df)),
        "clean_columns_count": int(len(orders_df.columns)),
        "null_values_in_clean_orders": int(orders_df.isna().sum().sum()),
        "date_range_start": str(orders_df["order_date"].min()),
        "date_range_end": str(orders_df["order_date"].max()),
        "multi_name_product_ids_count": int(
            (orders_df.groupby("product_id")["product_name"].nunique() > 1).sum()
        ),
        "unique_product_records": int(
            len(orders_df[["product_id", "product_name"]].drop_duplicates())
        ),
        "unique_geography_records": int(
            len(orders_df[["country", "region", "state", "city", "postal_code"]].drop_duplicates())
        ),
        "unique_customers": int(orders_df["customer_id"].nunique()),
        "unique_orders": int(orders_df["order_id"].nunique()),
    }
    CLEANING_REPORT_PATH.write_text(json.dumps(audit_report, indent=2), encoding="utf-8")
    return audit_report


if __name__ == "__main__":
    report = clean_and_transform()
    print(json.dumps(report, indent=2))
