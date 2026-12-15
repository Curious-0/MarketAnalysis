-- ============================================================================
-- 02_load_staging_and_star.sql
-- Loads STG_RAW_BASKET_LINES into FACT_BASKETS and FACT_BASKET_ITEMS in Oracle,
-- applying identical cleaning, deduplication, and repeated-SKU aggregation rules.
--
-- Prerequisites:
--   1. Run 01_ddl_star_schema.sql
--   2. Load DIM_DATE, DIM_PRODUCT, DIM_STORE, and STG_RAW_BASKET_LINES via
--      SQL*Loader (see sqlldr/*.ctl) or SQL Developer Import Wizard.
-- ============================================================================

-- Step 1: Populate FACT_BASKETS from cleaned, deduplicated staging lines
INSERT INTO FACT_BASKETS (
    basket_id,
    date_key,
    store_key,
    year_month,
    txn_timestamp,
    distinct_item_count,
    total_units,
    basket_revenue,
    is_single_item_basket
)
WITH cleaned_stg AS (
    SELECT DISTINCT
        TRIM(basket_id)                                   AS basket_id,
        line_number,
        TO_TIMESTAMP(txn_timestamp, 'YYYY-MM-DD HH24:MI:SS') AS txn_ts,
        TRIM(store_id)                                    AS store_id,
        TRIM(product_id)                                  AS product_id,
        quantity,
        unit_price
    FROM STG_RAW_BASKET_LINES
    WHERE TRIM(basket_id) IS NOT NULL
      AND TRIM(product_id) IS NOT NULL
      AND UPPER(TRIM(line_status)) = 'COMPLETED'
      AND quantity > 0
      AND unit_price > 0
),
basket_product_agg AS (
    SELECT
        c.basket_id,
        p.product_key,
        s.store_key,
        MIN(c.txn_ts)                         AS txn_ts,
        SUM(c.quantity)                       AS qty,
        ROUND(SUM(c.quantity * c.unit_price), 2) AS line_rev
    FROM cleaned_stg c
    JOIN DIM_PRODUCT p ON c.product_id = p.product_id
    JOIN DIM_STORE   s ON c.store_id   = s.store_id
    GROUP BY c.basket_id, p.product_key, s.store_key
)
SELECT
    b.basket_id,
    TO_NUMBER(TO_CHAR(MIN(b.txn_ts), 'YYYYMMDD')) AS date_key,
    MIN(b.store_key)                              AS store_key,
    TO_CHAR(MIN(b.txn_ts), 'YYYY-MM')             AS year_month,
    MIN(b.txn_ts)                                 AS txn_timestamp,
    COUNT(DISTINCT b.product_key)                 AS distinct_item_count,
    SUM(b.qty)                                    AS total_units,
    ROUND(SUM(b.line_rev), 2)                     AS basket_revenue,
    CASE WHEN COUNT(DISTINCT b.product_key) = 1 THEN 'Y' ELSE 'N' END AS is_single_item_basket
FROM basket_product_agg b
GROUP BY b.basket_id;

-- Step 2: Populate FACT_BASKET_ITEMS at unique (basket_key, product_key) grain
INSERT INTO FACT_BASKET_ITEMS (
    basket_key,
    product_key,
    date_key,
    store_key,
    basket_id,
    product_id,
    quantity,
    line_revenue,
    merged_raw_lines
)
WITH cleaned_stg AS (
    SELECT DISTINCT
        TRIM(basket_id)   AS basket_id,
        line_number,
        TRIM(product_id)  AS product_id,
        quantity,
        unit_price
    FROM STG_RAW_BASKET_LINES
    WHERE TRIM(basket_id) IS NOT NULL
      AND TRIM(product_id) IS NOT NULL
      AND UPPER(TRIM(line_status)) = 'COMPLETED'
      AND quantity > 0
      AND unit_price > 0
)
SELECT
    fb.basket_key,
    dp.product_key,
    fb.date_key,
    fb.store_key,
    fb.basket_id,
    dp.product_id,
    SUM(c.quantity)                          AS quantity,
    ROUND(SUM(c.quantity * c.unit_price), 2) AS line_revenue,
    COUNT(*)                                 AS merged_raw_lines
FROM cleaned_stg c
JOIN FACT_BASKETS fb ON c.basket_id = fb.basket_id
JOIN DIM_PRODUCT  dp ON c.product_id = dp.product_id
GROUP BY fb.basket_key, dp.product_key, fb.date_key, fb.store_key, fb.basket_id, dp.product_id;

COMMIT;

-- Step 3: Post-Load Grain & Single-Item Basket Sanity Check
SELECT
    (SELECT COUNT(*) FROM FACT_BASKETS)                                            AS total_baskets,
    (SELECT COUNT(*) FROM FACT_BASKETS WHERE is_single_item_basket = 'Y')          AS single_item_baskets,
    (SELECT COUNT(*) FROM FACT_BASKETS WHERE is_single_item_basket = 'N')          AS multi_item_baskets,
    (SELECT COUNT(*) FROM FACT_BASKET_ITEMS)                                       AS fact_basket_item_rows,
    (SELECT COUNT(*) FROM FACT_BASKET_ITEMS WHERE merged_raw_lines > 1)            AS merged_duplicate_sku_rows
FROM DUAL;
