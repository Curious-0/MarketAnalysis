"""
Shared configuration and configurable Market Basket Analysis thresholds.
All scripts import defaults from here so Python, SQL verification, reports,
and the interactive dashboard stay aligned on the exact same definitions.
"""

from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_RAW_DIR = PROJECT_ROOT / "data" / "raw"
DATA_CURATED_DIR = PROJECT_ROOT / "data" / "curated"
REPORTS_DIR = PROJECT_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
DOCS_DIR = PROJECT_ROOT / "docs"
DOCS_IMAGES_DIR = DOCS_DIR / "images"
DASHBOARD_DIR = PROJECT_ROOT / "dashboard"
SQL_ORACLE_DIR = PROJECT_ROOT / "sql" / "oracle"
POWERBI_DIR = PROJECT_ROOT / "powerbi"
NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"

# Reproducible random seed for synthetic dataset generation
RANDOM_SEED = 20250401

# Configurable Association Rule Mining Thresholds
DEFAULT_THRESHOLDS = {
    "min_support": 0.015,       # 1.5% of all valid baskets
    "min_confidence": 0.20,     # 20.0% directional confidence (A -> B)
    "min_lift": 1.20,           # Lift > 1.20 (meaningful positive lift above independence)
    "min_pair_baskets": 20,     # Minimum co-occurrence basket count to suppress rare-item noise
}
