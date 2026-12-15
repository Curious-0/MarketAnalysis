# Python vs. SQL Verification & Reconciliation Report

> **Verification Status:** **`PASSED`**
> **Execution Scope:** Verified in-memory via `sqlite3` using the exact ANSI/Oracle-compatible self-join logic (`a.product_key < b.product_key`) from [`sql/oracle/03_self_join_affinity.sql`](../sql/oracle/03_self_join_affinity.sql). Oracle Database 19c/21c was not locally connected in this environment; the Oracle SQL scripts are syntax-aligned and ready for direct execution in SQL*Plus / SQL Developer.

---

## 1. Row-Count & Metric Parity Summary

| Verification Check | Python Result | SQL Self-Join Result | Discrepancy / Variance | Status |
| :--- | ---: | ---: | ---: | :--- |
| **Eligible Baskets ($N$, Support Denominator)** | 2,400 | 2,400 | 0 | **MATCHED** |
| **Single-Item Baskets Producing Pairs** | 0 | 0 | 0 | **MATCHED** |
| **Duplicate `(basket_key, product_key)` Rows** | 0 | 0 | 0 | **MATCHED** |
| **All Observed Unordered Pairs (`A < B`)** | 501 | 501 | 0 | **MATCHED** |
| **Qualifying Item Pairs (Default Thresholds)** | 71 | 71 | 0 | **MATCHED** |
| **Qualifying Directional Rules (`A -> B` & `B -> A`)** | 131 | 131 | 0 | **MATCHED** |
| **Pair Co-Occurrence Count Mismatches** | 0 | 0 | 0 | **MATCHED** |
| **Max Absolute Delta: Pair Support** | — | — | 0.00e+00 | **MATCHED** |
| **Max Absolute Delta: Confidence (`A->B` / `B->A`)** | — | — | 0.00e+00 | **MATCHED** |
| **Max Absolute Delta: Lift** | — | — | 0.00e+00 | **MATCHED** |
| **Top 10 Ranked Item Pairs Exact Order Match** | Exact | Exact | 0 mismatches | **MATCHED** |

### Thresholds Verified
- `min_support`: **`1.50%`**
- `min_confidence`: **`20.0%`**
- `min_lift`: **`1.20`**
- `min_pair_baskets`: **`20`**

---

## 2. Top 10 Item Pairs — Python vs. SQL Side-by-Side Comparison

| Rank | Item Pair (`A` & `B`) | Python Pair Baskets | SQL Pair Baskets | Pair Support | Conf (`A -> B`) | Conf (`B -> A`) | Lift | Status |
| ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| 1 | `Basmati Rice` & `Chicken Breast` | 101 | 101 | 4.21% | 67.79% | 54.89% | 8.842 | MATCHED |
| 2 | `Peanut Butter` & `Strawberry Jam` | 90 | 90 | 3.75% | 55.90% | 59.21% | 8.826 | MATCHED |
| 3 | `Whole Wheat Bagels` & `Peanut Butter` | 57 | 57 | 2.38% | 58.76% | 35.40% | 8.760 | MATCHED |
| 4 | `Whole Wheat Bagels` & `Strawberry Jam` | 49 | 49 | 2.04% | 50.52% | 32.24% | 7.976 | MATCHED |
| 5 | `Salted Butter` & `Peanut Butter` | 54 | 54 | 2.25% | 51.92% | 33.54% | 7.740 | MATCHED |
| 6 | `Salted Butter` & `Strawberry Jam` | 50 | 50 | 2.08% | 48.08% | 32.89% | 7.591 | MATCHED |
| 7 | `Hass Avocados` & `Tortilla Chips` | 163 | 163 | 6.79% | 72.12% | 66.53% | 7.065 | MATCHED |
| 8 | `Artisan Pasta` & `Marinara Sauce` | 186 | 186 | 7.75% | 67.64% | 80.17% | 6.997 | MATCHED |
| 9 | `Tortilla Chips` & `Chunky Salsa` | 148 | 148 | 6.17% | 60.41% | 71.15% | 6.970 | MATCHED |
| 10 | `Hass Avocados` & `Chunky Salsa` | 127 | 127 | 5.29% | 56.19% | 61.06% | 6.484 | MATCHED |

---

## 3. Why Python & SQL Agree (Reconciliation Design Controls)

1. **Identical Curated Input Grain:** Both engines read `FACT_BASKET_ITEMS`, where repeated SKU scans within a basket have already been aggregated to 1 row per `(basket_key, product_key)`.
2. **Defensive `SELECT DISTINCT` & Non-Symmetric Join:** The SQL query pairs `distinct_basket_items a JOIN distinct_basket_items b ON a.basket_key = b.basket_key AND a.product_key < b.product_key`, matching Python's `itertools.combinations(sorted(set(keys)), 2)`.
3. **Shared Support Denominator:** Both engines divide by `COUNT(*) FROM FACT_BASKETS` (2,400 valid baskets, including all 432 single-item baskets), ensuring single-item baskets count toward baseline support without generating spurious pairs.
4. **Deterministic Tie-Breaking:** Both Python and SQL rank pairs by `lift DESC, pair_baskets DESC, product_a_id ASC, product_b_id ASC`.
