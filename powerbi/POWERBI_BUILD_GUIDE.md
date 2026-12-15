# Power BI Dashboard Build Guide (`.pbix` Assembly & Visual Layout)

> **Environment Note:** Microsoft Power BI Desktop is a Windows-native application and `.pbix` is a proprietary compiled archive format. No `.pbix` binary is committed in this repository; instead, this folder contains every Power BI source asset—Power Query (`M`) ingestion scripts, DAX measures, What-If threshold parameters, and JSON theme—while [`dashboard/index.html`](../dashboard/index.html) provides an immediately runnable local interactive companion with matching visuals and threshold sliders.

---

## 1. Data Loading (2 Options)

- **Option A — Curated CSVs (Fastest Local Build):**
  1. Open Power BI Desktop → **Home → Transform Data**.
  2. Create a Text parameter named `pDataFolder` pointing to your local `data/curated` directory (e.g., `D:\Codex\MBT\data\curated`).
  3. Create blank queries for `DIM_DATE`, `DIM_PRODUCT`, `DIM_STORE`, `FACT_BASKETS`, `FACT_BASKET_ITEMS`, `PRODUCT_PAIR_AFFINITY`, `ASSOCIATION_RULES`, and `CATEGORY_PAIR_AFFINITY` using [`power_query_m/load_star_schema.pq`](power_query_m/load_star_schema.pq).
- **Option B — Direct Oracle Database Connection:**
  - **Get Data → Oracle Database** → import `DIM_DATE`, `DIM_PRODUCT`, `DIM_STORE`, `FACT_BASKETS`, `FACT_BASKET_ITEMS`, plus the self-join views `VW_PRODUCT_PAIR_AFFINITY`, `VW_DIRECTIONAL_RULES`, and `VW_CATEGORY_PAIR_AFFINITY` created by [`sql/oracle/03_self_join_affinity.sql`](../sql/oracle/03_self_join_affinity.sql).

---

## 2. Star Schema & Analytical Relationships

Configure these relationships in **Model View**:
1. `FACT_BASKETS[date_key]` `(*:1, Active, Single)` → `DIM_DATE[date_key]`
2. `FACT_BASKETS[store_key]` `(*:1, Active, Single)` → `DIM_STORE[store_key]`
3. `FACT_BASKET_ITEMS[basket_key]` `(*:1, Active, Single)` → `FACT_BASKETS[basket_key]`
4. `FACT_BASKET_ITEMS[product_key]` `(*:1, Active, Single)` → `DIM_PRODUCT[product_key]`
5. `ASSOCIATION_RULES[antecedent_key]` `(*:1, Active, Single)` → `DIM_PRODUCT[product_key]` *(so Category/Product slicers filter directional rules cleanly)*

---

## 3. Theme, What-If Parameters & DAX Measures

1. Import theme: **View → Themes → Browse for themes** → select [`theme/retail_affinity_theme.json`](theme/retail_affinity_theme.json).
2. Create 4 What-If Numeric Range Parameters (**Modeling → New Parameter → Numeric range**):
   - `pMinSupport`: `0.002` to `0.080`, increment `0.002`, default `0.015`
   - `pMinConfidence`: `0.05` to `0.80`, increment `0.05`, default `0.20`
   - `pMinLift`: `1.00` to `6.00`, increment `0.20`, default `1.20`
   - `pMinPairCount`: `5` to `100`, increment `5`, default `20`
3. Create a `_Measures` table and paste all measures from [`dax/measures.dax`](dax/measures.dax).

---

## 4. Recommended Report Pages & Visuals

### Page 1: Retail Product Affinity Overview
- **Top Slicer Bar:**
  - `DIM_DATE[year_month]`, `DIM_STORE[channel]`, `DIM_PRODUCT[category_name]`
  - What-If sliders: `pMinSupport`, `pMinConfidence`, `pMinLift`, `pMinPairCount`
- **KPI Card Row (4 Cards):**
  1. `[Total Baskets]` *(with `[Single-Item Basket %]` callout)*
  2. `[Distinct Active Products]`
  3. `[Qualifying Item Pairs]`
  4. `[Qualifying Association Rules]`
- **Visual 1 — Top 10 Item Pairs Table:**
  - Columns: `pair_rank`, `product_a_name`, `product_b_name`, `pair_baskets`, `pair_support` (`0.00%`), `conf_a_to_b` (`0.00%`), `conf_b_to_a` (`0.00%`), `lift` (`0.00`).
  - Visual-level filter: `pair_rank <= 10` and `[Pair Qualifies Filter] = 1`.
- **Visual 2 — Support vs. Lift Scatter Chart:**
  - Details: `product_a_name` + `product_b_name`
  - X-Axis: `[Selected Pair Support]` | Y-Axis: `[Selected Pair Lift]` | Size: `[Selected Pair Baskets]`
  - Tooltips: `[Selected Conf A to B]`, `[Selected Conf B to A]`, `category_a`, `category_b`.
- **Visual 3 — Category Cross-Shopping Bar Chart (`CATEGORY_PAIR_AFFINITY`):**
  - Axis: `category_a & " + " & category_b` | Values: `pair_baskets`, `lift`.

### Page 2: Product-Pair Matrix & Data-Quality Edge Cases
- **Product-Pair Affinity Matrix (`ASSOCIATION_RULES`):**
  - Rows: `ASSOCIATION_RULES[antecedent_name]`
  - Columns: `ASSOCIATION_RULES[consequent_name]`
  - Values: `[Matrix Lift Value]` (conditional background color scale from `#F1F5F9` to `#0284C7`) and Tooltips showing `[Matrix Confidence Value]`.
- **Single-Item & Rare-Item Diagnostics:**
  - Stacked bar of `FACT_BASKETS[is_single_item_basket]` by `DIM_STORE[channel]`.
  - Table filtering `PRODUCT_PAIR_AFFINITY[involves_rare_item] = "Y"` showing how `min_support` suppresses fragile 2–4 basket spikes.

### Save `.pbix`
Save the assembled workbook as `powerbi/RetailProductAffinity.pbix` (ignored by `.gitignore` due to binary size, or keep locally for portfolio demos).
