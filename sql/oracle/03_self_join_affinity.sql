-- ============================================================================
-- 03_self_join_affinity.sql
-- Oracle SQL Self-Join Market Basket Affinity Views
-- Computes item support, unordered product pairs (a.product_key < b.product_key),
-- directional confidence (A -> B and B -> A), symmetric lift, and category affinity.
-- ============================================================================

-- 1. Single-Item Support View (Denominator includes single-item baskets)
CREATE OR REPLACE VIEW VW_ITEM_SUPPORT AS
WITH basket_denom AS (
    SELECT COUNT(*) AS total_baskets FROM FACT_BASKETS
),
distinct_items AS (
    SELECT DISTINCT basket_key, product_key
    FROM FACT_BASKET_ITEMS
)
SELECT
    p.product_key,
    p.product_id,
    p.product_name,
    p.category_name,
    p.department_name,
    p.unit_price,
    p.is_rare_item,
    COUNT(di.basket_key)                                        AS basket_count,
    bd.total_baskets                                            AS total_eligible_baskets,
    ROUND(COUNT(di.basket_key) / NULLIF(bd.total_baskets, 0), 8) AS item_support
FROM DIM_PRODUCT p
LEFT JOIN distinct_items di ON p.product_key = di.product_key
CROSS JOIN basket_denom bd
GROUP BY
    p.product_key, p.product_id, p.product_name,
    p.category_name, p.department_name, p.unit_price, p.is_rare_item, bd.total_baskets;

-- 2. Unordered Product-Pair Affinity View via Self-Join
-- Key Guards:
--   * SELECT DISTINCT (basket_key, product_key) prevents duplicate-line inflation
--   * a.product_key < b.product_key prevents self-pairs (A,A) & duplicate (B,A)
--   * Single-item baskets naturally emit 0 pairs while staying in total_baskets
CREATE OR REPLACE VIEW VW_PRODUCT_PAIR_AFFINITY AS
WITH basket_denom AS (
    SELECT COUNT(*) AS total_baskets FROM FACT_BASKETS
),
distinct_items AS (
    SELECT DISTINCT basket_key, product_key
    FROM FACT_BASKET_ITEMS
),
item_counts AS (
    SELECT product_key, COUNT(*) AS item_baskets
    FROM distinct_items
    GROUP BY product_key
),
pair_counts AS (
    SELECT
        a.product_key AS product_a_key,
        b.product_key AS product_b_key,
        COUNT(*)      AS pair_baskets
    FROM distinct_items a
    JOIN distinct_items b
      ON a.basket_key = b.basket_key
     AND a.product_key < b.product_key
    GROUP BY a.product_key, b.product_key
),
active_cfg AS (
    SELECT min_support, min_confidence, min_lift, min_pair_baskets
    FROM CONFIG_MBA_THRESHOLDS
    WHERE is_active = 'Y'
    FETCH FIRST 1 ROW ONLY
)
SELECT
    pa.product_key                                                AS product_a_key,
    pb.product_key                                                AS product_b_key,
    pa.product_id                                                 AS product_a_id,
    pb.product_id                                                 AS product_b_id,
    pa.product_name                                               AS product_a_name,
    pb.product_name                                               AS product_b_name,
    pa.category_name                                              AS category_a,
    pb.category_name                                              AS category_b,
    CASE WHEN pa.is_rare_item = 'Y' OR pb.is_rare_item = 'Y'
         THEN 'Y' ELSE 'N' END                                    AS involves_rare_item,
    bd.total_baskets                                              AS total_eligible_baskets,
    ia.item_baskets                                               AS baskets_a,
    ib.item_baskets                                               AS baskets_b,
    pc.pair_baskets,
    ROUND(ia.item_baskets / NULLIF(bd.total_baskets, 0), 8)       AS support_a,
    ROUND(ib.item_baskets / NULLIF(bd.total_baskets, 0), 8)       AS support_b,
    ROUND(pc.pair_baskets / NULLIF(bd.total_baskets, 0), 8)       AS pair_support,
    ROUND(pc.pair_baskets / NULLIF(ia.item_baskets, 0), 8)        AS conf_a_to_b,
    ROUND(pc.pair_baskets / NULLIF(ib.item_baskets, 0), 8)        AS conf_b_to_a,
    ROUND(
        (pc.pair_baskets / NULLIF(bd.total_baskets, 0))
        / NULLIF((ia.item_baskets / NULLIF(bd.total_baskets, 0)) * (ib.item_baskets / NULLIF(bd.total_baskets, 0)), 0),
        8
    )                                                             AS lift,
    CASE
        WHEN (pc.pair_baskets / bd.total_baskets) >= cfg.min_support
         AND pc.pair_baskets >= cfg.min_pair_baskets
         AND ((pc.pair_baskets / bd.total_baskets)
              / ((ia.item_baskets / bd.total_baskets) * (ib.item_baskets / bd.total_baskets))) >= cfg.min_lift
         AND GREATEST(pc.pair_baskets / ia.item_baskets, pc.pair_baskets / ib.item_baskets) >= cfg.min_confidence
        THEN 'Y'
        ELSE 'N'
    END                                                           AS qualifies_default
FROM pair_counts pc
CROSS JOIN basket_denom bd
CROSS JOIN active_cfg cfg
JOIN DIM_PRODUCT pa ON pc.product_a_key = pa.product_key
JOIN DIM_PRODUCT pb ON pc.product_b_key = pb.product_key
JOIN item_counts ia ON pc.product_a_key = ia.product_key
JOIN item_counts ib ON pc.product_b_key = ib.product_key;

-- 3. Directional Association Rules View (Emits A -> B and B -> A separately)
CREATE OR REPLACE VIEW VW_DIRECTIONAL_RULES AS
WITH active_cfg AS (
    SELECT min_support, min_confidence, min_lift, min_pair_baskets
    FROM CONFIG_MBA_THRESHOLDS
    WHERE is_active = 'Y'
    FETCH FIRST 1 ROW ONLY
),
both_dirs AS (
    SELECT
        product_a_key AS antecedent_key,
        product_b_key AS consequent_key,
        product_a_id  AS antecedent_id,
        product_b_id  AS consequent_id,
        product_a_name AS antecedent_name,
        product_b_name AS consequent_name,
        category_a     AS antecedent_category,
        category_b     AS consequent_category,
        baskets_a      AS antecedent_baskets,
        baskets_b      AS consequent_baskets,
        pair_baskets,
        pair_support,
        conf_a_to_b    AS confidence,
        lift
    FROM VW_PRODUCT_PAIR_AFFINITY
    UNION ALL
    SELECT
        product_b_key AS antecedent_key,
        product_a_key AS consequent_key,
        product_b_id  AS antecedent_id,
        product_a_id  AS consequent_id,
        product_b_name AS antecedent_name,
        product_a_name AS consequent_name,
        category_b     AS antecedent_category,
        category_a     AS consequent_category,
        baskets_b      AS antecedent_baskets,
        baskets_a      AS consequent_baskets,
        pair_baskets,
        pair_support,
        conf_b_to_a    AS confidence,
        lift
    FROM VW_PRODUCT_PAIR_AFFINITY
)
SELECT
    d.*,
    CASE
        WHEN d.pair_support >= cfg.min_support
         AND d.pair_baskets >= cfg.min_pair_baskets
         AND d.confidence   >= cfg.min_confidence
         AND d.lift         >= cfg.min_lift
        THEN 'Y'
        ELSE 'N'
    END AS qualifies_default
FROM both_dirs d
CROSS JOIN active_cfg cfg;

-- 4. Category-Level Cross-Shopping Affinity View
CREATE OR REPLACE VIEW VW_CATEGORY_PAIR_AFFINITY AS
WITH basket_denom AS (
    SELECT COUNT(*) AS total_baskets FROM FACT_BASKETS
),
distinct_cats AS (
    SELECT DISTINCT fbi.basket_key, dp.category_name
    FROM FACT_BASKET_ITEMS fbi
    JOIN DIM_PRODUCT dp ON fbi.product_key = dp.product_key
),
cat_counts AS (
    SELECT category_name, COUNT(*) AS cat_baskets
    FROM distinct_cats
    GROUP BY category_name
),
cat_pairs AS (
    SELECT
        a.category_name AS category_a,
        b.category_name AS category_b,
        COUNT(*)        AS pair_baskets
    FROM distinct_cats a
    JOIN distinct_cats b
      ON a.basket_key = b.basket_key
     AND a.category_name < b.category_name
    GROUP BY a.category_name, b.category_name
)
SELECT
    cp.category_a,
    cp.category_b,
    ca.cat_baskets AS baskets_a,
    cb.cat_baskets AS baskets_b,
    cp.pair_baskets,
    ROUND(cp.pair_baskets / bd.total_baskets, 6) AS pair_support,
    ROUND(cp.pair_baskets / ca.cat_baskets, 6)   AS conf_a_to_b,
    ROUND(cp.pair_baskets / cb.cat_baskets, 6)   AS conf_b_to_a,
    ROUND(
        (cp.pair_baskets / bd.total_baskets)
        / ((ca.cat_baskets / bd.total_baskets) * (cb.cat_baskets / bd.total_baskets)),
        6
    ) AS lift
FROM cat_pairs cp
CROSS JOIN basket_denom bd
JOIN cat_counts ca ON cp.category_a = ca.category_name
JOIN cat_counts cb ON cp.category_b = cb.category_name;
