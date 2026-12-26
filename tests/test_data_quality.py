"""Data quality and cleaning verification tests."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = PROJECT_ROOT / "data" / "raw" / "sample_superstore_raw.csv"
CLEAN_CSV = PROJECT_ROOT / "data" / "processed" / "superstore_clean.csv"
CLEANING_REPORT = PROJECT_ROOT / "data" / "processed" / "cleaning_report.json"


def test_raw_and_clean_files_exist() -> None:
    assert RAW_CSV.exists() and RAW_CSV.stat().st_size > 100_000
    assert CLEAN_CSV.exists() and CLEAN_CSV.stat().st_size > 100_000
    assert CLEANING_REPORT.exists()


def test_clean_dataset_has_no_nulls_or_exact_duplicates() -> None:
    df = pd.read_csv(CLEAN_CSV, dtype={"postal_code": str})
    assert len(df) == 9993
    assert int(df.isna().sum().sum()) == 0

    business_cols = [c for c in df.columns if c != "row_id"]
    assert int(df.duplicated(subset=business_cols).sum()) == 0
    assert int(df["row_id"].duplicated().sum()) == 0


def test_postal_code_formatting_and_burlington_repair() -> None:
    df = pd.read_csv(CLEAN_CSV, dtype={"postal_code": str})
    assert (df["postal_code"].str.len() == 5).all()
    burlington = df[(df["city"] == "Burlington") & (df["state"] == "Vermont")]
    assert len(burlington) == 11
    assert (burlington["postal_code"] == "05401").all()


def test_numeric_and_temporal_domain_invariants() -> None:
    df = pd.read_csv(CLEAN_CSV, dtype={"postal_code": str})
    order_dt = pd.to_datetime(df["order_date"])
    ship_dt = pd.to_datetime(df["ship_date"])

    assert (ship_dt >= order_dt).all()
    assert (df["ship_days"] >= 0).all()
    assert (df["sales"] > 0).all()
    assert (df["quantity"] >= 1).all()
    assert ((df["discount"] >= 0.0) & (df["discount"] <= 1.0)).all()
    assert (df["order_date"].min() == "2015-01-03")
    assert (df["order_date"].max() == "2018-12-30")


def test_cleaning_audit_report_consistency() -> None:
    report = json.loads(CLEANING_REPORT.read_text(encoding="utf-8"))
    assert report["raw_csv_total_rows"] == 10800
    assert report["raw_orders_rows"] == 9994
    assert report["exact_duplicate_orders_removed"] == 1
    assert report["clean_orders_rows"] == 9993
    assert report["missing_postal_codes_imputed"] == 11
    assert report["missing_postal_codes_remaining"] == 0
    assert report["embedded_unique_returned_orders"] == 296
