# Market Basket Analysis: Retail Product Affinity Dashboard
### Retail & E-Commerce Analytics Pipeline: Python Association Rule Mining, Oracle SQL Self-Joins, Verification & Interactive BI

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Oracle SQL](https://img.shields.io/badge/Oracle-19c%2F21c%20Self--Join-red)
![Power BI](https://img.shields.io/badge/Power%20BI-DAX%20%2B%20Matrix-yellow)
![Verification](https://img.shields.io/badge/Python%20vs%20SQL-501%2F501%20Pairs%20Matched-brightgreen)

---

## 1. Executive Summary

Point-of-sale (POS) and e-commerce basket exports contain edge cases that silently corrupt naive market basket analysis: exact duplicate retry rows, repeated SKU scans within the same basket, void/cancelled lines, single-item convenience trips, rare long-tail items with extreme noisy lift, and symmetric misreadings of directional confidence.

This portfolio project implements a complete, reproducible **Market Basket Analysis & Retail Product Affinity Pipeline** across four layers:

1. **Synthetic Data Provenance & Python ETL (`src/generate_raw_baskets.py`, `src/etl_clean_baskets.py`):**
   - Generates a clearly labeled **synthetic grocery & e-commerce dataset** (`7,011` raw checkout lines across `2025-07-01` to `2025-12-31`).
   - Quarantines `40` invalid/void/missing-ID lines, removes `89` exact POS duplicate retries, normalizes `278` noisy product labels, and consolidates `100` repeated basket-SKU lines across `98` baskets into **`6,782` unique `(basket_key, product_key)` rows** spanning **`2,400` valid baskets** (`432` single-item + `1,968` multi-item).
2. **Configurable Association Rule Mining (`src/association_mining.py`):**
   - Computes item support, unordered pair support, **directional confidence** (`Conf(A -> B)` vs. `Conf(B -> A)`), and **lift** across `35` active SKUs (`$42,819.92` total revenue).
   - Under default thresholds (`min_support = 1.50%`, `min_confidence = 20.0%`, `min_lift = 1.20x`, `min_pair_baskets = 20`), identifies **`71` qualifying pairs** and **`131` directional rules** out of `501` observed pairs, while suppressing all `58` noisy rare-item pairs (which peaked at `200.0x` lift from 3 baskets).
3. **Oracle SQL Star Schema & Python-vs-SQL Verification (`sql/oracle/`, `src/verify_python_vs_sql.py`):**
   - Models `FACT_BASKETS`, `FACT_BASKET_ITEMS`, `DIM_DATE`, `DIM_PRODUCT`, and `DIM_STORE` with `UNIQUE (basket_key, product_key)` enforcement and self-join views (`a.product_key < b.product_key`).
   - Automated verification via `sqlite3` confirms **`501 / 501` pairs matched (`0` count mismatches, `0.00e+00` max lift delta, exact Top-10 match)**.
4. **Standalone Interactive Dashboard & Power BI Blueprint (`dashboard/index.html`, `powerbi/`):**
   - Offline interactive HTML/Plotly dashboard with live KPI cards, Period/Channel/Category/Product/Rare-Item filters, **real-time threshold sliders**, Top-10 Pair Table, Product-Pair Lift/Confidence Heatmap, Support-vs-Lift Scatterplot, Category Affinity Bar Chart, empty-state handling, and a presenter causation-caution guide.
   - Complete Power BI Desktop assembly assets (Power Query `M`, DAX measures with What-If parameters, JSON theme, and build guide).

---

## 2. Star Schema & Self-Join Architecture

![Star Schema Architecture](docs/images/star_schema_diagram.png)

See [docs/data_model.md](docs/data_model.md) for the full Mermaid ER diagram and design rationale.

---

## 3. Repository Structure

```text
MBT/
├── README.md
├── requirements.txt
├── .gitignore
├── data/
│   ├── raw/
│   │   └── raw_retail_baskets.csv              # 7,011 synthetic raw POS/e-commerce lines
│   └── curated/
│       ├── dim_date.csv                        # 184 calendar rows (Jul–Dec 2025)
│       ├── dim_product.csv                     # 35 canonical SKUs (31 core + 4 rare gourmet)
│       ├── dim_store.csv                       # 4 stores/channels (In-Store & E-Commerce)
│       ├── fact_baskets.csv                    # 2,400 valid baskets (incl. 432 single-item)
│       ├── fact_basket_items.csv               # 6,782 unique (basket_key, product_key) rows
│       ├── quarantined_raw_lines.csv           # 40 excluded void/invalid/missing-ID rows
│       ├── item_support.csv                    # Single-item basket counts, support & revenue
│       ├── product_pair_affinity.csv           # All 501 unordered pairs with metrics
│       ├── top10_item_pairs.csv                # Ranked Top 10 qualifying item pairs
│       ├── association_rules.csv               # 1,002 directional rules (A -> B & B -> A)
│       └── category_pair_affinity.csv          # Cross-category co-occurrence & lift
├── docs/
│   ├── problem_statement_and_kpis.md           # Business problem, grain, edge cases & formulas
│   ├── data_dictionary.md                      # Schema & synthetic data provenance
│   ├── data_model.md                           # Architecture flow & Mermaid Star Schema ER
│   ├── demo_video_script.md                    # 2.5–3 min presentation & recording script
│   └── images/
│       └── star_schema_diagram.png             # Rendered Star Schema architecture diagram
├── notebooks/
│   └── 01_market_basket_analysis.ipynb         # Executed exploratory & SQL-parity notebook
├── src/
│   ├── config.py                               # Relative paths & configurable MBA thresholds
│   ├── generate_raw_baskets.py                 # Reproducible synthetic retail feed generator
│   ├── etl_clean_baskets.py                    # Cleaning, deduplication & Star Schema export
│   ├── association_mining.py                   # Support, directional confidence & lift mining
│   ├── verify_python_vs_sql.py                 # Python vs SQLite self-join parity verification
│   ├── export_oracle_seed_sql.py               # Generates Oracle dimension INSERT seed script
│   ├── generate_visuals.py                     # Generates Star Schema PNG & report charts
│   ├── generate_reports.py                     # Generates data quality & insights reports
│   └── build_interactive_dashboard.py          # Generates standalone dashboard/index.html
├── sql/
│   └── oracle/
│       ├── 01_ddl_star_schema.sql              # Oracle 19c/21c DDL, constraints & config
│       ├── 02_load_staging_and_star.sql        # SQL cleaning & fact load from staging
│       ├── 02b_seed_dimensions.sql             # Oracle INSERT seeds for DIM_* tables
│       ├── 03_self_join_affinity.sql           # Self-join & directional rule views
│       ├── 04_analytical_queries.sql           # 7 executive analytical & audit SQL queries
│       └── sqlldr/                             # SQL*Loader control files (.ctl)
├── powerbi/
│   ├── POWERBI_BUILD_GUIDE.md                  # Step-by-step .pbix assembly & visual guide
│   ├── power_query_m/load_star_schema.pq       # Power Query (M) ingestion queries
│   ├── dax/measures.dax                        # DAX measures & What-If threshold logic
│   └── theme/retail_affinity_theme.json        # Retail analytics color theme
├── dashboard/
│   └── index.html                              # Self-contained offline interactive dashboard
├── reports/
│   ├── data_quality_report.md                  # Quarantine, duplicate & rare-item audit
│   ├── python_vs_sql_verification.md           # Side-by-side Python vs SQL parity proof
│   ├── insights_summary.md                     # Top-10 pairs, asymmetry & recommendations
│   ├── etl_audit_summary.json                  # Machine-readable ETL audit
│   ├── mba_summary.json                        # Machine-readable mining summary
│   ├── verification_audit.json                 # Machine-readable Python-vs-SQL audit
│   └── figures/                                # 4 high-resolution analytical charts
└── tests/
    └── test_acceptance_criteria.py             # Automated unittest verification suite
```

---

## 4. Top 10 Item Pairs & Edge-Case Verification

| Rank | Item Pair (`A` & `B`) | Pair Baskets | Pair Support | Conf (`A -> B`) | Conf (`B -> A`) | Lift |
| ---: | :--- | ---: | ---: | ---: | ---: | ---: |
| 1 | `Basmati Rice` & `Chicken Breast` | 101 | 4.21% | 67.79% | 54.89% | 8.842x |
| 2 | `Peanut Butter` & `Strawberry Jam` | 90 | 3.75% | 55.90% | 59.21% | 8.826x |
| 3 | `Whole Wheat Bagels` & `Peanut Butter` | 57 | 2.38% | 58.76% | 35.40% | 8.760x |
| 4 | `Whole Wheat Bagels` & `Strawberry Jam` | 49 | 2.04% | 50.52% | 32.24% | 7.976x |
| 5 | `Salted Butter` & `Peanut Butter` | 54 | 2.25% | 51.92% | 33.54% | 7.740x |
| 6 | `Salted Butter` & `Strawberry Jam` | 50 | 2.08% | 48.08% | 32.89% | 7.591x |
| 7 | `Hass Avocados` & `Tortilla Chips` | 163 | 6.79% | 72.12% | 66.53% | 7.065x |
| 8 | `Artisan Pasta` & `Marinara Sauce` | 186 | 7.75% | 67.64% | 80.17% | 6.997x |
| 9 | `Tortilla Chips` & `Chunky Salsa` | 148 | 6.17% | 60.41% | 71.15% | 6.970x |
| 10 | `Hass Avocados` & `Chunky Salsa` | 127 | 5.29% | 56.19% | 61.06% | 6.484x |

---

## 5. Reproducibility & Quickstart

### A. Regenerate Data, Analysis, Verification, Reports & Dashboard
```bash
pip install -r requirements.txt

python src/generate_raw_baskets.py
python src/etl_clean_baskets.py
python src/association_mining.py
python src/verify_python_vs_sql.py
python src/export_oracle_seed_sql.py
python src/generate_visuals.py
python src/generate_reports.py
python src/build_interactive_dashboard.py

# Run automated acceptance & edge-case tests
python -m unittest discover -s tests -v
```
*(Optional threshold overrides: `python src/association_mining.py --min-support 0.02 --min-confidence 0.25 --min-lift 1.5 --min-pair-baskets 25`.)*

### B. Open the Interactive Dashboard
Open [`dashboard/index.html`](dashboard/index.html) directly in any browser (works completely offline; no web server required).

### C. External Tool Steps (Oracle Database & Power BI Desktop)
- **Oracle Database (19c/21c/XE/Free):** Oracle SQL scripts in [`sql/oracle/`](sql/oracle/) were **not** executed against a live Oracle server during offline generation (local SQL verification ran against identical self-join logic in `sqlite3`). To run on Oracle: execute `01_ddl_star_schema.sql`, `02b_seed_dimensions.sql`, load raw/curated CSVs via `sql/oracle/sqlldr/` (then `02_load_staging_and_star.sql`), and run `03_self_join_affinity.sql` + `04_analytical_queries.sql`.
- **Power BI Desktop (Windows):** No `.pbix` binary file is generated automatically because `.pbix` is a proprietary Power BI Desktop format. Follow [`powerbi/POWERBI_BUILD_GUIDE.md`](powerbi/POWERBI_BUILD_GUIDE.md) to import [`load_star_schema.pq`](powerbi/power_query_m/load_star_schema.pq), [`measures.dax`](powerbi/dax/measures.dax), and [`retail_affinity_theme.json`](powerbi/theme/retail_affinity_theme.json) in Power BI Desktop.

---

## 6. Data Limitations
- **Synthetic Data:** `raw_retail_baskets.csv` is synthetically generated with fixed seed `20250401` to model grocery missions and data-quality anomalies cleanly; it does not reflect real store transactions or customer identities.
- **Association $\neq$ Causation:** Support, confidence, and lift measure statistical co-occurrence, not causal purchase drivers. Merchandising interventions should be validated via controlled A/B tests.
