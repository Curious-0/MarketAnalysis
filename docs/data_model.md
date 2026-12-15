# Star Schema & Pipeline Architecture

## 1. End-to-End Pipeline Flow

```mermaid
flowchart LR
    A["Raw Retail Basket CSV<br/>(Duplicates, Split Lines, Void Txns,<br/>Single-Item Baskets, Rare SKUs)"] --> B["Python Cleaning & ETL<br/>(Deduplicate, Normalize SKUs,<br/>Aggregate Basket-Product Grain)"]
    B --> C["Curated Star Schema CSVs<br/>(DIM_DATE, DIM_PRODUCT, DIM_STORE,<br/>FACT_BASKETS, FACT_BASKET_ITEMS)"]
    C --> D["Python Association Mining<br/>(Support, Directional Confidence, Lift)"]
    C --> E["Oracle SQL Star Schema<br/>(DDL, SQL*Loader, Self-Join Views)"]
    D --> F["Python vs. SQL Verification<br/>(Exact Pair-Count & Metric Audit)"]
    E --> F
    F --> G["Power BI Blueprint (.pbix Guide)<br/>& Standalone HTML Dashboard"]
```

---

## 2. Dimensional Star Schema Diagram

The warehouse centers on two complementary fact tables:
- **`FACT_BASKETS`** at **1 row per valid basket** (preserves single-item baskets for accurate support denominators $N$).
- **`FACT_BASKET_ITEMS`** at **1 row per unique `(basket_key, product_key)`** (guarantees binary basket incidence and eliminates duplicate-line co-occurrence inflation).

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_BASKETS : "date_key"
    DIM_STORE ||--o{ FACT_BASKETS : "store_key"
    FACT_BASKETS ||--|{ FACT_BASKET_ITEMS : "basket_key"
    DIM_PRODUCT ||--o{ FACT_BASKET_ITEMS : "product_key"
    DIM_DATE ||--o{ FACT_BASKET_ITEMS : "date_key"
    DIM_STORE ||--o{ FACT_BASKET_ITEMS : "store_key"

    DIM_DATE {
        NUMBER date_key PK
        DATE full_date
        NUMBER year_num
        NUMBER quarter_num
        NUMBER month_num
        VARCHAR2 month_name
        VARCHAR2 year_month
        NUMBER day_of_month
        NUMBER day_of_week
        VARCHAR2 day_name
        CHAR is_weekend
    }

    DIM_PRODUCT {
        NUMBER product_key PK
        VARCHAR2 product_id UK
        VARCHAR2 product_name UK
        VARCHAR2 category_name
        VARCHAR2 department_name
        NUMBER unit_price
        CHAR is_rare_item
    }

    DIM_STORE {
        NUMBER store_key PK
        VARCHAR2 store_id UK
        VARCHAR2 store_name
        VARCHAR2 region
        VARCHAR2 channel
    }

    FACT_BASKETS {
        NUMBER basket_key PK
        VARCHAR2 basket_id UK
        NUMBER date_key FK
        NUMBER store_key FK
        VARCHAR2 year_month
        TIMESTAMP txn_timestamp
        NUMBER distinct_item_count
        NUMBER total_units
        NUMBER basket_revenue
        CHAR is_single_item_basket
    }

    FACT_BASKET_ITEMS {
        NUMBER basket_item_key PK
        NUMBER basket_key FK
        NUMBER product_key FK
        NUMBER date_key FK
        NUMBER store_key FK
        NUMBER quantity
        NUMBER line_revenue
        NUMBER merged_raw_lines
    }
```

> A high-resolution rendered diagram is generated at [star_schema_diagram.png](images/star_schema_diagram.png) by `src/generate_visuals.py`.

---

## 3. Why This Model Prevents Market Basket Analysis Bugs

1. **Enforced Uniqueness (`UK_BASKET_ITEM_UNIQ` on `(basket_key, product_key)`)**:
   - In Oracle and Python, `FACT_BASKET_ITEMS` cannot hold two rows for the same product inside the same basket. Even if a customer scans two cartons of `Whole Milk` on separate receipt lines, the ETL aggregates them (`merged_raw_lines = 2`, `quantity = 2`), so self-joins never inflate co-occurrence counts.
2. **Strict Non-Symmetric Self-Join Predicate (`a.product_key < b.product_key`)**:
   - Prevents self-pairs `(Milk, Milk)` where `a.product_key = b.product_key`.
   - Prevents double-counting unordered pairs as both `(Milk, Bread)` and `(Bread, Milk)` in pair-level totals.
   - Directional confidence (`A -> B` vs. `B -> A`) is then derived cleanly in `VW_DIRECTIONAL_RULES` by emitting both orientations with each side's distinct `antecedent_baskets` denominator.
3. **Separated Basket Header (`FACT_BASKETS`)**:
   - Single-item baskets (`distinct_item_count = 1`) remain in `FACT_BASKETS` so `SELECT COUNT(*) FROM FACT_BASKETS` yields the exact support denominator $N$, while naturally producing `0` rows in the `FACT_BASKET_ITEMS` self-join.
