# Demo Video Storyboard & Narration Script (2.5 – 3 Minutes)

Use this shot-by-shot script to record a crisp walkthrough using **OBS Studio** or **Windows Game Bar / QuickTime**.

---

## Shot 1: Problem Statement & Star Schema Architecture (0:00 – 0:35)
- **On Screen:** Open [README.md](../README.md) and [star_schema_diagram.png](images/star_schema_diagram.png).
- **Narration:**
  > "Hi! Today I'm presenting my retail data analytics project: **Market Basket Analysis: Retail Product Affinity Dashboard**. In grocery and e-commerce POS exports, naive pair counting breaks down fast—duplicate scan lines inflate co-occurrence, single-item baskets complicate denominators, rare items create misleading lift spikes, and confidence is often mistakenly treated as symmetric. To solve this, I built a reproducible pipeline across **Python**, **Oracle SQL**, and **Power BI / Interactive Analytics**."

## Shot 2: Python Cleaning, Edge Cases & Association Rule Mining (0:35 – 1:15)
- **On Screen:** Open [01_market_basket_analysis.ipynb](../notebooks/01_market_basket_analysis.ipynb) and [data_quality_report.md](../reports/data_quality_report.md).
- **Narration:**
  > "Starting from 7,011 raw synthetic grocery lines across July to December 2025, our Python ETL quarantines 40 void or invalid lines, removes 89 exact POS duplicate retries, and merges 100 repeated SKU scans within the same basket down to 6,782 unique basket-product rows across 2,400 valid baskets. Notice that 432 single-item baskets—18% of traffic—stay in the 2,400-basket support denominator while generating zero pairs. Under default production thresholds of 1.5% support, 20% confidence, 1.2x lift, and at least 20 co-occurring baskets, we discover 71 qualifying item pairs and 131 directional rules—while filtering out all 58 noisy rare-item pairs like Saffron Threads and Cardamom Pods that spiked to 200x lift from just 3 baskets."

## Shot 3: Oracle SQL Self-Join & Python-vs-SQL Verification (1:15 – 1:55)
- **On Screen:** Show [`sql/oracle/03_self_join_affinity.sql`](../sql/oracle/03_self_join_affinity.sql) and [`reports/python_vs_sql_verification.md`](../reports/python_vs_sql_verification.md).
- **Narration:**
  > "In Oracle SQL, `VW_PRODUCT_PAIR_AFFINITY` performs a strict self-join with `a.product_key < b.product_key` over distinct basket-product pairs—preventing self-pairs and duplicate reverse pairs—while `VW_DIRECTIONAL_RULES` splits out `A -> B` and `B -> A` directional confidence. Running our automated Python-versus-SQL verification confirms **100% parity across all 501 observed pairs**, zero count mismatches, and an exact Top-10 match—led by `Basmati Rice` & `Chicken Breast` at 8.84x lift and `Artisan Pasta` & `Marinara Sauce` at 186 baskets and 80.17% directional confidence."

## Shot 4: Interactive Dashboard Walk-Through (1:55 – 2:50)
- **On Screen:** Open [`dashboard/index.html`](../dashboard/index.html) in Chrome or Edge.
  1. Highlight the 4 KPI cards (`2,400` Total Baskets, `35` Distinct Products, `71` Qualifying Pairs, `131` Qualifying Rules) and the `Python vs SQL: PASSED` badge.
  2. Walk through the **Top 10 Qualifying Item Pairs** table, pointing out directional asymmetry (`Conf(A -> B)` vs `Conf(B -> A)`).
  3. Inspect the **Product-Pair Matrix Heatmap** (toggle Lift vs Confidence) and **Support vs Lift Scatterplot**.
  4. Filter **Period → `2025-12`** or **Focus Product → `Artisan Pasta`**, then drag **Min Support** upward to show live threshold filtering and the empty-state reset button.
  5. Close on the **Presenter Guide**, emphasizing why high lift reflects shared meal missions rather than causal proof.
- **Narration:**
  > "Finally, in the interactive dashboard—and matching Power BI build guide—merchandisers can slice by month, channel, category, or focus product, adjust support, confidence, lift, and minimum-basket sliders in real time, and inspect directional rules with clear guardrails reminding teams that association does not prove causation. Thanks for watching!"
