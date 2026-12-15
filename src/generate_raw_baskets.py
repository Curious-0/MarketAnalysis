"""
Reproducible Synthetic Grocery & E-Commerce Basket Transaction Generator.

PROVENANCE & LIMITATIONS:
- Generates a clearly labeled SYNTHETIC retail basket dataset (`data/raw/raw_retail_baskets.csv`)
  covering 2025-07-01 through 2025-12-31 using a fixed random seed (`RANDOM_SEED`).
- Models realistic shopping missions, single-item convenience trips, rare long-tail
  specialty items, exact duplicate POS retry rows, split/repeated SKU lines within
  the same basket, whitespace/casing inconsistencies, and void/invalid rows.
- Not real customer data; intended for demonstrating Market Basket Analysis ETL,
  SQL self-joins, Python-vs-SQL reconciliation, and BI dashboard design.
"""

from __future__ import annotations

import csv
from datetime import datetime, timedelta
from pathlib import Path
import random

from config import DATA_RAW_DIR, RANDOM_SEED

STORES = [
    ("STR-01", "Downtown Flagship", "Urban Core", "In-Store", 0.32),
    ("STR-02", "Suburban Market", "North Suburbs", "In-Store", 0.30),
    ("STR-03", "Westside Express", "West Metro", "In-Store", 0.18),
    ("STR-04", "FreshCart Online", "Metro Delivery", "E-Commerce", 0.20),
]

# Canonical Catalog: (product_id, product_name, category_name, department_name, unit_price, is_rare_item)
CATALOG = [
    ("SKU-101", "Whole Milk", "Dairy & Eggs", "Fresh", 3.79, "N"),
    ("SKU-102", "Greek Yogurt", "Dairy & Eggs", "Fresh", 4.49, "N"),
    ("SKU-103", "Free-Range Eggs", "Dairy & Eggs", "Fresh", 4.99, "N"),
    ("SKU-104", "Cheddar Cheese", "Dairy & Eggs", "Fresh", 4.29, "N"),
    ("SKU-105", "Salted Butter", "Dairy & Eggs", "Fresh", 4.19, "N"),
    ("SKU-106", "Sourdough Bread", "Bakery", "Fresh", 4.59, "N"),
    ("SKU-107", "Whole Wheat Bagels", "Bakery", "Fresh", 3.99, "N"),
    ("SKU-108", "Butter Croissants", "Bakery", "Fresh", 5.29, "N"),
    ("SKU-109", "Tortilla Wraps", "Bakery", "Fresh", 3.49, "N"),
    ("SKU-110", "Organic Bananas", "Produce", "Fresh", 1.89, "N"),
    ("SKU-111", "Hass Avocados", "Produce", "Fresh", 2.99, "N"),
    ("SKU-112", "Baby Spinach", "Produce", "Fresh", 3.49, "N"),
    ("SKU-113", "Roma Tomatoes", "Produce", "Fresh", 2.79, "N"),
    ("SKU-114", "Fresh Cilantro", "Produce", "Fresh", 1.49, "N"),
    ("SKU-115", "Red Onions", "Produce", "Fresh", 1.99, "N"),
    ("SKU-116", "Honeycrisp Apples", "Produce", "Fresh", 4.49, "N"),
    ("SKU-117", "Ground Coffee", "Beverages", "Beverages", 9.99, "N"),
    ("SKU-118", "Oat Milk", "Beverages", "Beverages", 4.29, "N"),
    ("SKU-119", "Sparkling Water", "Beverages", "Beverages", 5.49, "N"),
    ("SKU-120", "Orange Juice", "Beverages", "Beverages", 4.49, "N"),
    ("SKU-121", "Artisan Pasta", "Pantry & Dry Goods", "Center Store", 2.99, "N"),
    ("SKU-122", "Marinara Sauce", "Pantry & Dry Goods", "Center Store", 4.29, "N"),
    ("SKU-123", "Extra Virgin Olive Oil", "Pantry & Dry Goods", "Center Store", 11.99, "N"),
    ("SKU-124", "Basmati Rice", "Pantry & Dry Goods", "Center Store", 5.49, "N"),
    ("SKU-125", "Peanut Butter", "Pantry & Dry Goods", "Center Store", 4.79, "N"),
    ("SKU-126", "Strawberry Jam", "Pantry & Dry Goods", "Center Store", 3.99, "N"),
    ("SKU-127", "Tortilla Chips", "Snacks & Confectionery", "Center Store", 3.99, "N"),
    ("SKU-128", "Chunky Salsa", "Snacks & Confectionery", "Center Store", 3.49, "N"),
    ("SKU-129", "Dark Chocolate Bar", "Snacks & Confectionery", "Center Store", 3.79, "N"),
    ("SKU-130", "Chicken Breast", "Meat & Deli", "Fresh", 8.99, "N"),
    ("SKU-131", "Smoked Turkey Slices", "Meat & Deli", "Fresh", 5.99, "N"),
    # Rare / long-tail gourmet SKUs (< 0.5% basket prevalence)
    ("SKU-132", "Saffron Threads", "Gourmet Specialty", "Center Store", 14.99, "Y"),
    ("SKU-133", "Cardamom Pods", "Gourmet Specialty", "Center Store", 6.99, "Y"),
    ("SKU-134", "White Truffle Oil", "Gourmet Specialty", "Center Store", 18.99, "Y"),
    ("SKU-135", "Ceremonial Matcha", "Gourmet Specialty", "Beverages", 16.49, "Y"),
]

PRODUCT_BY_ID = {row[0]: row for row in CATALOG}
CORE_IDS = [row[0] for row in CATALOG if row[5] == "N"]

# Shopping missions: (weight, anchor_items_with_probs, optional_addons)
MISSIONS = [
    (
        "breakfast_classic",
        0.16,
        [("SKU-117", 0.78), ("SKU-101", 0.72), ("SKU-103", 0.62), ("SKU-108", 0.45), ("SKU-120", 0.40)],
    ),
    (
        "italian_pasta",
        0.15,
        [("SKU-121", 0.88), ("SKU-122", 0.74), ("SKU-123", 0.38), ("SKU-104", 0.35), ("SKU-112", 0.25)],
    ),
    (
        "taco_guac_night",
        0.14,
        [("SKU-127", 0.75), ("SKU-128", 0.65), ("SKU-111", 0.72), ("SKU-113", 0.58), ("SKU-114", 0.48), ("SKU-115", 0.45)],
    ),
    (
        "smoothie_healthy",
        0.13,
        [("SKU-110", 0.80), ("SKU-112", 0.66), ("SKU-102", 0.70), ("SKU-118", 0.42), ("SKU-116", 0.36)],
    ),
    (
        "deli_sandwich",
        0.12,
        [("SKU-106", 0.76), ("SKU-131", 0.68), ("SKU-104", 0.64), ("SKU-112", 0.34), ("SKU-119", 0.28)],
    ),
    (
        "pantry_pbj_brunch",
        0.11,
        [("SKU-125", 0.72), ("SKU-126", 0.68), ("SKU-106", 0.58), ("SKU-107", 0.35), ("SKU-105", 0.44), ("SKU-101", 0.40)],
    ),
    (
        "dinner_protein_prep",
        0.11,
        [("SKU-130", 0.78), ("SKU-124", 0.62), ("SKU-123", 0.52), ("SKU-115", 0.44), ("SKU-113", 0.38)],
    ),
    (
        "cafe_treat",
        0.08,
        [("SKU-117", 0.70), ("SKU-118", 0.66), ("SKU-129", 0.55), ("SKU-108", 0.40)],
    ),
]

SINGLE_ITEM_POOL = [
    ("SKU-119", 0.20),  # Sparkling Water
    ("SKU-110", 0.16),  # Organic Bananas
    ("SKU-117", 0.15),  # Ground Coffee
    ("SKU-101", 0.15),  # Whole Milk
    ("SKU-129", 0.12),  # Dark Chocolate Bar
    ("SKU-106", 0.10),  # Sourdough Bread
    ("SKU-116", 0.07),  # Honeycrisp Apples
    ("SKU-108", 0.05),  # Butter Croissants
]


def _weighted_choice(rng: random.Random, options: list[tuple[str, float]]) -> str:
    items, weights = zip(*options)
    return rng.choices(items, weights=weights, k=1)[0]


def _pick_store(rng: random.Random) -> tuple[str, str, str, str]:
    weights = [s[4] for s in STORES]
    chosen = rng.choices(STORES, weights=weights, k=1)[0]
    return chosen[0], chosen[1], chosen[2], chosen[3]


def _messy_text(rng: random.Random, text: str, apply_noise: bool) -> str:
    if not apply_noise:
        return text
    mode = rng.choice(["upper", "lower", "spaces", "dblspace"])
    if mode == "upper":
        return text.upper()
    if mode == "lower":
        return text.lower()
    if mode == "spaces":
        return f"  {text}  "
    return text.replace(" ", "   ")


def generate_raw_baskets(total_valid_baskets: int = 2400) -> dict[str, int]:
    rng = random.Random(RANDOM_SEED)
    DATA_RAW_DIR.mkdir(parents=True, exist_ok=True)

    start_date = datetime(2025, 7, 1)
    end_date = datetime(2025, 12, 31)
    total_days = (end_date - start_date).days + 1

    # Weight dates toward weekends and November/December seasonal uplift
    day_dates = [start_date + timedelta(days=i) for i in range(total_days)]
    day_weights = []
    for dt in day_dates:
        w = 1.35 if dt.weekday() >= 5 else 1.0
        if dt.month in (11, 12):
            w *= 1.25
        day_weights.append(w)

    mission_weights = [m[1] for m in MISSIONS]

    raw_rows: list[dict[str, object]] = []
    exact_dup_count = 0
    split_line_count = 0
    noisy_label_count = 0
    invalid_row_count = 0

    raw_seq = 1
    single_basket_target = int(total_valid_baskets * 0.18)  # ~18% single-item baskets

    # Pre-select specific basket indices for rare gourmet items so prevalence stays < 0.5%
    multi_indices = list(range(single_basket_target + 1, total_valid_baskets + 1))
    rare_saffron_cardamom_baskets = set(rng.sample(multi_indices, 4))
    remaining_for_rare = [i for i in multi_indices if i not in rare_saffron_cardamom_baskets]
    rare_saffron_only = set(rng.sample(remaining_for_rare, 3))
    rare_cardamom_only = set(rng.sample([i for i in remaining_for_rare if i not in rare_saffron_only], 3))
    rare_truffle_baskets = set(rng.sample(remaining_for_rare, 5))
    rare_matcha_baskets = set(rng.sample(remaining_for_rare, 6))

    # Shuffle basket order so single-item baskets are distributed evenly across dates
    basket_roles = ["SINGLE"] * single_basket_target + ["MULTI"] * (total_valid_baskets - single_basket_target)
    rng.shuffle(basket_roles)

    for b_idx in range(1, total_valid_baskets + 1):
        dt = rng.choices(day_dates, weights=day_weights, k=1)[0]
        hour = rng.randint(8, 21)
        minute = rng.randint(0, 59)
        second = rng.randint(0, 59)
        txn_ts = dt.replace(hour=hour, minute=minute, second=second).strftime("%Y-%m-%d %H:%M:%S")
        basket_id = f"BSK-{dt.strftime('%Y%m')}-{b_idx:05d}"
        store_id, store_name, _region, channel = _pick_store(rng)

        role = basket_roles[b_idx - 1]
        if role == "SINGLE":
            chosen_skus = [_weighted_choice(rng, SINGLE_ITEM_POOL)]
        else:
            mission = rng.choices(MISSIONS, weights=mission_weights, k=1)[0]
            chosen_skus = [sku for sku, prob in mission[2] if rng.random() < prob]
            # Guarantee at least 2 distinct items for MULTI baskets
            while len(chosen_skus) < 2:
                extra = rng.choice(CORE_IDS)
                if extra not in chosen_skus:
                    chosen_skus.append(extra)
            # Small random cross-aisle impulse add-on
            if rng.random() < 0.25:
                impulse = rng.choice(CORE_IDS)
                if impulse not in chosen_skus:
                    chosen_skus.append(impulse)

            # Rare-item injections
            if b_idx in rare_saffron_cardamom_baskets:
                chosen_skus.extend(["SKU-132", "SKU-133"])
            if b_idx in rare_saffron_only:
                chosen_skus.append("SKU-132")
            if b_idx in rare_cardamom_only:
                chosen_skus.append("SKU-133")
            if b_idx in rare_truffle_baskets:
                chosen_skus.append("SKU-134")
            if b_idx in rare_matcha_baskets:
                chosen_skus.append("SKU-135")
            # Keep unique list before intentional duplicate/split injection
            chosen_skus = list(dict.fromkeys(chosen_skus))

        line_num = 1
        for sku in chosen_skus:
            _, prod_name, cat_name, _dept, price, _rare = PRODUCT_BY_ID[sku]
            qty = 1 if rng.random() < 0.78 else rng.randint(2, 3)

            apply_noise = rng.random() < 0.04
            if apply_noise:
                noisy_label_count += 1

            row = {
                "raw_line_id": f"RAW-{raw_seq:06d}",
                "basket_id": basket_id,
                "line_number": line_num,
                "txn_timestamp": txn_ts,
                "store_id": store_id,
                "store_name": store_name,
                "channel": channel,
                "product_id": sku,
                "product_name_raw": _messy_text(rng, prod_name, apply_noise),
                "category_raw": _messy_text(rng, cat_name, apply_noise and rng.random() < 0.5),
                "quantity": qty,
                "unit_price": f"{price:.2f}",
                "line_status": "COMPLETED",
            }
            raw_rows.append(row)
            raw_seq += 1

            # Edge Case 1: Inject exact duplicate POS retry line (~1.2% of lines)
            if rng.random() < 0.012:
                dup_row = dict(row)
                dup_row["raw_line_id"] = f"RAW-{raw_seq:06d}"
                raw_rows.append(dup_row)
                raw_seq += 1
                exact_dup_count += 1

            # Edge Case 2: Inject repeated product line within same basket (new line_number, split scan)
            if rng.random() < 0.016:
                line_num += 1
                split_row = dict(row)
                split_row["raw_line_id"] = f"RAW-{raw_seq:06d}"
                split_row["line_number"] = line_num
                split_row["quantity"] = 1
                raw_rows.append(split_row)
                raw_seq += 1
                split_line_count += 1

            line_num += 1

        # Edge Case 3: Inject occasional void/cancelled/zero-qty line inside a basket
        if b_idx % 85 == 0:
            bad_sku = rng.choice(CORE_IDS)
            _, bad_name, bad_cat, _d, bad_price, _r = PRODUCT_BY_ID[bad_sku]
            mode = (b_idx // 85) % 4
            bad_row = {
                "raw_line_id": f"RAW-{raw_seq:06d}",
                "basket_id": basket_id if mode != 3 else "",
                "line_number": line_num,
                "txn_timestamp": txn_ts,
                "store_id": store_id,
                "store_name": store_name,
                "channel": channel,
                "product_id": bad_sku if mode != 2 else "",
                "product_name_raw": bad_name if mode != 2 else "",
                "category_raw": bad_cat,
                "quantity": 0 if mode == 0 else (-1 if mode == 1 else 1),
                "unit_price": f"{bad_price:.2f}",
                "line_status": "VOID" if mode == 1 else ("CANCELLED" if mode == 0 else "COMPLETED"),
            }
            raw_rows.append(bad_row)
            raw_seq += 1
            invalid_row_count += 1

    # Add a few standalone corrupted/voided baskets that have NO valid lines at all
    for k in range(1, 13):
        dt = day_dates[k * 12]
        txn_ts = dt.replace(hour=14, minute=15, second=0).strftime("%Y-%m-%d %H:%M:%S")
        bad_sku = CORE_IDS[k]
        _, bad_name, bad_cat, _d, bad_price, _r = PRODUCT_BY_ID[bad_sku]
        raw_rows.append(
            {
                "raw_line_id": f"RAW-{raw_seq:06d}",
                "basket_id": f"BSK-VOID-{k:04d}",
                "line_number": 1,
                "txn_timestamp": txn_ts,
                "store_id": "STR-01",
                "store_name": "Downtown Flagship",
                "channel": "In-Store",
                "product_id": bad_sku,
                "product_name_raw": bad_name,
                "category_raw": bad_cat,
                "quantity": 1 if k % 2 == 0 else -1,
                "unit_price": f"{bad_price:.2f}",
                "line_status": "CANCELLED" if k % 2 == 0 else "VOID",
            }
        )
        raw_seq += 1
        invalid_row_count += 1

    out_path = DATA_RAW_DIR / "raw_retail_baskets.csv"
    fieldnames = [
        "raw_line_id",
        "basket_id",
        "line_number",
        "txn_timestamp",
        "store_id",
        "store_name",
        "channel",
        "product_id",
        "product_name_raw",
        "category_raw",
        "quantity",
        "unit_price",
        "line_status",
    ]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(raw_rows)

    summary = {
        "raw_rows_written": len(raw_rows),
        "target_valid_baskets": total_valid_baskets,
        "exact_duplicate_lines_injected": exact_dup_count,
        "repeated_basket_product_lines_injected": split_line_count,
        "noisy_text_lines_injected": noisy_label_count,
        "invalid_void_lines_injected": invalid_row_count,
    }
    print("Generated synthetic raw dataset:", out_path)
    for k, v in summary.items():
        print(f"  - {k}: {v}")
    return summary


if __name__ == "__main__":
    generate_raw_baskets()
