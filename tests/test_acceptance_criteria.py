#!/usr/bin/env python3
"""
Automated Acceptance & Edge-Case Verification Suite
Project: Market Basket Analysis: Retail Product Affinity Dashboard
"""

from __future__ import annotations

import json
from pathlib import Path
import sqlite3
import unittest

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = PROJECT_ROOT / "data" / "raw" / "raw_retail_baskets.csv"
CURATED_DIR = PROJECT_ROOT / "data" / "curated"
REPORTS_DIR = PROJECT_ROOT / "reports"
SQL_DIR = PROJECT_ROOT / "sql" / "oracle"
POWERBI_DIR = PROJECT_ROOT / "powerbi"
DOCS_DIR = PROJECT_ROOT / "docs"
DASHBOARD_HTML = PROJECT_ROOT / "dashboard" / "index.html"
NOTEBOOK_PATH = PROJECT_ROOT / "notebooks" / "01_market_basket_analysis.ipynb"


class TestMarketBasketAnalysis(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.df_raw = pd.read_csv(RAW_PATH)
        cls.df_baskets = pd.read_csv(CURATED_DIR / "fact_baskets.csv")
        cls.df_items = pd.read_csv(CURATED_DIR / "fact_basket_items.csv")
        cls.df_prod = pd.read_csv(CURATED_DIR / "dim_product.csv")
        cls.df_date = pd.read_csv(CURATED_DIR / "dim_date.csv")
        cls.df_store = pd.read_csv(CURATED_DIR / "dim_store.csv")
        cls.df_pairs = pd.read_csv(CURATED_DIR / "product_pair_affinity.csv")
        cls.df_top10 = pd.read_csv(CURATED_DIR / "top10_item_pairs.csv")
        cls.df_rules = pd.read_csv(CURATED_DIR / "association_rules.csv")
        cls.df_quarantine = pd.read_csv(CURATED_DIR / "quarantined_raw_lines.csv")

        with open(REPORTS_DIR / "etl_audit_summary.json", encoding="utf-8") as f:
            cls.etl_audit = json.load(f)
        with open(REPORTS_DIR / "mba_summary.json", encoding="utf-8") as f:
            cls.mba_summary = json.load(f)
        with open(REPORTS_DIR / "verification_audit.json", encoding="utf-8") as f:
            cls.ver_audit = json.load(f)

    def test_01_unique_basket_product_grain_no_duplicate_inflation(self) -> None:
        """Edge Case: Duplicate POS retries & repeated SKUs in a basket never inflate co-occurrence."""
        self.assertGreater(self.etl_audit["exact_duplicate_lines_removed"], 0)
        self.assertGreater(self.etl_audit["repeated_basket_product_lines_merged"], 0)
        self.assertGreater(len(self.df_quarantine), 0)

        # Strictly 1 row per (basket_key, product_key) in FACT_BASKET_ITEMS
        dup_pairs = self.df_items.duplicated(subset=["basket_key", "product_key"]).sum()
        self.assertEqual(int(dup_pairs), 0)
        self.assertEqual(self.ver_audit["duplicate_basket_product_rows_in_fact"], 0)

        # No self-pairs (A == B) and strictly ordered A < B in product_pair_affinity
        self.assertTrue((self.df_pairs["product_a_key"] < self.df_pairs["product_b_key"]).all())

    def test_02_single_item_baskets_counted_in_denominator_zero_pairs(self) -> None:
        """Edge Case: Single-item baskets stay in N denominator and generate 0 pairs."""
        single_cnt = int((self.df_baskets["is_single_item_basket"] == "Y").sum())
        self.assertGreater(single_cnt, 0)
        self.assertEqual(self.etl_audit["total_valid_baskets"], len(self.df_baskets))
        self.assertEqual(self.ver_audit["single_item_baskets"], single_cnt)
        self.assertEqual(self.ver_audit["single_item_baskets_producing_pairs"], 0)

        # Verify support denominator includes single-item baskets
        row0 = self.df_pairs.iloc[0]
        self.assertEqual(int(row0["total_eligible_baskets"]), len(self.df_baskets))
        self.assertAlmostEqual(
            float(row0["pair_support"]),
            float(row0["pair_baskets"]) / len(self.df_baskets),
            places=6,
        )

    def test_03_rare_items_filtered_under_default_thresholds(self) -> None:
        """Edge Case: Rare items (<0.5% support) are present but filtered by default thresholds."""
        rare_prods = self.df_prod[self.df_prod["is_rare_item"] == "Y"]
        self.assertGreater(len(rare_prods), 0)
        rare_pairs = self.df_pairs[self.df_pairs["involves_rare_item"] == "Y"]
        self.assertGreater(len(rare_pairs), 0)
        self.assertEqual(int((rare_pairs["qualifies_default"] == "Y").sum()), 0)

    def test_04_top10_pairs_directional_confidence_and_lift(self) -> None:
        """Acceptance Criterion: Top 10 pair report has support, directional confidences, and lift."""
        self.assertEqual(len(self.df_top10), 10)
        self.assertTrue((self.df_top10["qualifies_default"] == "Y").all())
        required_cols = [
            "pair_rank", "product_a_name", "product_b_name",
            "pair_baskets", "baskets_a", "baskets_b",
            "pair_support", "conf_a_to_b", "conf_b_to_a", "lift",
        ]
        for col in required_cols:
            self.assertIn(col, self.df_top10.columns)

        # Verify directional confidence asymmetry exists in Top 10 and matches exact formulas
        self.assertTrue((self.df_top10["conf_a_to_b"] != self.df_top10["conf_b_to_a"]).any())
        for r in self.df_top10.itertuples(index=False):
            self.assertAlmostEqual(r.conf_a_to_b, r.pair_baskets / r.baskets_a, places=6)
            self.assertAlmostEqual(r.conf_b_to_a, r.pair_baskets / r.baskets_b, places=6)
            expected_lift = (r.pair_baskets / r.total_eligible_baskets) / (
                (r.baskets_a / r.total_eligible_baskets) * (r.baskets_b / r.total_eligible_baskets)
            )
            self.assertAlmostEqual(r.lift, expected_lift, places=5)

    def test_05_python_and_sql_pair_counts_agree(self) -> None:
        """Acceptance Criterion: Python and SQL self-join pair counts and metrics match identically."""
        self.assertEqual(self.ver_audit["verification_status"], "PASSED")
        self.assertEqual(
            self.ver_audit["python_all_unordered_pairs"],
            self.ver_audit["sql_all_unordered_pairs"],
        )
        self.assertEqual(
            self.ver_audit["python_qualifying_pairs"],
            self.ver_audit["sql_qualifying_pairs"],
        )
        self.assertEqual(self.ver_audit["pair_count_mismatches"], 0)
        self.assertLess(self.ver_audit["max_abs_diff_lift"], 1e-6)
        self.assertTrue(self.ver_audit["top10_exact_match"])

        # Direct SQLite spot check
        conn = sqlite3.connect(":memory:")
        self.df_items.to_sql("FACT_BASKET_ITEMS", conn, index=False)
        sql_pairs_cnt = int(
            pd.read_sql_query(
                """
                SELECT COUNT(*) AS cnt FROM (
                    SELECT a.product_key, b.product_key
                    FROM FACT_BASKET_ITEMS a
                    JOIN FACT_BASKET_ITEMS b
                      ON a.basket_key = b.basket_key
                     AND a.product_key < b.product_key
                    GROUP BY a.product_key, b.product_key
                )
                """,
                conn,
            ).iloc[0]["cnt"]
        )
        conn.close()
        self.assertEqual(sql_pairs_cnt, len(self.df_pairs))

    def test_06_star_schema_referential_integrity(self) -> None:
        """Star Schema: All foreign keys in FACT_BASKETS and FACT_BASKET_ITEMS resolve."""
        self.assertTrue(set(self.df_baskets["date_key"]).issubset(set(self.df_date["date_key"])))
        self.assertTrue(set(self.df_baskets["store_key"]).issubset(set(self.df_store["store_key"])))
        self.assertTrue(set(self.df_items["basket_key"]).issubset(set(self.df_baskets["basket_key"])))
        self.assertTrue(set(self.df_items["product_key"]).issubset(set(self.df_prod["product_key"])))

    def test_07_required_deliverables_exist(self) -> None:
        """Deliverables: Docs, SQL, notebook, Power BI assets, dashboard, and reports exist."""
        required_files = [
            PROJECT_ROOT / "README.md",
            PROJECT_ROOT / "requirements.txt",
            DOCS_DIR / "problem_statement_and_kpis.md",
            DOCS_DIR / "data_dictionary.md",
            DOCS_DIR / "data_model.md",
            DOCS_DIR / "demo_video_script.md",
            DOCS_DIR / "images" / "star_schema_diagram.png",
            NOTEBOOK_PATH,
            SQL_DIR / "01_ddl_star_schema.sql",
            SQL_DIR / "02_load_staging_and_star.sql",
            SQL_DIR / "02b_seed_dimensions.sql",
            SQL_DIR / "03_self_join_affinity.sql",
            SQL_DIR / "04_analytical_queries.sql",
            SQL_DIR / "sqlldr" / "stg_raw_basket_lines.ctl",
            SQL_DIR / "sqlldr" / "fact_basket_items.ctl",
            POWERBI_DIR / "POWERBI_BUILD_GUIDE.md",
            POWERBI_DIR / "power_query_m" / "load_star_schema.pq",
            POWERBI_DIR / "dax" / "measures.dax",
            POWERBI_DIR / "theme" / "retail_affinity_theme.json",
            DASHBOARD_HTML,
            REPORTS_DIR / "data_quality_report.md",
            REPORTS_DIR / "python_vs_sql_verification.md",
            REPORTS_DIR / "insights_summary.md",
            REPORTS_DIR / "figures" / "01_top10_pairs_lift_and_confidence.png",
            REPORTS_DIR / "figures" / "02_product_pair_affinity_heatmap.png",
            REPORTS_DIR / "figures" / "03_support_vs_lift_and_rare_items.png",
            REPORTS_DIR / "figures" / "04_category_affinity_and_data_quality.png",
        ]
        for path in required_files:
            self.assertTrue(path.exists(), f"Missing deliverable: {path}")

        dash_text = DASHBOARD_HTML.read_text(encoding="utf-8")
        self.assertIn("Basmati Rice", dash_text)
        self.assertIn("Artisan Pasta", dash_text)
        self.assertIn("Association Does Not Prove Causation", dash_text)
        app_script = dash_text.split("function initControls()")[1]
        self.assertIn("initControls();", app_script)
        self.assertNotIn("{{", app_script)
        self.assertNotIn("}}", app_script)

        load_sql = (SQL_DIR / "02_load_staging_and_star.sql").read_text(encoding="utf-8")
        self.assertNotIn("SELECT DISTINCT\n        raw_line_id", load_sql)


if __name__ == "__main__":
    unittest.main()
