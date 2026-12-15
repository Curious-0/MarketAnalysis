-- ============================================================================
-- 04_analytical_queries.sql
-- Executive Oracle SQL Queries for Market Basket Analysis & Verification
-- ============================================================================

-- Q1: Top 10 Qualifying Item Pairs with Support, Directional Confidence & Lift
SELECT
    ROW_NUMBER() OVER (ORDER BY lift DESC, pair_baskets DESC, product_a_id, product_b_id) AS pair_rank,
    product_a_id,
    product_a_name,
    product_b_id,
    product_b_name,
    pair_baskets,
    baskets_a,
    baskets_b,
    ROUND(pair_support * 100, 2) AS pair_support_pct,
    ROUND(conf_a_to_b * 100, 2)  AS conf_a_to_b_pct,
    ROUND(conf_b_to_a * 100, 2)  AS conf_b_to_a_pct,
    ROUND(lift, 3)               AS lift
FROM VW_PRODUCT_PAIR_AFFINITY
WHERE qualifies_default = 'Y'
ORDER BY lift DESC, pair_baskets DESC, product_a_id, product_b_id
FETCH FIRST 10 ROWS ONLY;

-- Q2: Top 15 Directional Association Rules (Showing Asymmetry A -> B vs B -> A)
SELECT
    antecedent_name || ' -> ' || consequent_name AS rule_label,
    antecedent_category,
    consequent_category,
    antecedent_baskets,
    consequent_baskets,
    pair_baskets,
    ROUND(pair_support * 100, 2) AS support_pct,
    ROUND(confidence * 100, 2)   AS confidence_pct,
    ROUND(lift, 3)               AS lift
FROM VW_DIRECTIONAL_RULES
WHERE qualifies_default = 'Y'
ORDER BY lift DESC, confidence DESC, pair_baskets DESC
FETCH FIRST 15 ROWS ONLY;

-- Q3: Single-Item Basket Impact & Verification That Single-Item Baskets Emit 0 Pairs
SELECT
    fb.is_single_item_basket,
    COUNT(DISTINCT fb.basket_key)                        AS basket_count,
    ROUND(100 * COUNT(DISTINCT fb.basket_key)
          / SUM(COUNT(DISTINCT fb.basket_key)) OVER (), 2) AS pct_of_baskets,
    ROUND(AVG(fb.basket_revenue), 2)                     AS avg_basket_revenue,
    COUNT(p.product_a_key)                               AS generated_pair_instances
FROM FACT_BASKETS fb
LEFT JOIN (
    SELECT a.basket_key, a.product_key AS product_a_key
    FROM FACT_BASKET_ITEMS a
    JOIN FACT_BASKET_ITEMS b
      ON a.basket_key = b.basket_key
     AND a.product_key < b.product_key
) p ON fb.basket_key = p.basket_key
GROUP BY fb.is_single_item_basket
ORDER BY fb.is_single_item_basket DESC;

-- Q4: Rare-Item Lift Sensitivity Audit (Unfiltered Rare Pairs vs Default Thresholds)
SELECT
    product_a_name,
    product_b_name,
    baskets_a,
    baskets_b,
    pair_baskets,
    ROUND(pair_support * 100, 3) AS pair_support_pct,
    ROUND(conf_a_to_b * 100, 2)  AS conf_a_to_b_pct,
    ROUND(conf_b_to_a * 100, 2)  AS conf_b_to_a_pct,
    ROUND(lift, 2)               AS lift,
    qualifies_default
FROM VW_PRODUCT_PAIR_AFFINITY
WHERE involves_rare_item = 'Y'
ORDER BY lift DESC, pair_baskets DESC;

-- Q5: Category Cross-Shopping Affinity Ranking
SELECT
    category_a,
    category_b,
    pair_baskets,
    ROUND(pair_support * 100, 2) AS pair_support_pct,
    ROUND(conf_a_to_b * 100, 2)  AS conf_a_to_b_pct,
    ROUND(conf_b_to_a * 100, 2)  AS conf_b_to_a_pct,
    ROUND(lift, 3)               AS lift
FROM VW_CATEGORY_PAIR_AFFINITY
ORDER BY pair_baskets DESC, lift DESC;

-- Q6: Store & Channel Performance (Basket Size, Single-Item Share, Revenue)
SELECT
    s.store_name,
    s.channel,
    COUNT(*)                                                                  AS total_baskets,
    SUM(CASE WHEN fb.is_single_item_basket = 'Y' THEN 1 ELSE 0 END)           AS single_item_baskets,
    ROUND(100 * AVG(CASE WHEN fb.is_single_item_basket = 'Y' THEN 1 ELSE 0 END), 2) AS single_item_pct,
    ROUND(AVG(fb.distinct_item_count), 2)                                     AS avg_distinct_items,
    ROUND(AVG(fb.basket_revenue), 2)                                          AS avg_basket_spend,
    ROUND(SUM(fb.basket_revenue), 2)                                          AS total_revenue
FROM FACT_BASKETS fb
JOIN DIM_STORE s ON fb.store_key = s.store_key
GROUP BY s.store_name, s.channel
ORDER BY total_baskets DESC;

-- Q7: Duplicate-SKU Line Consolidation Audit (Inflated Co-Occurrence Prevention)
SELECT
    COUNT(*)                                                 AS total_basket_product_rows,
    SUM(CASE WHEN merged_raw_lines > 1 THEN 1 ELSE 0 END)    AS consolidated_duplicate_rows,
    SUM(merged_raw_lines - 1)                                AS extra_raw_lines_absorbed
FROM FACT_BASKET_ITEMS;
