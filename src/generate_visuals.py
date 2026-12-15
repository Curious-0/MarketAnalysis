"""
Generates high-resolution analytical figures (`reports/figures/*.png`) and the
Star Schema architecture diagram (`docs/images/star_schema_diagram.png`).
"""

from __future__ import annotations

import json
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd
import seaborn as sns

from config import DATA_CURATED_DIR, DOCS_IMAGES_DIR, FIGURES_DIR, REPORTS_DIR


def _setup_style() -> None:
    sns.set_theme(style="whitegrid")
    plt.rcParams["figure.dpi"] = 150
    plt.rcParams["axes.titlesize"] = 12
    plt.rcParams["axes.titleweight"] = "bold"
    plt.rcParams["font.family"] = "DejaVu Sans"


def draw_star_schema_diagram() -> None:
    DOCS_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(13.5, 7.8))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    fig.patch.set_facecolor("#F8FAFC")

    ax.text(
        50,
        95.5,
        "Market Basket Analysis: Retail Star Schema & Self-Join Model",
        ha="center",
        va="center",
        fontsize=15,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        50,
        91.5,
        "Grain: FACT_BASKETS (1 row/basket) | FACT_BASKET_ITEMS (1 row/unique basket_key, product_key) -> Self-Join Affinity Views",
        ha="center",
        va="center",
        fontsize=9.5,
        color="#475569",
    )

    def box(x: float, y: float, w: float, h: float, title: str, fields: list[str], header_color: str, fill_color: str) -> None:
        rect = mpatches.FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2",
            facecolor=fill_color, edgecolor=header_color, linewidth=1.8
        )
        ax.add_patch(rect)
        hdr = mpatches.FancyBboxPatch(
            (x, y + h - 5.5), w, 5.5, boxstyle="round,pad=0.4,rounding_size=1.0",
            facecolor=header_color, edgecolor=header_color, linewidth=1.0
        )
        ax.add_patch(hdr)
        ax.text(x + w / 2, y + h - 2.75, title, ha="center", va="center", color="white", fontsize=9.5, fontweight="bold")
        for idx, fld in enumerate(fields):
            ax.text(x + 1.2, y + h - 8.2 - idx * 3.1, fld, ha="left", va="center", color="#1E293B", fontsize=8.0, family="monospace")

    # Dimensions
    box(3, 62, 23, 22, "DIM_DATE", [
        "PK date_key (YYYYMMDD)",
        "   full_date, year_month",
        "   month_name, quarter",
        "   day_name, is_weekend",
    ], "#0284C7", "#FFFFFF")

    box(3, 18, 23, 22, "DIM_STORE", [
        "PK store_key",
        "UK store_id, store_name",
        "   region",
        "   channel (In-Store/ECom)",
    ], "#0284C7", "#FFFFFF")

    box(74, 55, 23, 27, "DIM_PRODUCT", [
        "PK product_key",
        "UK product_id, product_name",
        "   category_name",
        "   department_name",
        "   unit_price, is_rare_item",
    ], "#0D9488", "#FFFFFF")

    # Central Facts
    box(34, 54, 30, 29, "FACT_BASKETS (Header)", [
        "PK basket_key",
        "UK basket_id",
        "FK date_key, store_key",
        "   distinct_item_count",
        "   total_units, basket_revenue",
        "   is_single_item_basket (Y/N)",
    ], "#1D4ED8", "#EFF6FF")

    box(34, 14, 30, 30, "FACT_BASKET_ITEMS (Grain)", [
        "PK basket_item_key",
        "FK basket_key -> FACT_BASKETS",
        "FK product_key -> DIM_PRODUCT",
        "UK (basket_key, product_key)",
        "   quantity, line_revenue",
        "   merged_raw_lines (>=1)",
    ], "#4338CA", "#EEF2FF")

    # Analytical Self-Join Output Box
    box(72, 14, 25, 30, "VW_PRODUCT_PAIR_AFFINITY", [
        "Self-Join: a.product_key",
        "         < b.product_key",
        "pair_baskets, pair_support",
        "conf_a_to_b, conf_b_to_a",
        "lift, qualifies_default",
        "-> VW_DIRECTIONAL_RULES",
    ], "#059669", "#ECFDF5")

    # Connectors
    arrow_kw = dict(arrowstyle="-|>", color="#475569", lw=1.6, mutation_scale=13)
    ax.annotate("", xy=(33.5, 72), xytext=(26.5, 72), arrowprops=arrow_kw)
    ax.annotate("", xy=(33.5, 58), xytext=(26.5, 32), arrowprops=dict(arrowstyle="-|>", color="#475569", lw=1.6, mutation_scale=13, connectionstyle="angle,angleA=0,angleB=90,rad=6"))
    ax.annotate("", xy=(49, 44.5), xytext=(49, 53.5), arrowprops=arrow_kw)
    ax.annotate("", xy=(64.5, 35), xytext=(73.5, 68), arrowprops=dict(arrowstyle="-|>", color="#475569", lw=1.6, mutation_scale=13, connectionstyle="angle,angleA=180,angleB=90,rad=6"))
    ax.annotate("", xy=(71.5, 25), xytext=(64.5, 25), arrowprops=dict(arrowstyle="-|>", color="#059669", lw=2.0, mutation_scale=14))

    ax.text(49, 49, "1 : N", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#334155", bbox=dict(boxstyle="round,pad=0.2", fc="#F8FAFC", ec="#CBD5E1"))
    ax.text(68, 28.5, "Self-Join", ha="center", va="center", fontsize=8.0, fontweight="bold", color="#059669")

    plt.tight_layout()
    out_path = DOCS_IMAGES_DIR / "star_schema_diagram.png"
    fig.savefig(out_path, bbox_inches="tight", dpi=160)
    plt.close(fig)
    print(f"Saved diagram: {out_path}")


def generate_figures() -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    _setup_style()

    df_top10 = pd.read_csv(DATA_CURATED_DIR / "top10_item_pairs.csv")
    df_pairs = pd.read_csv(DATA_CURATED_DIR / "product_pair_affinity.csv")
    df_rules = pd.read_csv(DATA_CURATED_DIR / "association_rules.csv")
    df_cat = pd.read_csv(DATA_CURATED_DIR / "category_pair_affinity.csv")
    with open(REPORTS_DIR / "etl_audit_summary.json", encoding="utf-8") as f:
        etl_audit = json.load(f)

    # 1. Top 10 Item Pairs: Lift & Directional Confidence Asymmetry
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6.2), gridspec_kw={"width_ratios": [1.0, 1.15]})
    df_plot = df_top10.iloc[::-1].copy()
    labels = [f"{r.product_a_name} & {r.product_b_name}" for r in df_plot.itertuples()]
    y = np.arange(len(labels))

    bars = ax1.barh(y, df_plot["lift"], color="#0284C7", height=0.62)
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=9.5)
    ax1.set_xlabel("Lift (Multiplier over Independence)")
    ax1.set_title("Top 10 Qualifying Item Pairs by Lift")
    ax1.set_xlim(0, df_plot["lift"].max() * 1.18)
    for bar, r in zip(bars, df_plot.itertuples()):
        ax1.text(
            bar.get_width() + 0.12,
            bar.get_y() + bar.get_height() / 2,
            f"{r.lift:.2f}x ({int(r.pair_baskets)} bsk)",
            va="center",
            fontsize=8.5,
            color="#0F172A",
        )

    h = 0.34
    ax2.barh(y + h / 2, df_plot["conf_a_to_b"] * 100, height=h, label="Conf (A -> B)", color="#0D9488")
    ax2.barh(y - h / 2, df_plot["conf_b_to_a"] * 100, height=h, label="Conf (B -> A)", color="#6366F1")
    ax2.set_yticks(y)
    ax2.set_yticklabels([""] * len(labels))
    ax2.set_xlabel("Directional Confidence (%)")
    ax2.set_title("Directional Confidence Asymmetry (A -> B vs. B -> A)")
    ax2.set_xlim(0, 100)
    ax2.legend(loc="lower right")
    for idx, r in enumerate(df_plot.itertuples()):
        ax2.text(r.conf_a_to_b * 100 + 1.0, idx + h / 2, f"{r.conf_a_to_b*100:.1f}%", va="center", fontsize=8)
        ax2.text(r.conf_b_to_a * 100 + 1.0, idx - h / 2, f"{r.conf_b_to_a*100:.1f}%", va="center", fontsize=8)

    fig.suptitle("Top 10 Retail Product Pairs: Lift & Directional Confidence", fontsize=14, fontweight="bold", y=1.01)
    plt.tight_layout()
    fig.savefig(FIGURES_DIR / "01_top10_pairs_lift_and_confidence.png", bbox_inches="tight", dpi=150)
    plt.close(fig)

    # 2. Product-Pair Affinity Heatmap (Top 14 Most Active Products, Lift Matrix)
    top_prods = (
        pd.read_csv(DATA_CURATED_DIR / "item_support.csv")
        .head(14)["product_name"]
        .tolist()
    )
    qual_rules = df_rules[
        (df_rules["qualifies_default"] == "Y")
        & (df_rules["antecedent_name"].isin(top_prods))
        & (df_rules["consequent_name"].isin(top_prods))
    ]
    mat = qual_rules.pivot(index="antecedent_name", columns="consequent_name", values="lift").reindex(
        index=top_prods, columns=top_prods
    )
    fig, ax = plt.subplots(figsize=(11.5, 9.0))
    sns.heatmap(
        mat,
        annot=True,
        fmt=".2f",
        cmap="YlGnBu",
        linewidths=0.5,
        linecolor="#E2E8F0",
        cbar_kws={"label": "Lift (Qualifying Pairs)"},
        mask=mat.isna(),
        ax=ax,
    )
    ax.set_facecolor("#F1F5F9")
    ax.set_title("Product-Pair Lift Matrix (Top 14 Core Products, Qualifying Pairs Only)", pad=14)
    ax.set_xlabel("Consequent Product (B)")
    ax.set_ylabel("Antecedent Product (A)")
    plt.xticks(rotation=35, ha="right", fontsize=9)
    plt.yticks(rotation=0, fontsize=9)
    plt.tight_layout()
    fig.savefig(FIGURES_DIR / "02_product_pair_affinity_heatmap.png", bbox_inches="tight", dpi=150)
    plt.close(fig)

    # 3. Support vs Lift Scatterplot (Highlighting Qualifying vs Non-Qualifying & Rare-Item Noise)
    fig, ax = plt.subplots(figsize=(10.5, 6.2))
    df_pairs["group"] = np.where(
        df_pairs["involves_rare_item"] == "Y",
        "Rare-Item Pair (Filtered Noise)",
        np.where(df_pairs["qualifies_default"] == "Y", "Qualifying Pair", "Below Threshold (Core)"),
    )
    palette = {
        "Qualifying Pair": "#0284C7",
        "Below Threshold (Core)": "#94A3B8",
        "Rare-Item Pair (Filtered Noise)": "#EF4444",
    }
    for grp, sub in df_pairs.groupby("group"):
        ax.scatter(
            sub["pair_support"] * 100,
            sub["lift"],
            s=np.clip(sub["pair_baskets"] * 1.4, 25, 300),
            c=palette[grp],
            alpha=0.78 if grp != "Below Threshold (Core)" else 0.45,
            edgecolors="white",
            linewidth=0.7,
            label=f"{grp} (n={len(sub)})",
        )
    ax.axvline(1.5, color="#0F172A", linestyle="--", linewidth=1.2, label="Min Support (1.5%)")
    ax.axhline(1.2, color="#059669", linestyle=":", linewidth=1.2, label="Min Lift (1.20)")
    ax.set_yscale("log")
    ax.set_xlabel("Pair Support (% of Eligible Baskets)")
    ax.set_ylabel("Lift (Log Scale)")
    ax.set_title("Support vs. Lift Across All 501 Observed Pairs (Rare-Item Spike Illustration)")
    # Annotate well-separated flagship pairs without text overlap
    offsets = [
        (0, (24, 46)),   # Rank 1: Basmati Rice + Chicken Breast (high right)
        (1, (-32, 22)),  # Rank 2: Peanut Butter + Strawberry Jam (mid)
        (2, (-45, 36)),  # Rank 3: Whole Wheat Bagels + Peanut Butter (open upper left)
        (7, (-60, -32)), # Rank 8: Artisan Pasta + Marinara Sauce (far right below)
    ]
    for rank_idx, xyoff in offsets:
        if rank_idx < len(df_top10):
            r = df_top10.iloc[rank_idx]
            ax.annotate(
                f"#{int(r.pair_rank)} {r.product_a_name} + {r.product_b_name}",
                (r.pair_support * 100, r.lift),
                xytext=xyoff,
                textcoords="offset points",
                fontsize=7.8,
                color="#0F172A",
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#CBD5E1", alpha=0.9),
                arrowprops=dict(arrowstyle="-", color="#64748B", lw=0.8),
            )
    ax.set_ylim(0.02, 360)
    rare_top = df_pairs[df_pairs["involves_rare_item"] == "Y"].sort_values("lift", ascending=False).head(1)
    for r in rare_top.itertuples():
        ax.annotate(
            f"{r.product_a_name} + {r.product_b_name}\n({int(r.pair_baskets)} bsk, {r.lift:.0f}x lift!)",
            (r.pair_support * 100, r.lift),
            xytext=(10, -14),
            textcoords="offset points",
            fontsize=8,
            color="#B91C1C",
            fontweight="bold",
        )
    ax.legend(loc="upper right", fontsize=8.5)
    plt.tight_layout()
    fig.savefig(FIGURES_DIR / "03_support_vs_lift_and_rare_items.png", bbox_inches="tight", dpi=150)
    plt.close(fig)

    # 4. Category Cross-Shopping & Data-Quality Audit Summary
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.6))
    top_cats = df_cat.head(10).iloc[::-1]
    cat_labels = [f"{r.category_a} + {r.category_b}" for r in top_cats.itertuples()]
    ax1.barh(cat_labels, top_cats["pair_baskets"], color="#0D9488", height=0.62)
    ax1.set_xlabel("Co-Occurring Baskets")
    ax1.set_title("Top 10 Cross-Category Co-Occurrences")
    for idx, r in enumerate(top_cats.itertuples()):
        ax1.text(r.pair_baskets + 8, idx, f"{int(r.pair_baskets)} (Lift {r.lift:.2f}x)", va="center", fontsize=8)
    ax1.set_xlim(0, top_cats["pair_baskets"].max() * 1.25)

    stages = [
        "Raw POS\nLines",
        "Valid Lines\n(Post-Void)",
        "Exact Row\nDedup",
        "Unique SKU\nPer Basket",
    ]
    counts = [
        etl_audit["raw_lines_ingested"],
        etl_audit["valid_lines_post_quarantine"],
        etl_audit["lines_after_exact_dedup"],
        etl_audit["curated_fact_basket_items_rows"],
    ]
    colors = ["#64748B", "#F59E0B", "#0284C7", "#10B981"]
    bars = ax2.bar(stages, counts, color=colors, width=0.52)
    ax2.set_ylabel("Row Count")
    ax2.set_title("ETL Cleaning Waterfall (Duplicate & Void Protection)")
    ax2.tick_params(axis="x", labelsize=9)
    ax2.set_ylim(0, max(counts) * 1.14)
    for bar, val in zip(bars, counts):
        ax2.text(bar.get_x() + bar.get_width() / 2, val + 90, f"{val:,}", ha="center", fontsize=9.5, fontweight="bold")

    plt.tight_layout()
    fig.savefig(FIGURES_DIR / "04_category_affinity_and_data_quality.png", bbox_inches="tight", dpi=150)
    plt.close(fig)
    print("Generated all 4 analytical figures in reports/figures/")


if __name__ == "__main__":
    draw_star_schema_diagram()
    generate_figures()
