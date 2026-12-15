"""
Exports deterministic Oracle SQL INSERT statements for DIM_DATE, DIM_PRODUCT,
and DIM_STORE (`sql/oracle/02b_seed_dimensions.sql`) so dimension tables can
be seeded directly in SQL*Plus / SQL Developer before loading fact CSVs.
"""

from __future__ import annotations

import pandas as pd

from config import DATA_CURATED_DIR, SQL_ORACLE_DIR


def _sql_str(val: object) -> str:
    return "'" + str(val).replace("'", "''") + "'"


def export_seed_sql() -> None:
    SQL_ORACLE_DIR.mkdir(parents=True, exist_ok=True)
    dim_date = pd.read_csv(DATA_CURATED_DIR / "dim_date.csv")
    dim_prod = pd.read_csv(DATA_CURATED_DIR / "dim_product.csv")
    dim_store = pd.read_csv(DATA_CURATED_DIR / "dim_store.csv")

    lines = [
        "-- ============================================================================",
        "-- 02b_seed_dimensions.sql",
        "-- Auto-generated Oracle INSERT seed script for DIM_DATE, DIM_PRODUCT, DIM_STORE",
        "-- Run after 01_ddl_star_schema.sql",
        "-- ============================================================================",
        "SET DEFINE OFF;",
        "",
        "-- 1. DIM_STORE",
    ]
    for r in dim_store.itertuples(index=False):
        lines.append(
            f"INSERT INTO DIM_STORE (store_key, store_id, store_name, region, channel) "
            f"VALUES ({r.store_key}, {_sql_str(r.store_id)}, {_sql_str(r.store_name)}, {_sql_str(r.region)}, {_sql_str(r.channel)});"
        )

    lines.extend(["", "-- 2. DIM_PRODUCT"])
    for r in dim_prod.itertuples(index=False):
        lines.append(
            f"INSERT INTO DIM_PRODUCT (product_key, product_id, product_name, category_name, department_name, unit_price, is_rare_item) "
            f"VALUES ({r.product_key}, {_sql_str(r.product_id)}, {_sql_str(r.product_name)}, {_sql_str(r.category_name)}, "
            f"{_sql_str(r.department_name)}, {r.unit_price:.2f}, {_sql_str(r.is_rare_item)});"
        )

    lines.extend(["", "-- 3. DIM_DATE"])
    for r in dim_date.itertuples(index=False):
        lines.append(
            f"INSERT INTO DIM_DATE (date_key, full_date, year_num, quarter_num, month_num, month_name, year_month, day_of_month, day_of_week, day_name, is_weekend) "
            f"VALUES ({r.date_key}, TO_DATE({_sql_str(r.full_date)}, 'YYYY-MM-DD'), {r.year_num}, {r.quarter_num}, "
            f"{r.month_num}, {_sql_str(r.month_name)}, {_sql_str(r.year_month)}, {r.day_of_month}, {r.day_of_week}, "
            f"{_sql_str(r.day_name)}, {_sql_str(r.is_weekend)});"
        )

    lines.extend(["", "COMMIT;", ""])
    out_path = SQL_ORACLE_DIR / "02b_seed_dimensions.sql"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Exported Oracle dimension seed SQL: {out_path} ({len(lines)} lines)")


if __name__ == "__main__":
    export_seed_sql()
