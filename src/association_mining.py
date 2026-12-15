"""
Python Association Rule Mining Engine for Market Basket Analysis.

Computes exact single-item support, unordered product-pair affinity
(product_a_key < product_b_key), directional association rules (A -> B and B -> A),
category-level affinity, Top-10 ranked pairs, and rare-item threshold diagnostics.

Configurable thresholds default to `config.DEFAULT_THRESHOLDS` and can be
overridden via CLI flags (`--min-support`, `--min-confidence`, `--min-lift`,
`--min-pair-baskets`).
"""

from __future__ import annotations

import argparse
from collections import Counter
from itertools import combinations
import json

import pandas as pd

from config import DATA_CURATED_DIR, DEFAULT_THRESHOLDS, REPORTS_DIR


def run_mining(
    min_support: float = DEFAULT_THRESHOLDS["min_support"],
    min_confidence: float = DEFAULT_THRESHOLDS["min_confidence"],
    min_lift: float = DEFAULT_THRESHOLDS["min_lift"],
    min_pair_baskets: int = DEFAULT_THRESHOLDS["min_pair_baskets"],
) -> dict[str, object]:
    DATA_CURATED_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    df_baskets = pd.read_csv(DATA_CURATED_DIR / "fact_baskets.csv")
    df_items = pd.read_csv(DATA_CURATED_DIR / "fact_basket_items.csv")
    df_prod = pd.read_csv(DATA_CURATED_DIR / "dim_product.csv")

    total_baskets = int(len(df_baskets))
    single_item_baskets = int((df_baskets["is_single_item_basket"] == "Y").sum())
    multi_item_baskets = int((df_baskets["is_single_item_basket"] == "N").sum())

    # Defensive uniqueness check on (basket_key, product_key)
    dedup_items = df_items[["basket_key", "product_key", "quantity", "line_revenue"]].drop_duplicates(
        subset=["basket_key", "product_key"]
    )

    # Single-item counts and support
    item_basket_counts = dedup_items.groupby("product_key")["basket_key"].nunique().to_dict()
    item_units = dedup_items.groupby("product_key")["quantity"].sum().to_dict()
    item_rev = dedup_items.groupby("product_key")["line_revenue"].sum().to_dict()

    prod_lookup = df_prod.set_index("product_key").to_dict(orient="index")

    item_rows = []
    for pkey, info in prod_lookup.items():
        b_cnt = int(item_basket_counts.get(pkey, 0))
        item_rows.append(
            {
                "product_key": int(pkey),
                "product_id": info["product_id"],
                "product_name": info["product_name"],
                "category_name": info["category_name"],
                "department_name": info["department_name"],
                "unit_price": float(info["unit_price"]),
                "is_rare_item": info["is_rare_item"],
                "basket_count": b_cnt,
                "item_support": round(b_cnt / total_baskets, 8) if total_baskets else 0.0,
                "total_units": int(item_units.get(pkey, 0)),
                "total_revenue": round(float(item_rev.get(pkey, 0.0)), 2),
            }
        )
    df_item_support = pd.DataFrame(item_rows).sort_values(
        ["basket_count", "product_id"], ascending=[False, True]
    )
    df_item_support.to_csv(DATA_CURATED_DIR / "item_support.csv", index=False)

    # Pair co-occurrence counts across baskets
    # Single-item baskets have len(keys) == 1 -> combinations(keys, 2) yields 0 pairs.
    pair_counter: Counter[tuple[int, int]] = Counter()
    for _bkey, group in dedup_items.groupby("basket_key", sort=False):
        keys = sorted(int(k) for k in group["product_key"].tolist())
        if len(keys) < 2:
            continue
        for a, b in combinations(keys, 2):
            pair_counter[(a, b)] += 1

    pair_rows = []
    for (ka, kb), pair_cnt in pair_counter.items():
        pa = prod_lookup[ka]
        pb = prod_lookup[kb]
        ba = int(item_basket_counts[ka])
        bb = int(item_basket_counts[kb])
        sup_a = ba / total_baskets
        sup_b = bb / total_baskets
        pair_sup = pair_cnt / total_baskets
        conf_ab = pair_cnt / ba
        conf_ba = pair_cnt / bb
        lift = pair_sup / (sup_a * sup_b)
        leverage = pair_sup - (sup_a * sup_b)

        qualifies = (
            pair_sup >= min_support
            and pair_cnt >= min_pair_baskets
            and lift >= min_lift
            and max(conf_ab, conf_ba) >= min_confidence
        )
        involves_rare = pa["is_rare_item"] == "Y" or pb["is_rare_item"] == "Y"

        pair_rows.append(
            {
                "product_a_key": ka,
                "product_b_key": kb,
                "product_a_id": pa["product_id"],
                "product_b_id": pb["product_id"],
                "product_a_name": pa["product_name"],
                "product_b_name": pb["product_name"],
                "category_a": pa["category_name"],
                "category_b": pb["category_name"],
                "involves_rare_item": "Y" if involves_rare else "N",
                "total_eligible_baskets": total_baskets,
                "baskets_a": ba,
                "baskets_b": bb,
                "pair_baskets": int(pair_cnt),
                "support_a": round(sup_a, 8),
                "support_b": round(sup_b, 8),
                "pair_support": round(pair_sup, 8),
                "conf_a_to_b": round(conf_ab, 8),
                "conf_b_to_a": round(conf_ba, 8),
                "lift": round(lift, 8),
                "leverage": round(leverage, 8),
                "qualifies_default": "Y" if qualifies else "N",
            }
        )

    df_pairs = pd.DataFrame(pair_rows).sort_values(
        ["qualifies_default", "lift", "pair_baskets", "product_a_id", "product_b_id"],
        ascending=[False, False, False, True, True],
    ).reset_index(drop=True)

    # Assign rank among qualifying pairs (and NA / blank or full rank)
    qual_mask = df_pairs["qualifies_default"] == "Y"
    df_pairs["pair_rank"] = pd.NA
    df_pairs.loc[qual_mask, "pair_rank"] = range(1, int(qual_mask.sum()) + 1)
    df_pairs["pair_rank"] = df_pairs["pair_rank"].astype("Int64")

    cols_order = [
        "pair_rank",
        "product_a_key",
        "product_b_key",
        "product_a_id",
        "product_b_id",
        "product_a_name",
        "product_b_name",
        "category_a",
        "category_b",
        "involves_rare_item",
        "total_eligible_baskets",
        "baskets_a",
        "baskets_b",
        "pair_baskets",
        "support_a",
        "support_b",
        "pair_support",
        "conf_a_to_b",
        "conf_b_to_a",
        "lift",
        "leverage",
        "qualifies_default",
    ]
    df_pairs = df_pairs[cols_order]
    df_pairs.to_csv(DATA_CURATED_DIR / "product_pair_affinity.csv", index=False)

    df_qual_pairs = df_pairs[df_pairs["qualifies_default"] == "Y"].copy()
    df_top10 = df_qual_pairs.head(10).copy()
    df_top10.to_csv(DATA_CURATED_DIR / "top10_item_pairs.csv", index=False)

    # Directional rules table (2 ordered rules per unordered pair)
    rule_rows = []
    for row in df_pairs.itertuples(index=False):
        # Direction A -> B
        q_ab = (
            row.pair_support >= min_support
            and row.pair_baskets >= min_pair_baskets
            and row.conf_a_to_b >= min_confidence
            and row.lift >= min_lift
        )
        rule_rows.append(
            {
                "antecedent_key": row.product_a_key,
                "consequent_key": row.product_b_key,
                "antecedent_id": row.product_a_id,
                "consequent_id": row.product_b_id,
                "antecedent_name": row.product_a_name,
                "consequent_name": row.product_b_name,
                "antecedent_category": row.category_a,
                "consequent_category": row.category_b,
                "antecedent_baskets": row.baskets_a,
                "consequent_baskets": row.baskets_b,
                "pair_baskets": row.pair_baskets,
                "pair_support": row.pair_support,
                "confidence": row.conf_a_to_b,
                "lift": row.lift,
                "leverage": row.leverage,
                "qualifies_default": "Y" if q_ab else "N",
            }
        )
        # Direction B -> A
        q_ba = (
            row.pair_support >= min_support
            and row.pair_baskets >= min_pair_baskets
            and row.conf_b_to_a >= min_confidence
            and row.lift >= min_lift
        )
        rule_rows.append(
            {
                "antecedent_key": row.product_b_key,
                "consequent_key": row.product_a_key,
                "antecedent_id": row.product_b_id,
                "consequent_id": row.product_a_id,
                "antecedent_name": row.product_b_name,
                "consequent_name": row.product_a_name,
                "antecedent_category": row.category_b,
                "consequent_category": row.category_a,
                "antecedent_baskets": row.baskets_b,
                "consequent_baskets": row.baskets_a,
                "pair_baskets": row.pair_baskets,
                "pair_support": row.pair_support,
                "confidence": row.conf_b_to_a,
                "lift": row.lift,
                "leverage": row.leverage,
                "qualifies_default": "Y" if q_ba else "N",
            }
        )

    df_rules = (
        pd.DataFrame(rule_rows)
        .sort_values(
            ["qualifies_default", "lift", "confidence", "pair_baskets", "antecedent_id", "consequent_id"],
            ascending=[False, False, False, False, True, True],
        )
        .reset_index(drop=True)
    )
    df_rules.insert(0, "rule_id", [f"RULE-{i:04d}" for i in range(1, len(df_rules) + 1)])
    df_rules.to_csv(DATA_CURATED_DIR / "association_rules.csv", index=False)

    # Category-level affinity (distinct baskets containing both category_a and category_b)
    cat_basket_df = dedup_items.merge(df_prod[["product_key", "category_name"]], on="product_key", how="left")[
        ["basket_key", "category_name"]
    ].drop_duplicates()
    cat_counts = cat_basket_df.groupby("category_name")["basket_key"].nunique().to_dict()
    cat_pair_counter: Counter[tuple[str, str]] = Counter()
    for _bkey, grp in cat_basket_df.groupby("basket_key", sort=False):
        cats = sorted(grp["category_name"].tolist())
        if len(cats) < 2:
            continue
        for ca, cb in combinations(cats, 2):
            cat_pair_counter[(ca, cb)] += 1

    cat_rows = []
    for (ca, cb), cnt in cat_pair_counter.items():
        ba = int(cat_counts[ca])
        bb = int(cat_counts[cb])
        sup_a = ba / total_baskets
        sup_b = bb / total_baskets
        psup = cnt / total_baskets
        cat_rows.append(
            {
                "category_a": ca,
                "category_b": cb,
                "baskets_a": ba,
                "baskets_b": bb,
                "pair_baskets": int(cnt),
                "pair_support": round(psup, 6),
                "conf_a_to_b": round(cnt / ba, 6),
                "conf_b_to_a": round(cnt / bb, 6),
                "lift": round(psup / (sup_a * sup_b), 6),
            }
        )
    df_cat_pairs = pd.DataFrame(cat_rows).sort_values(["pair_baskets", "lift"], ascending=[False, False])
    df_cat_pairs.to_csv(DATA_CURATED_DIR / "category_pair_affinity.csv", index=False)

    # Rare-item diagnostic summary
    rare_pairs_unfiltered = df_pairs[df_pairs["involves_rare_item"] == "Y"]
    rare_pairs_qualifying = df_qual_pairs[df_qual_pairs["involves_rare_item"] == "Y"]

    summary = {
        "thresholds": {
            "min_support": min_support,
            "min_confidence": min_confidence,
            "min_lift": min_lift,
            "min_pair_baskets": min_pair_baskets,
        },
        "total_eligible_baskets": total_baskets,
        "single_item_baskets": single_item_baskets,
        "multi_item_baskets": multi_item_baskets,
        "distinct_active_products": int(len(df_item_support[df_item_support["basket_count"] > 0])),
        "total_observed_unordered_pairs": int(len(df_pairs)),
        "qualifying_unordered_pairs": int(len(df_qual_pairs)),
        "total_directional_rules": int(len(df_rules)),
        "qualifying_directional_rules": int((df_rules["qualifies_default"] == "Y").sum()),
        "rare_item_pairs_unfiltered": int(len(rare_pairs_unfiltered)),
        "rare_item_pairs_qualifying": int(len(rare_pairs_qualifying)),
        "max_unfiltered_rare_lift": round(float(rare_pairs_unfiltered["lift"].max()), 2)
        if not rare_pairs_unfiltered.empty
        else 0.0,
        "top10_pairs": df_top10[
            [
                "pair_rank",
                "product_a_name",
                "product_b_name",
                "pair_baskets",
                "pair_support",
                "conf_a_to_b",
                "conf_b_to_a",
                "lift",
            ]
        ].to_dict(orient="records"),
    }

    with open(REPORTS_DIR / "mba_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("Association mining completed:")
    print(f"  - Eligible baskets: {total_baskets} (single-item: {single_item_baskets}, multi-item: {multi_item_baskets})")
    print(f"  - Observed unordered pairs: {len(df_pairs)} | Qualifying pairs: {len(df_qual_pairs)}")
    print(f"  - Qualifying directional rules: {summary['qualifying_directional_rules']}")
    print(f"  - Rare-item pairs unfiltered: {summary['rare_item_pairs_unfiltered']} (max lift: {summary['max_unfiltered_rare_lift']}x) -> qualifying after thresholds: {summary['rare_item_pairs_qualifying']}")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Market Basket Association Rule Mining.")
    parser.add_argument("--min-support", type=float, default=DEFAULT_THRESHOLDS["min_support"])
    parser.add_argument("--min-confidence", type=float, default=DEFAULT_THRESHOLDS["min_confidence"])
    parser.add_argument("--min-lift", type=float, default=DEFAULT_THRESHOLDS["min_lift"])
    parser.add_argument("--min-pair-baskets", type=int, default=DEFAULT_THRESHOLDS["min_pair_baskets"])
    args = parser.parse_args()
    run_mining(
        min_support=args.min_support,
        min_confidence=args.min_confidence,
        min_lift=args.min_lift,
        min_pair_baskets=args.min_pair_baskets,
    )


if __name__ == "__main__":
    main()
