"""
Python ETL & Data Cleaning Pipeline for Market Basket Analysis.

Transforms raw POS/e-commerce basket lines (`data/raw/raw_retail_baskets.csv`) into
a governed Star Schema in `data/curated/`:
  - dim_date.csv
  - dim_product.csv
  - dim_store.csv
  - fact_baskets.csv        (grain: 1 row per valid basket, incl. single-item baskets)
  - fact_basket_items.csv   (grain: 1 row per unique (basket_key, product_key))
  - quarantined_raw_lines.csv (audit trail of excluded invalid/void/missing-key rows)
  - reports/etl_audit_summary.json

Key Edge Cases Handled:
1. Invalid/Void/Zero-or-Negative Quantity/Missing-ID lines quarantined with reason codes.
2. Exact duplicate POS retry rows removed prior to aggregation.
3. Repeated product lines within the same basket aggregated into a single
   `(basket_key, product_key)` row so co-occurrence counts are never inflated.
4. Product name whitespace/casing variants normalized against the canonical catalog.
5. Single-item baskets preserved in FACT_BASKETS & FACT_BASKET_ITEMS (`is_single_item_basket = 'Y'`).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

from config import DATA_CURATED_DIR, DATA_RAW_DIR, REPORTS_DIR
from generate_raw_baskets import CATALOG, STORES


def _normalize_whitespace(value: object) -> str:
    if pd.isna(value):
        return ""
    return re.sub(r"\s+", " ", str(value).strip())


def run_etl() -> dict[str, object]:
    DATA_CURATED_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    raw_path = DATA_RAW_DIR / "raw_retail_baskets.csv"
    df_raw = pd.read_csv(raw_path, dtype={"basket_id": str, "product_id": str, "store_id": str})
    raw_row_count = int(len(df_raw))

    # Build canonical dimensions first
    dim_product = pd.DataFrame(
        CATALOG,
        columns=[
            "product_id",
            "product_name",
            "category_name",
            "department_name",
            "unit_price",
            "is_rare_item",
        ],
    )
    dim_product.insert(0, "product_key", range(1, len(dim_product) + 1))

    dim_store = pd.DataFrame(
        [(s[0], s[1], s[2], s[3]) for s in STORES],
        columns=["store_id", "store_name", "region", "channel"],
    )
    dim_store.insert(0, "store_key", range(1, len(dim_store) + 1))

    valid_product_ids = set(dim_product["product_id"])
    valid_store_ids = set(dim_store["store_id"])

    # Normalize raw text fields for inspection
    df = df_raw.copy()
    df["basket_id"] = df["basket_id"].fillna("").map(_normalize_whitespace)
    df["product_id"] = df["product_id"].fillna("").map(_normalize_whitespace)
    df["store_id"] = df["store_id"].fillna("").map(_normalize_whitespace)
    df["product_name_clean_raw"] = df["product_name_raw"].map(_normalize_whitespace)
    df["line_status_clean"] = df["line_status"].fillna("").str.strip().str.upper()
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(0)
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce").fillna(0.0)

    # Identify invalid / void / corrupted rows and quarantine them
    reasons = []
    for row in df.itertuples(index=False):
        if not row.basket_id:
            reasons.append("MISSING_BASKET_ID")
        elif not row.product_id or row.product_id not in valid_product_ids:
            reasons.append("MISSING_OR_UNKNOWN_PRODUCT_ID")
        elif row.store_id not in valid_store_ids:
            reasons.append("UNKNOWN_STORE_ID")
        elif row.line_status_clean != "COMPLETED":
            reasons.append(f"NON_COMPLETED_STATUS_{row.line_status_clean}")
        elif row.quantity <= 0:
            reasons.append("NON_POSITIVE_QUANTITY")
        elif row.unit_price <= 0:
            reasons.append("NON_POSITIVE_PRICE")
        else:
            reasons.append("")

    df["quarantine_reason"] = reasons
    df_quarantined = df[df["quarantine_reason"] != ""].copy()
    df_valid = df[df["quarantine_reason"] == ""].copy()

    quarantined_count = int(len(df_quarantined))
    df_quarantined[
        [
            "raw_line_id",
            "basket_id",
            "line_number",
            "txn_timestamp",
            "store_id",
            "product_id",
            "product_name_raw",
            "quantity",
            "unit_price",
            "line_status",
            "quarantine_reason",
        ]
    ].to_csv(DATA_CURATED_DIR / "quarantined_raw_lines.csv", index=False)

    # Track text normalization corrections before canonical lookup
    df_valid = df_valid.merge(
        dim_product[["product_key", "product_id", "product_name", "unit_price"]].rename(
            columns={"unit_price": "catalog_unit_price"}
        ),
        on="product_id",
        how="left",
    )
    text_normalized_count = int((df_valid["product_name_raw"].fillna("") != df_valid["product_name"]).sum())

    # Step 2: Remove exact duplicate POS feed rows (same basket_id, line_number, product_id, quantity, status)
    before_exact_dedup = len(df_valid)
    df_valid = df_valid.drop_duplicates(
        subset=["basket_id", "line_number", "product_id", "quantity", "unit_price", "line_status_clean"],
        keep="first",
    ).copy()
    exact_duplicates_removed = int(before_exact_dedup - len(df_valid))

    # Step 3: Aggregate repeated product lines within the same basket
    # Grain becomes strictly 1 row per unique (basket_id, product_id)
    df_valid["line_revenue"] = (df_valid["quantity"] * df_valid["unit_price"]).round(2)
    df_valid["txn_dt"] = pd.to_datetime(df_valid["txn_timestamp"])

    before_basket_agg = len(df_valid)
    df_items_agg = (
        df_valid.groupby(["basket_id", "product_key", "product_id"], as_index=False)
        .agg(
            store_id=("store_id", "first"),
            txn_dt=("txn_dt", "min"),
            quantity=("quantity", "sum"),
            line_revenue=("line_revenue", "sum"),
            merged_raw_lines=("raw_line_id", "count"),
        )
        .sort_values(["txn_dt", "basket_id", "product_key"])
        .reset_index(drop=True)
    )
    df_items_agg["quantity"] = df_items_agg["quantity"].astype(int)
    df_items_agg["line_revenue"] = df_items_agg["line_revenue"].round(2)
    repeated_lines_merged = int(before_basket_agg - len(df_items_agg))
    baskets_with_merged_lines = int(df_items_agg.loc[df_items_agg["merged_raw_lines"] > 1, "basket_id"].nunique())

    # Build DIM_DATE covering full date range (2025-07-01 .. 2025-12-31)
    all_dates = pd.date_range("2025-07-01", "2025-12-31", freq="D")
    dim_date = pd.DataFrame({"full_date": all_dates})
    dim_date["date_key"] = dim_date["full_date"].dt.strftime("%Y%m%d").astype(int)
    dim_date["year_num"] = dim_date["full_date"].dt.year
    dim_date["quarter_num"] = dim_date["full_date"].dt.quarter
    dim_date["month_num"] = dim_date["full_date"].dt.month
    dim_date["month_name"] = dim_date["full_date"].dt.month_name()
    dim_date["year_month"] = dim_date["full_date"].dt.strftime("%Y-%m")
    dim_date["day_of_month"] = dim_date["full_date"].dt.day
    dim_date["day_of_week"] = dim_date["full_date"].dt.day_of_week + 1
    dim_date["day_name"] = dim_date["full_date"].dt.day_name()
    dim_date["is_weekend"] = dim_date["day_of_week"].isin([6, 7]).map({True: "Y", False: "N"})
    dim_date["full_date"] = dim_date["full_date"].dt.strftime("%Y-%m-%d")
    dim_date = dim_date[
        [
            "date_key",
            "full_date",
            "year_num",
            "quarter_num",
            "month_num",
            "month_name",
            "year_month",
            "day_of_month",
            "day_of_week",
            "day_name",
            "is_weekend",
        ]
    ]

    # Attach store_key and date_key
    df_items_agg = df_items_agg.merge(dim_store[["store_key", "store_id"]], on="store_id", how="left")
    df_items_agg["date_key"] = df_items_agg["txn_dt"].dt.strftime("%Y%m%d").astype(int)
    df_items_agg["year_month"] = df_items_agg["txn_dt"].dt.strftime("%Y-%m")

    # Build FACT_BASKETS (1 row per valid basket, including single-item baskets)
    fact_baskets = (
        df_items_agg.groupby("basket_id", as_index=False)
        .agg(
            date_key=("date_key", "first"),
            store_key=("store_key", "first"),
            year_month=("year_month", "first"),
            txn_dt=("txn_dt", "min"),
            distinct_item_count=("product_key", "nunique"),
            total_units=("quantity", "sum"),
            basket_revenue=("line_revenue", "sum"),
        )
        .sort_values(["txn_dt", "basket_id"])
        .reset_index(drop=True)
    )
    fact_baskets.insert(0, "basket_key", range(1, len(fact_baskets) + 1))
    fact_baskets["txn_timestamp"] = fact_baskets["txn_dt"].dt.strftime("%Y-%m-%d %H:%M:%S")
    fact_baskets["basket_revenue"] = fact_baskets["basket_revenue"].round(2)
    fact_baskets["is_single_item_basket"] = (fact_baskets["distinct_item_count"] == 1).map({True: "Y", False: "N"})
    fact_baskets = fact_baskets[
        [
            "basket_key",
            "basket_id",
            "date_key",
            "store_key",
            "year_month",
            "txn_timestamp",
            "distinct_item_count",
            "total_units",
            "basket_revenue",
            "is_single_item_basket",
        ]
    ]

    # Build FACT_BASKET_ITEMS
    fact_basket_items = df_items_agg.merge(fact_baskets[["basket_key", "basket_id"]], on="basket_id", how="left")
    fact_basket_items = fact_basket_items.sort_values(["basket_key", "product_key"]).reset_index(drop=True)
    fact_basket_items.insert(0, "basket_item_key", range(1, len(fact_basket_items) + 1))
    fact_basket_items = fact_basket_items[
        [
            "basket_item_key",
            "basket_key",
            "product_key",
            "date_key",
            "store_key",
            "basket_id",
            "product_id",
            "quantity",
            "line_revenue",
            "merged_raw_lines",
        ]
    ]

    # Save curated Star Schema CSVs
    dim_date.to_csv(DATA_CURATED_DIR / "dim_date.csv", index=False)
    dim_product.to_csv(DATA_CURATED_DIR / "dim_product.csv", index=False)
    dim_store.to_csv(DATA_CURATED_DIR / "dim_store.csv", index=False)
    fact_baskets.to_csv(DATA_CURATED_DIR / "fact_baskets.csv", index=False)
    fact_basket_items.to_csv(DATA_CURATED_DIR / "fact_basket_items.csv", index=False)

    single_item_baskets = int((fact_baskets["is_single_item_basket"] == "Y").sum())
    multi_item_baskets = int((fact_baskets["is_single_item_basket"] == "N").sum())

    quarantine_breakdown = (
        df_quarantined["quarantine_reason"].value_counts().to_dict() if not df_quarantined.empty else {}
    )

    audit = {
        "raw_lines_ingested": raw_row_count,
        "quarantined_invalid_lines": quarantined_count,
        "quarantine_reason_breakdown": quarantine_breakdown,
        "valid_lines_post_quarantine": before_exact_dedup,
        "exact_duplicate_lines_removed": exact_duplicates_removed,
        "lines_after_exact_dedup": before_basket_agg,
        "repeated_basket_product_lines_merged": repeated_lines_merged,
        "baskets_with_merged_duplicate_skus": baskets_with_merged_lines,
        "text_labels_normalized": text_normalized_count,
        "curated_fact_basket_items_rows": int(len(fact_basket_items)),
        "total_valid_baskets": int(len(fact_baskets)),
        "single_item_baskets": single_item_baskets,
        "multi_item_baskets": multi_item_baskets,
        "single_item_basket_pct": round(single_item_baskets / len(fact_baskets) * 100, 2),
        "distinct_products_active": int(fact_basket_items["product_key"].nunique()),
        "total_units_sold": int(fact_baskets["total_units"].sum()),
        "total_revenue_usd": round(float(fact_baskets["basket_revenue"].sum()), 2),
        "avg_distinct_items_per_basket": round(float(fact_baskets["distinct_item_count"].mean()), 3),
    }

    with open(REPORTS_DIR / "etl_audit_summary.json", "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2)

    print("ETL completed successfully:")
    for k, v in audit.items():
        print(f"  - {k}: {v}")
    return audit


if __name__ == "__main__":
    run_etl()
