# Retail Product Affinity — Insights Summary

> **Scope:** `2,400` cleaned retail & e-commerce baskets (`6,782` unique basket-item lines, `$42,819.92` revenue, Jul–Dec 2025 synthetic dataset).  
> **Active Thresholds:** `min_support = 1.50%`, `min_confidence = 20.0%`, `min_lift = 1.20x`, `min_pair_baskets = 20`.

---

## 1. Headline Basket & Affinity Snapshot

- **Total Eligible Baskets ($N$):** **`2,400`** (`1,968` multi-item baskets `82.0%` + `432` single-item baskets `18.0%`).
- **Average Basket Breadth:** **`2.83`** distinct SKUs per basket (`9,088` total units sold).
- **Observed vs. Qualifying Pairs:** Out of **`501`** unordered product pairs observed across multi-item baskets, **`71`** pairs and **`131`** directional rules (`A -> B`) meet all production thresholds.
- **Python vs. SQL Parity:** **`PASSED`** across all `501` unordered pairs (`max lift delta = 0.00e+00`).
- **Top 5 Most Frequent Anchor SKUs (by Basket Penetration):**
  - **Ground Coffee** (`Beverages`): `419` baskets (`17.46%` support, `$5,484.51` revenue)
  - **Whole Milk** (`Dairy & Eggs`): `397` baskets (`16.54%` support, `$2,023.86` revenue)
  - **Baby Spinach** (`Produce`): `354` baskets (`14.75%` support, `$1,598.42` revenue)
  - **Sourdough Bread** (`Bakery`): `320` baskets (`13.33%` support, `$1,959.93` revenue)
  - **Organic Bananas** (`Produce`): `307` baskets (`12.79%` support, `$790.02` revenue)

---

## 2. Top 10 Qualifying Item Pairs (with Directional Confidence & Lift)

| Rank | Product Pair (`A` & `B`) | Pair Baskets | Baskets (`A` / `B`) | Pair Support | Conf (`A -> B`) | Conf (`B -> A`) | Lift |
| ---: | :--- | ---: | :---: | ---: | ---: | ---: | ---: |
| 1 | **Basmati Rice** & **Chicken Breast** | 101 | 149 / 184 | 4.21% | 67.79% | 54.89% | **8.842x** |
| 2 | **Peanut Butter** & **Strawberry Jam** | 90 | 161 / 152 | 3.75% | 55.90% | 59.21% | **8.826x** |
| 3 | **Whole Wheat Bagels** & **Peanut Butter** | 57 | 97 / 161 | 2.38% | 58.76% | 35.40% | **8.760x** |
| 4 | **Whole Wheat Bagels** & **Strawberry Jam** | 49 | 97 / 152 | 2.04% | 50.52% | 32.24% | **7.976x** |
| 5 | **Salted Butter** & **Peanut Butter** | 54 | 104 / 161 | 2.25% | 51.92% | 33.54% | **7.740x** |
| 6 | **Salted Butter** & **Strawberry Jam** | 50 | 104 / 152 | 2.08% | 48.08% | 32.89% | **7.591x** |
| 7 | **Hass Avocados** & **Tortilla Chips** | 163 | 226 / 245 | 6.79% | 72.12% | 66.53% | **7.065x** |
| 8 | **Artisan Pasta** & **Marinara Sauce** | 186 | 275 / 232 | 7.75% | 67.64% | 80.17% | **6.997x** |
| 9 | **Tortilla Chips** & **Chunky Salsa** | 148 | 245 / 208 | 6.17% | 60.41% | 71.15% | **6.970x** |
| 10 | **Hass Avocados** & **Chunky Salsa** | 127 | 226 / 208 | 5.29% | 56.19% | 61.06% | **6.484x** |

![Top 10 Pairs Lift and Directional Confidence](figures/01_top10_pairs_lift_and_confidence.png)

---

## 3. Key Analytical Findings & Directional Asymmetry

1. **Meal-Mission Clusters Drive the Highest Lift:**
   - **Dinner Prep (`Basmati Rice` & `Chicken Breast`):** Ranked **#1 by Lift (`8.842x`)** with `101` co-occurring baskets (`4.21%` support).
   - **Breakfast / PB&J Pantry Cluster (`Peanut Butter`, `Strawberry Jam`, `Whole Wheat Bagels`, `Salted Butter`):** Occupies Ranks **#2–#6** (`Lift 7.59x – 8.83x`).
   - **Taco / Guacamole Cluster (`Hass Avocados`, `Tortilla Chips`, `Chunky Salsa`):** High volume AND high lift (`127–163` baskets, `Lift 6.48x – 7.07x`).
   - **Italian Pasta Night (`Artisan Pasta` & `Marinara Sauce`):** Highest co-occurrence volume in the dataset (**`186` baskets**, **`7.75%` support**, `Lift 6.997x`).

2. **Why Directional Confidence Matters (`A -> B` vs. `B -> A`):**
   - For **`Artisan Pasta` & `Marinara Sauce`**: `Conf(Marinara Sauce -> Artisan Pasta)` is **`80.17%`**, whereas `Conf(Artisan Pasta -> Marinara Sauce)` is **`67.64%`** (`12.5 pp` gap) because shoppers also buy pasta with olive oil or cheese alone.
   - For **`Whole Wheat Bagels` & `Peanut Butter`**: `Conf(Whole Wheat Bagels -> Peanut Butter)` is **`58.76%`**, compared to `Conf(Peanut Butter -> Whole Wheat Bagels)` at **`35.40%`** (`23.4 pp` gap). Online checkout recommendations should therefore trigger **`Whole Wheat Bagels -> suggest Peanut Butter`** rather than the weaker reverse prompt.

![Product Pair Affinity Heatmap](figures/02_product_pair_affinity_heatmap.png)

3. **Rare-Item Lift Distortion Controlled by Minimum Support:**
   - All `58` pairs involving rare gourmet SKUs (e.g., `Saffron Threads` + `Cardamom Pods` with just `3` co-occurring baskets) were cleanly filtered out (`0` qualifying) despite an unfiltered lift spike up to **`200.0x`**.

![Support vs Lift and Rare Items](figures/03_support_vs_lift_and_rare_items.png)

---

## 4. Category Cross-Shopping & Store Channel Performance

### Top Cross-Category Pairings
| Category Pair | Co-Occurring Baskets | Pair Support | Conf (`A -> B`) | Conf (`B -> A`) | Lift |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Beverages + Dairy & Eggs | 384 | 16.00% | 49.2% | 39.8% | 1.222x |
| Bakery + Dairy & Eggs | 337 | 14.04% | 53.5% | 34.9% | 1.329x |
| Dairy & Eggs + Produce | 324 | 13.50% | 33.5% | 31.2% | 0.775x |
| Produce + Snacks & Confectionery | 283 | 11.79% | 27.3% | 60.2% | 1.392x |
| Dairy & Eggs + Pantry & Dry Goods | 259 | 10.79% | 26.8% | 35.8% | 0.889x |
| Bakery + Beverages | 249 | 10.38% | 39.5% | 31.9% | 1.215x |

### Store & Channel Summary
| Store Name | Channel | Total Baskets | Single-Item Share | Avg Distinct Items | Avg Basket Revenue | Total Revenue |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| Downtown Flagship | In-Store | 781 | 16.5% | 2.85 | $17.64 | $13,774.41 |
| Suburban Market | In-Store | 700 | 18.9% | 2.76 | $17.43 | $12,202.18 |
| FreshCart Online | E-Commerce | 477 | 19.9% | 2.87 | $18.24 | $8,701.56 |
| Westside Express | In-Store | 442 | 17.2% | 2.82 | $18.42 | $8,141.77 |

---

## 5. Merchandising Recommendations & Causal Caution

1. **High-Volume Meal Bundles:** Feature end-cap or digital "1-Click Meal Bundle" prompts for **`Artisan Pasta` + `Marinara Sauce`** (`186` baskets) and **`Tortilla Chips` + `Chunky Salsa` + `Hass Avocados`** (`127–163` baskets).
2. **Directional E-Commerce Cart Cross-Sells:** Trigger consequent recommendations in the high-confidence direction—e.g., suggest `Chicken Breast` when `Basmati Rice` enters the cart (`67.79%` confidence), and `Artisan Pasta` when `Marinara Sauce` enters the cart (`80.17%` confidence).
3. **Breakfast & PB&J Cross-Aisle Placement:** Co-locate shelf talkers linking `Whole Wheat Bagels` (`Bakery`) with `Peanut Butter` and `Strawberry Jam` (`Pantry & Dry Goods`).
4. **Statistical Caution — Association Does Not Prove Causation:** Observed lift and confidence indicate co-occurrence driven by latent shopping missions, not causal proof that SKU `A` causes purchase of SKU `B`. Validate bundle discounts and shelf reallocations with controlled store/online A/B experiments before permanent rollout.
