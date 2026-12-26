"""Collect and verify the public Sample Superstore retail dataset.

Downloads the raw CSV from a legitimate public mirror, verifies schema
integrity, computes a SHA-256 checksum, and writes provenance metadata.
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
RAW_CSV_PATH = RAW_DIR / "sample_superstore_raw.csv"
METADATA_PATH = RAW_DIR / "DATASET_METADATA.json"

SOURCE_URLS = [
    "https://raw.githubusercontent.com/leonism/sample-superstore/master/data/superstore.csv",
    "https://huggingface.co/s-a-n-08/superstoredataset1/resolve/main/Sample%20-%20Superstore.csv",
]

EXPECTED_COLUMNS = [
    "Row ID",
    "Order ID",
    "Order Date",
    "Ship Date",
    "Ship Mode",
    "Customer ID",
    "Customer Name",
    "Segment",
    "Country",
    "City",
    "State",
    "Postal Code",
    "Region",
    "Product ID",
    "Category",
    "Sub-Category",
    "Product Name",
    "Sales",
    "Quantity",
    "Discount",
    "Profit",
]


def _download_bytes(url: str, timeout: int = 30) -> bytes:
    request = Request(url, headers={"User-Agent": "RetailSalesProfitAnalysis/1.0"})
    with urlopen(request, timeout=timeout) as response:
        status = getattr(response, "status", 200)
        if status != 200:
            raise RuntimeError(f"Unexpected HTTP status {status} from {url}")
        return response.read()


def _detect_and_read_csv(path: Path) -> tuple[pd.DataFrame, str]:
    last_error: Exception | None = None
    for encoding in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
        try:
            df = pd.read_csv(path, encoding=encoding)
            return df, encoding
        except UnicodeDecodeError as exc:
            last_error = exc
    raise RuntimeError(f"Unable to decode CSV {path}: {last_error}")


def collect_dataset(force: bool = False) -> dict[str, object]:
    """Download and verify the public Sample Superstore CSV dataset."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    used_url: str | None = None
    if RAW_CSV_PATH.exists() and RAW_CSV_PATH.stat().st_size > 0 and not force:
        used_url = "local_existing_raw_file"
    else:
        errors: list[str] = []
        for url in SOURCE_URLS:
            try:
                payload = _download_bytes(url)
                if len(payload) < 1024:
                    raise RuntimeError(f"Downloaded payload too small ({len(payload)} bytes)")
                RAW_CSV_PATH.write_bytes(payload)
                used_url = url
                break
            except (URLError, RuntimeError, OSError) as exc:
                errors.append(f"{url}: {exc}")
        if used_url is None:
            raise RuntimeError(
                "Failed to download Sample Superstore dataset from all mirrors:\n"
                + "\n".join(errors)
            )

    df, encoding = _detect_and_read_csv(RAW_CSV_PATH)
    missing_cols = [col for col in EXPECTED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Dataset missing expected columns: {missing_cols}")

    sha256 = hashlib.sha256(RAW_CSV_PATH.read_bytes()).hexdigest()
    metadata = {
        "dataset_name": "Sample - Superstore (US Retail Transactions)",
        "original_publisher": "Tableau (Salesforce) Public Sample Data",
        "source_url": used_url,
        "mirror_urls": SOURCE_URLS,
        "license_note": "Public educational/demonstration dataset distributed by Tableau for BI & analytics training.",
        "raw_file": str(RAW_CSV_PATH.relative_to(PROJECT_ROOT)).replace("\\", "/"),
        "encoding_detected": encoding,
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "columns": list(df.columns),
        "sha256": sha256,
        "collected_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    METADATA_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


if __name__ == "__main__":
    force_flag = "--force" in sys.argv
    info = collect_dataset(force=force_flag)
    print(json.dumps(info, indent=2))
