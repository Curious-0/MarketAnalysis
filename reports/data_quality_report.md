# Data Quality, Edge-Case & Audit Report

> **Dataset Provenance:** Synthetic retail grocery & e-commerce POS export (`data/raw/raw_retail_baskets.csv`, seed `20250401`, `2025-07-01` to `2025-12-31`). Generated purely for reproducible Market Basket Analysis demonstration; not real shopper data.

---

## 1. Executive Cleaning & Grain Summary

| Pipeline Stage | Record Count | Governance Action |
| :--- | ---: | :--- |
| **Raw POS / E-Commerce Lines Ingested** | 7,011 | Source grain: raw checkout lines (`raw_retail_baskets.csv`) |
| **Quarantined Invalid / Void / Missing-ID Rows** | -40 | Excluded & logged in [`data/curated/quarantined_raw_lines.csv`](../data/curated/quarantined_raw_lines.csv) |
| **Valid Lines Post-Quarantine** | 6,971 | Completed lines with valid `basket_id`, `product_id`, `store_id`, `quantity > 0` |
| **Exact Duplicate POS Retry Rows Removed** | -89 | Deduplicated on `(basket_id, line_number, product_id, quantity, unit_price, status)` |
| **Repeated Basket-Product Lines Merged** | -100 | Aggregated across 98 baskets (`SUM(quantity)`, `SUM(line_revenue)`) |
| **Curated `FACT_Basket_Items` Rows** | **6,782** | Strictly 1 row per unique `(basket_key, product_key)` |
| **Curated `FACT_Baskets` Rows ($N$)** | **2,400** | 1 row per valid basket (432 single-item + 1,968 multi-item) |

---

## 2. Edge-Case Verification Details

### A. Quarantined Invalid / Void Lines (40 rows)
| Quarantine Reason | Row Count | Handling |
| :--- | ---: | :--- |
| `MISSING_BASKET_ID` | 7 | Excluded from curated Star Schema and logged in `quarantined_raw_lines.csv` |
| `MISSING_OR_UNKNOWN_PRODUCT_ID` | 7 | Excluded from curated Star Schema and logged in `quarantined_raw_lines.csv` |
| `NON_COMPLETED_STATUS_CANCELLED` | 13 | Excluded from curated Star Schema and logged in `quarantined_raw_lines.csv` |
| `NON_COMPLETED_STATUS_VOID` | 13 | Excluded from curated Star Schema and logged in `quarantined_raw_lines.csv` |

### B. Text Normalization & Duplicate Basket-Line Protection
- **Product Name Normalization:** `278` raw lines contained leading/trailing whitespace, extra internal spacing, or uppercase/lowercase variants and were mapped deterministically to canonical `DIM_PRODUCT` names.
- **Exact Duplicate Suppression:** `89` exact duplicate POS retry lines were removed before aggregation.
- **Repeated SKU Consolidation within Baskets:** `100` repeated SKU lines across `98` baskets were aggregated into single `(basket_key, product_key)` rows (`merged_raw_lines > 1`), guaranteeing binary basket incidence so repeated scans never create `(A, A)` self-pairs or double-count co-occurrences.
- **SQL Integrity Check:** Duplicate `(basket_key, product_key)` rows in `FACT_BASKET_ITEMS` = **`0`**.

### C. Single-Item Baskets (432 baskets = 18.0% of $N$)
- Retained in `FACT_BASKETS` (`is_single_item_basket = 'Y'`) and included in the **$N = 2,400$** denominator for all Support calculations (`item_support` and `pair_support`).
- Verified in Python and SQL (`a.product_key < b.product_key`): single-item baskets produced **`0`** item pairs.

### D. Rare Items & Threshold Suppression (58 observed rare pairs -> 0 qualifying)
Long-tail specialty items (`is_rare_item = 'Y'`) appear in very few baskets (`4–6` baskets out of `2,400`, `< 0.3%` support). Without `min_support` (`1.50%`) and `min_pair_baskets` (`20`), coincidental co-occurrences produce extreme lift values (up to **`200.0x`**):

| Rare-Item Pair | Baskets (`A` / `B`) | Pair Baskets | Pair Support | Unfiltered Lift | Qualifies Default |
| :--- | :---: | ---: | ---: | ---: | :---: |
| `Saffron Threads` & `Cardamom Pods` | 6 / 6 | 3 | 0.125% | 200.00x | `N` |
| `Oat Milk` & `Saffron Threads` | 240 / 6 | 3 | 0.125% | 5.00x | `N` |
| `Extra Virgin Olive Oil` & `Saffron Threads` | 249 / 6 | 3 | 0.125% | 4.82x | `N` |
| `Extra Virgin Olive Oil` & `Cardamom Pods` | 249 / 6 | 3 | 0.125% | 4.82x | `N` |
| `Orange Juice` & `White Truffle Oil` | 139 / 4 | 1 | 0.042% | 4.32x | `N` |

![Category Affinity and Data Quality Waterfall](figures/04_category_affinity_and_data_quality.png)
