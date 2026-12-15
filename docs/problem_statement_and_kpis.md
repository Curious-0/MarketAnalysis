# Problem Statement and KPI Definitions

## 1. Business Context & Problem Statement

In retail grocery and e-commerce operations, point-of-sale (POS) and online checkout logs capture thousands of daily item scans, but raw transaction exports rarely arrive ready for product-affinity modeling. Common operational and analytical pitfalls include:

1. **Duplicate and Split Receipt Lines**: POS retry retries emit exact duplicate lines, while cashiers or promotional bundles scan the same SKU twice within a single basket. Naive pair-counting on raw lines creates impossible self-pairs `(Item A, Item A)` and inflates co-occurrence counts.
2. **Single-Item Convenience Baskets**: Quick single-item trips contribute to total store traffic and baseline product support denominators, yet cannot form product pairs. Dropping them prematurely inflates support; including them naively in self-joins wastes compute or causes divide-by-zero errors if filtered inconsistently.
3. **Rare-Item Lift Distortion**: Long-tail specialty SKUs (e.g., `Saffron Threads`, `White Truffle Oil`) appearing in fewer than `0.5%` of baskets can produce artificially extreme lift values from just 2–3 coincidental co-occurrences, misleading merchandising teams.
4. **Symmetric Misinterpretation of Confidence**: Merchants often treat product affinity as symmetric, ignoring that `Confidence(Marinara Sauce -> Artisan Pasta)` can be much higher than `Confidence(Artisan Pasta -> Marinara Sauce)` due to differences in base item prevalence.
5. **Cross-Tool Discrepancies**: Python data-science scripts and enterprise SQL warehouses sometimes diverge on basket denominators, deduplication rules, or tie-breaking, eroding stakeholder trust.

### Objective
Deliver an end-to-end **Market Basket Analysis: Retail Product Affinity Dashboard** spanning:
- **Python ETL & Association Rule Mining**: Deterministic cleaning, duplicate-line resolution, single-item basket preservation, configurable support/confidence/lift mining, and audit logging.
- **Oracle SQL Star Schema & Self-Join Analytics**: Dimensional modeling (`FACT_BASKETS`, `FACT_BASKET_ITEMS`, `DIM_PRODUCT`, `DIM_DATE`, `DIM_STORE`) and self-join affinity views (`a.product_key < b.product_key`) with explicit directional rules.
- **Python vs. SQL Verification**: Automated exact comparison confirming 100% agreement on basket denominators, pair counts, and rule metrics.
- **Power BI Blueprint & Standalone Interactive Dashboard**: Executive KPI cards, product-pair matrix/heatmap, support-vs-lift scatterplot, category affinity view, ranked Top-10 pair explorer, and interactive threshold sliders.

---

## 2. Basket Grain & Edge-Case Governance

| Concept / Edge Case | Definition & Pipeline Handling |
| :--- | :--- |
| **Raw Grain** | 1 row per raw POS or e-commerce line item (`data/raw/raw_retail_baskets.csv`). May contain exact duplicates, repeated SKUs per basket, messy whitespace/casing, or void/zero-quantity rows. |
| **Curated Basket Grain (`FACT_BASKETS`)** | 1 row per valid completed transaction (`basket_id`), including single-item baskets (`is_single_item_basket = 'Y'`). |
| **Curated Basket-Item Grain (`FACT_BASKET_ITEMS`)** | 1 row per unique `(basket_key, product_key)` within a basket. Repeated valid product lines within the same basket are aggregated (`SUM(quantity)`, `SUM(line_revenue)`), guaranteeing binary basket incidence for MBA without inflating co-occurrence. |
| **Exact Duplicate Feed Rows** | Identical `(basket_id, line_number, product_id, quantity, unit_price, line_status)` retries are removed before aggregation and logged in the Data Quality Report. |
| **Void / Invalid Lines** | Lines with `line_status != 'COMPLETED'`, `quantity <= 0`, missing `basket_id`, or missing `product_id` are quarantined and excluded from curated facts. |
| **Single-Item Baskets** | Retained in `FACT_BASKETS` and `FACT_BASKET_ITEMS`. Counted in Total Baskets ($N$) and single-item support denominators, but generate `0` rows in `a.product_key < b.product_key` self-joins. |
| **Rare Items** | Products flagged `is_rare_item = 'Y'` (low basket prevalence). Retained in the curated warehouse, governed by configurable `min_support` and `min_pair_baskets` thresholds. |

---

## 3. KPI Definitions & Mathematical Formulas

Let:
- $N$ = **Total Valid Baskets** (`COUNT(DISTINCT basket_key)` in `FACT_BASKETS`, including single-item baskets).
- $B(A)$ = **Item Basket Count** = number of distinct valid baskets containing product $A$.
- $B(A \cap B)$ = **Pair Basket Count** = number of distinct valid baskets containing **both** product $A$ and product $B$ ($A \neq B$).

| KPI / Metric | Formula | Symmetry | Interpretation & Guardrails |
| :--- | :--- | :--- | :--- |
| **Total Baskets ($N$)** | $\text{COUNT(DISTINCT basket\_key)}$ | N/A | Denominator for all support metrics (includes single-item baskets). |
| **Multi-Item Baskets** | $\text{COUNT}(\text{baskets with item\_count} \ge 2)$ | N/A | Only baskets capable of generating item pairs. |
| **Single-Item Basket Share (%)** | $\frac{\text{Single-Item Baskets}}{N} \times 100$ | N/A | Explains why pair volume is smaller than total checkout volume. |
| **Item Support $S(A)$** | $\frac{B(A)}{N}$ | N/A | Fraction of all valid baskets containing product $A$. |
| **Pair Support $S(A, B)$** | $\frac{B(A \cap B)}{N}$ | Symmetric | Fraction of all valid baskets containing both $A$ and $B$. |
| **Directional Confidence $C(A \to B)$** | $\frac{B(A \cap B)}{B(A)} = \frac{S(A, B)}{S(A)}$ | **Directional** ($C(A \to B) \neq C(B \to A)$) | Conditional probability that a basket includes $B$ given it includes $A$. Never report as symmetric. |
| **Directional Confidence $C(B \to A)$** | $\frac{B(A \cap B)}{B(B)} = \frac{S(A, B)}{S(B)}$ | **Directional** | Conditional probability that a basket includes $A$ given it includes $B$. |
| **Lift $L(A, B)$** | $\frac{C(A \to B)}{S(B)} = \frac{S(A, B)}{S(A) \cdot S(B)}$ | Symmetric for pairs | Multiplier over random independence. $L > 1$ indicates positive co-occurrence; $L = 1$ indicates independence; $L < 1$ indicates substitution/negative affinity. |
| **Qualifying Item Pairs** | Count of unordered pairs $\{A, B\}$ ($A < B$) passing `min_support`, `min_pair_baskets`, `min_lift`, and having at least one direction passing `min_confidence`. | Unordered pair | Reported in KPI cards, product-pair matrix, and Top-10 pair table. |
| **Qualifying Directional Rules** | Count of ordered rules $X \to Y$ passing `min_support`, `min_pair_baskets`, `min_confidence`, and `min_lift`. | Ordered rule | Each qualifying pair yields up to 2 directional rules ($A \to B$ and $B \to A$). |

> **Analytical Caution (Association $\neq$ Causation):** High lift or confidence shows that two products appear together in baskets more often than expected under statistical independence. It does **not** prove that buying $A$ causes a shopper to buy $B$—both may be driven by a shared latent meal mission (e.g., taco night, breakfast) or store promotion. Business actions (bundles, cross-sells, shelf adjacency) should be validated via controlled A/B tests.
