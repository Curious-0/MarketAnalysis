"""
Builds a self-contained, offline Interactive Market Basket Analysis Dashboard
(`dashboard/index.html`) backed directly by curated Star Schema outputs in `data/curated/`.

All KPIs, Top-10 pairs, Product-Pair Matrix heatmap, Support-vs-Lift scatterplot,
Category Affinity bar chart, and Directional Rules dynamically recompute in-browser
from the curated basket-item records when filters or threshold sliders change.
"""

from __future__ import annotations

import json

import pandas as pd
import plotly

from config import DASHBOARD_DIR, DATA_CURATED_DIR, DEFAULT_THRESHOLDS, REPORTS_DIR


def build_dashboard() -> None:
    DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)

    df_baskets = pd.read_csv(DATA_CURATED_DIR / "fact_baskets.csv")
    df_items = pd.read_csv(DATA_CURATED_DIR / "fact_basket_items.csv")
    df_prod = pd.read_csv(DATA_CURATED_DIR / "dim_product.csv")
    df_store = pd.read_csv(DATA_CURATED_DIR / "dim_store.csv")

    with open(REPORTS_DIR / "verification_audit.json", encoding="utf-8") as f:
        verify_audit = json.load(f)
    with open(REPORTS_DIR / "etl_audit_summary.json", encoding="utf-8") as f:
        etl_audit = json.load(f)

    # Compact payload: basket metadata + per-basket product_key list
    basket_items_grouped = (
        df_items.groupby("basket_key")["product_key"]
        .apply(lambda s: sorted(int(x) for x in s.tolist()))
        .to_dict()
    )
    store_lookup = df_store.set_index("store_key").to_dict(orient="index")

    baskets_payload = []
    for row in df_baskets.itertuples(index=False):
        st = store_lookup[int(row.store_key)]
        baskets_payload.append(
            {
                "k": int(row.basket_key),
                "m": row.year_month,
                "s": int(row.store_key),
                "ch": st["channel"],
                "sn": st["store_name"],
                "rev": float(row.basket_revenue),
                "items": basket_items_grouped.get(int(row.basket_key), []),
            }
        )

    products_payload = [
        {
            "k": int(r.product_key),
            "id": r.product_id,
            "name": r.product_name,
            "cat": r.category_name,
            "dept": r.department_name,
            "price": float(r.unit_price),
            "rare": r.is_rare_item == "Y",
        }
        for r in df_prod.sort_values("product_key").itertuples(index=False)
    ]

    stores_payload = [
        {"k": int(r.store_key), "id": r.store_id, "name": r.store_name, "ch": r.channel}
        for r in df_store.sort_values("store_key").itertuples(index=False)
    ]

    plotly_js = plotly.offline.get_plotlyjs()

    data_json = json.dumps(
        {
            "products": products_payload,
            "stores": stores_payload,
            "baskets": baskets_payload,
            "defaults": DEFAULT_THRESHOLDS,
            "verification": {
                "status": verify_audit["verification_status"],
                "pairs_matched": verify_audit["python_all_unordered_pairs"],
                "max_lift_diff": verify_audit["max_abs_diff_lift"],
            },
            "etl": {
                "raw_lines": etl_audit["raw_lines_ingested"],
                "quarantined": etl_audit["quarantined_invalid_lines"],
                "exact_dups_removed": etl_audit["exact_duplicate_lines_removed"],
                "repeated_skus_merged": etl_audit["repeated_basket_product_lines_merged"],
            },
        },
        separators=(",", ":"),
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Market Basket Analysis: Retail Product Affinity Dashboard</title>
<style>
  :root {{
    --bg: #0B1120; --card: #111827; --card-alt: #1E293B; --text: #F1F5F9;
    --blue: #38BDF8; --indigo: #818CF8; --teal: #14B8A6; --amber: #F59E0B;
    --red: #EF4444; --green: #10B981; --muted: #94A3B8; --border: #1F2937;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); color-scheme: dark; }}
  header {{ background: linear-gradient(135deg, #090E1A 0%, #0C4A6E 100%); color: #F8FAFC; padding: 18px 28px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; border-bottom: 1px solid #1E293B; }}
  header h1 {{ margin: 0; font-size: 20px; font-weight: 700; letter-spacing: -0.2px; }}
  header p {{ margin: 4px 0 0; font-size: 12.5px; color: #CBD5E1; }}
  .badges {{ display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }}
  .badge-ok {{ background: rgba(16, 185, 129, 0.18); border: 1px solid #10B981; color: #6EE7B7; padding: 6px 12px; border-radius: 999px; font-size: 12px; font-weight: 600; }}
  .badge-syn {{ background: rgba(56, 189, 248, 0.16); border: 1px solid #38BDF8; color: #BAE6FD; padding: 6px 12px; border-radius: 999px; font-size: 12px; font-weight: 600; }}
  .container {{ max-width: 1460px; margin: 0 auto; padding: 18px 24px 42px; }}

  .panel {{ background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 14px 18px; margin-bottom: 16px; box-shadow: 0 4px 16px rgba(0,0,0,0.35); }}
  .filter-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 12px; margin-bottom: 12px; }}
  .slider-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; padding-top: 12px; border-top: 1px solid var(--border); }}
  .ctrl label {{ display: flex; justify-content: space-between; font-size: 11px; font-weight: 700; text-transform: uppercase; color: var(--muted); margin-bottom: 5px; letter-spacing: 0.4px; }}
  .ctrl label span.val-tag {{ color: var(--blue); font-size: 12px; }}
  .ctrl select, .ctrl button {{ width: 100%; padding: 8px 10px; border: 1px solid #334155; border-radius: 6px; font-size: 13px; background: #0F172A; color: var(--text); }}
  .ctrl select:focus {{ outline: none; border-color: var(--blue); }}
  .ctrl input[type="range"] {{ width: 100%; accent-color: var(--blue); cursor: pointer; }}
  .ctrl button {{ background: rgba(56, 189, 248, 0.16); color: #7DD3FC; border-color: rgba(56, 189, 248, 0.4); font-weight: 600; cursor: pointer; margin-top: 19px; transition: background 0.15s; }}
  .ctrl button:hover {{ background: rgba(56, 189, 248, 0.28); }}

  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; margin-bottom: 16px; }}
  .kpi {{ background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 15px 18px; box-shadow: 0 4px 16px rgba(0,0,0,0.35); border-top: 3px solid var(--blue); }}
  .kpi.teal {{ border-top-color: var(--teal); }}
  .kpi.indigo {{ border-top-color: var(--indigo); }}
  .kpi.amber {{ border-top-color: var(--amber); }}
  .kpi .lbl {{ font-size: 11.5px; font-weight: 700; text-transform: uppercase; color: var(--muted); }}
  .kpi .val {{ font-size: 27px; font-weight: 800; margin: 6px 0 3px; color: #F8FAFC; }}
  .kpi .sub {{ font-size: 12px; color: var(--muted); }}

  .grid-2 {{ display: grid; grid-template-columns: 1.08fr 1fr; gap: 16px; margin-bottom: 16px; }}
  .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 16px; box-shadow: 0 4px 16px rgba(0,0,0,0.35); }}
  .card-hdr {{ display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; margin-bottom: 10px; }}
  .card h2 {{ margin: 0; font-size: 15px; font-weight: 700; color: #F8FAFC; }}
  .sub-note {{ font-size: 12px; color: var(--muted); }}
  .toggle-group {{ display: inline-flex; border: 1px solid #334155; border-radius: 6px; overflow: hidden; }}
  .toggle-btn {{ background: #0F172A; color: var(--muted); border: none; padding: 5px 10px; font-size: 11.5px; font-weight: 600; cursor: pointer; }}
  .toggle-btn.active {{ background: #0284C7; color: #FFFFFF; }}

  table {{ width: 100%; border-collapse: collapse; font-size: 12.8px; }}
  th, td {{ padding: 8px 10px; border-bottom: 1px solid var(--border); text-align: left; color: var(--text); }}
  th {{ background: var(--card-alt); font-size: 11px; text-transform: uppercase; color: var(--muted); font-weight: 700; position: sticky; top: 0; }}
  tr:hover td {{ background: rgba(30, 41, 59, 0.55); }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  .pill {{ padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700; display: inline-block; }}
  .pill-lift {{ background: rgba(56, 189, 248, 0.16); color: #7DD3FC; border: 1px solid rgba(56, 189, 248, 0.35); }}
  .pill-rare {{ background: rgba(239, 68, 68, 0.18); color: #FCA5A5; border: 1px solid rgba(239, 68, 68, 0.35); }}
  .pill-cat {{ background: rgba(20, 184, 166, 0.15); color: #5EEAD4; border: 1px solid rgba(20, 184, 166, 0.3); }}

  .empty-state {{ text-align: center; padding: 34px 20px; border: 1px dashed #334155; border-radius: 8px; background: rgba(15, 23, 42, 0.65); color: #CBD5E1; display: flex; flex-direction: column; justify-content: center; align-items: center; min-height: 220px; height: 100%; }}
  .empty-state h3 {{ margin: 0 0 8px; font-size: 15px; color: #F8FAFC; }}
  .empty-state p {{ margin: 0 0 12px; font-size: 13px; color: var(--muted); }}
  .empty-state button {{ background: #0284C7; color: white; border: none; padding: 7px 14px; border-radius: 6px; font-weight: 600; cursor: pointer; }}

  .guide-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; margin-top: 8px; }}
  .guide-box {{ background: #0F172A; border: 1px solid #1E293B; border-radius: 8px; padding: 12px 14px; font-size: 12.5px; line-height: 1.5; color: #CBD5E1; }}
  .guide-box strong {{ color: #F8FAFC; }}
  .warn-box {{ border-left: 3px solid var(--amber); }}

  @media (max-width: 1020px) {{ .grid-2 {{ grid-template-columns: 1fr; }} }}
</style>
</head>
<body>
<header>
  <div>
    <h1>Market Basket Analysis: Retail Product Affinity Dashboard</h1>
    <p>Python Association Rule Mining &bull; Oracle SQL Self-Join Verification &bull; Interactive Product-Pair &amp; Threshold Explorer</p>
  </div>
  <div class="badges">
    <span class="badge-syn">Synthetic Grocery Dataset (Jul–Dec 2025)</span>
    <span class="badge-ok" id="verifyBadge">Python vs SQL: PASSED</span>
  </div>
</header>

<div class="container">
  <!-- Filters & Threshold Sliders -->
  <div class="panel">
    <div class="filter-grid">
      <div class="ctrl">
        <label for="fMonth">Period (Month)</label>
        <select id="fMonth"><option value="ALL">All Months (Jul–Dec 2025)</option></select>
      </div>
      <div class="ctrl">
        <label for="fChannel">Channel / Store</label>
        <select id="fChannel">
          <option value="ALL">All Channels &amp; Stores</option>
          <option value="CH:In-Store">In-Store Only</option>
          <option value="CH:E-Commerce">E-Commerce Only</option>
        </select>
      </div>
      <div class="ctrl">
        <label for="fCategory">Product Category</label>
        <select id="fCategory"><option value="ALL">All Categories</option></select>
      </div>
      <div class="ctrl">
        <label for="fProduct">Focus Product</label>
        <select id="fProduct"><option value="ALL">All Products</option></select>
      </div>
      <div class="ctrl">
        <label for="fRare">Rare-Item Policy</label>
        <select id="fRare">
          <option value="INCLUDE">Include Rare Items (Governed by Thresholds)</option>
          <option value="EXCLUDE">Exclude Rare Items (&lt;0.5% Basket Share)</option>
        </select>
      </div>
      <div class="ctrl">
        <button id="resetBtn">Reset Filters &amp; Thresholds</button>
      </div>
    </div>

    <div class="slider-grid">
      <div class="ctrl">
        <label for="sMinSup">Min Pair Support <span class="val-tag" id="vMinSup">1.50%</span></label>
        <input id="sMinSup" type="range" min="0.1" max="8.0" step="0.1" value="1.5" />
      </div>
      <div class="ctrl">
        <label for="sMinConf">Min Directional Confidence <span class="val-tag" id="vMinConf">20%</span></label>
        <input id="sMinConf" type="range" min="5" max="85" step="1" value="20" />
      </div>
      <div class="ctrl">
        <label for="sMinLift">Min Lift <span class="val-tag" id="vMinLift">1.20x</span></label>
        <input id="sMinLift" type="range" min="1.0" max="8.0" step="0.1" value="1.2" />
      </div>
      <div class="ctrl">
        <label for="sMinCnt">Min Pair Baskets <span class="val-tag" id="vMinCnt">20</span></label>
        <input id="sMinCnt" type="range" min="2" max="80" step="1" value="20" />
      </div>
    </div>
  </div>

  <!-- KPI Cards -->
  <div class="kpis">
    <div class="kpi">
      <div class="lbl">Total Baskets (Denominator N)</div>
      <div class="val" id="kBaskets">0</div>
      <div class="sub" id="kBasketsSub">0 single-item &bull; 0 multi-item</div>
    </div>
    <div class="kpi teal">
      <div class="lbl">Distinct Active Products</div>
      <div class="val" id="kProducts">0</div>
      <div class="sub" id="kProductsSub">0 core &bull; 0 rare SKUs</div>
    </div>
    <div class="kpi indigo">
      <div class="lbl">Qualifying Item Pairs</div>
      <div class="val" id="kPairs">0</div>
      <div class="sub" id="kPairsSub">Out of 0 observed pairs</div>
    </div>
    <div class="kpi amber">
      <div class="lbl">Qualifying Association Rules</div>
      <div class="val" id="kRules">0</div>
      <div class="sub" id="kRulesSub">Directional A &rarr; B rules meeting thresholds</div>
    </div>
  </div>

  <!-- Top 10 Ranked Item Pairs -->
  <div class="card" style="margin-bottom:16px;">
    <div class="card-hdr">
      <div>
        <h2>Top 10 Qualifying Item Pairs (Ranked by Lift &amp; Co-Occurrence Baskets)</h2>
        <div class="sub-note" id="top10Note">Showing both directional confidences: Conf(A &rarr; B) vs. Conf(B &rarr; A).</div>
      </div>
      <span class="pill pill-lift" id="activeThreshPill"></span>
    </div>
    <div id="top10Container" style="overflow-x:auto;"></div>
  </div>

  <!-- Matrix Heatmap + Support vs Lift Scatter -->
  <div class="grid-2">
    <div class="card">
      <div class="card-hdr">
        <div>
          <h2>Product-Pair Matrix Heatmap</h2>
          <div class="sub-note">Rows = Antecedent (A), Columns = Consequent (B)</div>
        </div>
        <div class="toggle-group">
          <button class="toggle-btn active" id="mLiftBtn">Lift</button>
          <button class="toggle-btn" id="mConfBtn">Confidence (%)</button>
        </div>
      </div>
      <div id="matrixChart" style="height:430px;"></div>
    </div>
    <div class="card">
      <div class="card-hdr">
        <div>
          <h2>Support vs. Lift Scatterplot</h2>
          <div class="sub-note">Bubble size = Pair Baskets; hover for directional confidence</div>
        </div>
      </div>
      <div id="scatterChart" style="height:430px;"></div>
    </div>
  </div>

  <!-- Category Affinity + Directional Rules Table -->
  <div class="grid-2">
    <div class="card">
      <div class="card-hdr">
        <div>
          <h2>Category Cross-Shopping Affinity</h2>
          <div class="sub-note">Top cross-category basket pairings by co-occurrence &amp; lift</div>
        </div>
      </div>
      <div id="catChart" style="height:370px;"></div>
    </div>
    <div class="card">
      <div class="card-hdr">
        <div>
          <h2>Directional Association Rules Explorer (Top 25)</h2>
          <div class="sub-note">Sorted by Lift &amp; Confidence (A &rarr; B distinct from B &rarr; A)</div>
        </div>
      </div>
      <div id="rulesContainer" style="max-height:370px; overflow-y:auto;"></div>
    </div>
  </div>

  <!-- Presenter Guide, Metric Definitions & Association != Causation -->
  <div class="panel">
    <h2 style="margin:0 0 6px; font-size:15px;">Metric Definitions, Edge-Case Controls &amp; Presenter Interpretation Guide</h2>
    <div class="guide-grid">
      <div class="guide-box">
        <strong>1. Support &amp; Single-Item Baskets</strong><br/>
        <code>Pair Support = Baskets(A &cap; B) / N</code>, where <code>N</code> includes single-item baskets. Single-item baskets count toward total traffic and baseline item support, while producing <code>0</code> pairs in <code>a.product_key &lt; b.product_key</code> self-joins.
      </div>
      <div class="guide-box">
        <strong>2. Directional Confidence (Never Symmetric)</strong><br/>
        <code>Conf(A &rarr; B) = Baskets(A &cap; B) / Baskets(A)</code>.<br/>
        Buying <em>Marinara Sauce</em> often implies <em>Artisan Pasta</em> (higher confidence), while buying <em>Artisan Pasta</em> implies <em>Marinara Sauce</em> slightly less often because pasta also pairs with olive oil.
      </div>
      <div class="guide-box">
        <strong>3. Lift &amp; Rare-Item Thresholds</strong><br/>
        <code>Lift = Conf(A &rarr; B) / Support(B)</code>. Values <code>&gt; 1.0</code> indicate positive co-occurrence above random chance. Rare SKUs (&lt;0.5% support) can spike Lift from 2–4 baskets; raise <code>Min Support</code> or <code>Min Pair Baskets</code> to suppress fragile noise.
      </div>
      <div class="guide-box warn-box">
        <strong>4. Association Does Not Prove Causation</strong><br/>
        High Lift reflects co-occurrence driven by shared meal missions (e.g., taco night, pasta dinner, brunch) or store promotions—<strong>not</strong> proof that SKU A causes purchase of SKU B. Validate bundles or shelf moves with controlled A/B tests.
      </div>
    </div>
  </div>
</div>

<script>{plotly_js}</script>
<script>
const DATA = {data_json};
const PROD_MAP = Object.fromEntries(DATA.products.map(p => [p.k, p]));
const DEFAULTS = DATA.defaults;

const fMonth = document.getElementById("fMonth");
const fChannel = document.getElementById("fChannel");
const fCategory = document.getElementById("fCategory");
const fProduct = document.getElementById("fProduct");
const fRare = document.getElementById("fRare");
const resetBtn = document.getElementById("resetBtn");
const sMinSup = document.getElementById("sMinSup");
const sMinConf = document.getElementById("sMinConf");
const sMinLift = document.getElementById("sMinLift");
const sMinCnt = document.getElementById("sMinCnt");
const vMinSup = document.getElementById("vMinSup");
const vMinConf = document.getElementById("vMinConf");
const vMinLift = document.getElementById("vMinLift");
const vMinCnt = document.getElementById("vMinCnt");
const kBaskets = document.getElementById("kBaskets");
const kBasketsSub = document.getElementById("kBasketsSub");
const kProducts = document.getElementById("kProducts");
const kProductsSub = document.getElementById("kProductsSub");
const kPairs = document.getElementById("kPairs");
const kPairsSub = document.getElementById("kPairsSub");
const kRules = document.getElementById("kRules");
const kRulesSub = document.getElementById("kRulesSub");
const activeThreshPill = document.getElementById("activeThreshPill");
const top10Container = document.getElementById("top10Container");
const rulesContainer = document.getElementById("rulesContainer");
const mLiftBtn = document.getElementById("mLiftBtn");
const mConfBtn = document.getElementById("mConfBtn");

let state = {{
  month: "ALL",
  channel: "ALL",
  category: "ALL",
  product: "ALL",
  rare: "INCLUDE",
  minSup: DEFAULTS.min_support * 100,
  minConf: DEFAULTS.min_confidence * 100,
  minLift: DEFAULTS.min_lift,
  minCnt: DEFAULTS.min_pair_baskets,
  matrixMetric: "lift"
}};

function initControls() {{
  const months = [...new Set(DATA.baskets.map(b => b.m))].sort();
  months.forEach(m => fMonth.add(new Option(m, m)));

  DATA.stores.forEach(s => fChannel.add(new Option(`${{s.name}} (${{s.ch}})`, `ST:${{s.k}}`)));

  const cats = [...new Set(DATA.products.map(p => p.cat))].sort();
  cats.forEach(c => fCategory.add(new Option(c, c)));

  [...DATA.products].sort((a,b) => a.name.localeCompare(b.name)).forEach(p => {{
    const lbl = p.rare ? `${{p.name}} [Rare]` : p.name;
    fProduct.add(new Option(lbl, String(p.k)));
  }});

  document.getElementById("verifyBadge").textContent =
    `Python vs SQL: ${{DATA.verification.status}} (${{DATA.verification.pairs_matched}} pairs, Δ=${{DATA.verification.max_lift_diff.toFixed(2)}})`;

  syncSliders();
}}

function syncSliders() {{
  sMinSup.value = state.minSup;
  sMinConf.value = state.minConf;
  sMinLift.value = state.minLift;
  sMinCnt.value = state.minCnt;
  vMinSup.textContent = Number(state.minSup).toFixed(2) + "%";
  vMinConf.textContent = Number(state.minConf).toFixed(0) + "%";
  vMinLift.textContent = Number(state.minLift).toFixed(2) + "x";
  vMinCnt.textContent = String(state.minCnt);
}}

function resetAll() {{
  state.month = "ALL";
  state.channel = "ALL";
  state.category = "ALL";
  state.product = "ALL";
  state.rare = "INCLUDE";
  state.minSup = DEFAULTS.min_support * 100;
  state.minConf = DEFAULTS.min_confidence * 100;
  state.minLift = DEFAULTS.min_lift;
  state.minCnt = DEFAULTS.min_pair_baskets;
  fMonth.value = "ALL";
  fChannel.value = "ALL";
  fCategory.value = "ALL";
  fProduct.value = "ALL";
  fRare.value = "INCLUDE";
  syncSliders();
  render();
}}

function computeAnalytics() {{
  const baskets = DATA.baskets.filter(b => {{
    if (state.month !== "ALL" && b.m !== state.month) return false;
    if (state.channel.startsWith("CH:") && b.ch !== state.channel.slice(3)) return false;
    if (state.channel.startsWith("ST:") && b.s !== Number(state.channel.slice(3))) return false;
    return true;
  }});

  const N = baskets.length;
  let singleCnt = 0, multiCnt = 0;
  const itemCounts = new Map();
  const pairCounts = new Map();
  const catCounts = new Map();
  const catPairCounts = new Map();

  const focusProd = state.product === "ALL" ? null : Number(state.product);
  const focusCat = state.category === "ALL" ? null : state.category;

  for (const b of baskets) {{
    const items = state.rare === "EXCLUDE" ? b.items.filter(k => !PROD_MAP[k].rare) : b.items;
    if (items.length === 1) singleCnt++;
    else if (items.length >= 2) multiCnt++;

    const includeInCatCross = !focusProd || items.includes(focusProd);
    const seenCats = new Set();
    for (let i = 0; i < items.length; i++) {{
      const ka = items[i];
      itemCounts.set(ka, (itemCounts.get(ka) || 0) + 1);
      seenCats.add(PROD_MAP[ka].cat);
      for (let j = i + 1; j < items.length; j++) {{
        const kb = items[j];
        const key = ka + "|" + kb;
        pairCounts.set(key, (pairCounts.get(key) || 0) + 1);
      }}
    }}
    const catsArr = [...seenCats].sort();
    for (let i = 0; i < catsArr.length; i++) {{
      const ca = catsArr[i];
      catCounts.set(ca, (catCounts.get(ca) || 0) + 1);
      if (includeInCatCross) {{
        for (let j = i + 1; j < catsArr.length; j++) {{
          const cb = catsArr[j];
          const ckey = ca + "|" + cb;
          catPairCounts.set(ckey, (catPairCounts.get(ckey) || 0) + 1);
        }}
      }}
    }}
  }}

  const minSupDec = state.minSup / 100.0;
  const minConfDec = state.minConf / 100.0;
  const minLiftVal = Number(state.minLift);
  const minCntVal = Number(state.minCnt);

  const allPairs = [];
  const qualPairs = [];
  const qualRules = [];

  for (const [key, cnt] of pairCounts.entries()) {{
    const [kaStr, kbStr] = key.split("|");
    const ka = Number(kaStr), kb = Number(kbStr);
    const pa = PROD_MAP[ka], pb = PROD_MAP[kb];

    if (focusCat && pa.cat !== focusCat && pb.cat !== focusCat) continue;
    if (focusProd && ka !== focusProd && kb !== focusProd) continue;

    const ba = itemCounts.get(ka) || 0;
    const bb = itemCounts.get(kb) || 0;
    const supA = N > 0 ? ba / N : 0;
    const supB = N > 0 ? bb / N : 0;
    const pairSup = N > 0 ? cnt / N : 0;
    const confAB = ba > 0 ? cnt / ba : 0;
    const confBA = bb > 0 ? cnt / bb : 0;
    const lift = (supA > 0 && supB > 0) ? pairSup / (supA * supB) : 0;

    const pairObj = {{
      ka, kb, pa, pb, ba, bb, cnt, pairSup, confAB, confBA, lift,
      rare: pa.rare || pb.rare
    }};
    const passesBase = pairSup >= minSupDec && cnt >= minCntVal && lift >= minLiftVal;
    const pairQual = passesBase && Math.max(confAB, confBA) >= minConfDec;
    pairObj.qual = pairQual;
    allPairs.push(pairObj);
    if (pairQual) qualPairs.push(pairObj);

    if (passesBase && confAB >= minConfDec) {{
      qualRules.push({{
        ant: pa, con: pb, antB: ba, conB: bb, cnt, pairSup, conf: confAB, lift
      }});
    }}
    if (passesBase && confBA >= minConfDec) {{
      qualRules.push({{
        ant: pb, con: pa, antB: bb, conB: ba, cnt, pairSup, conf: confBA, lift
      }});
    }}
  }}

  qualPairs.sort((a,b) => (b.lift - a.lift) || (b.cnt - a.cnt) || a.pa.id.localeCompare(b.pa.id));
  qualRules.sort((a,b) => (b.lift - a.lift) || (b.conf - a.conf) || (b.cnt - a.cnt));

  const catPairs = [];
  for (const [ckey, cnt] of catPairCounts.entries()) {{
    const [ca, cb] = ckey.split("|");
    if (focusCat && ca !== focusCat && cb !== focusCat) continue;
    const ba = catCounts.get(ca) || 0;
    const bb = catCounts.get(cb) || 0;
    const psup = N > 0 ? cnt / N : 0;
    const lift = (ba > 0 && bb > 0 && N > 0) ? psup / ((ba / N) * (bb / N)) : 0;
    catPairs.push({{ ca, cb, cnt, psup, lift }});
  }}
  catPairs.sort((a,b) => (b.cnt - a.cnt) || (b.lift - a.lift));

  const activeProds = [...itemCounts.keys()].map(k => PROD_MAP[k]);
  const rareActive = activeProds.filter(p => p.rare).length;

  return {{
    N, singleCnt, multiCnt,
    activeProdCount: activeProds.length,
    rareActive,
    allPairs, qualPairs, qualRules, catPairs, itemCounts
  }};
}}

function emptyStateHtml(title, msg) {{
  return `<div class="empty-state"><h3>${{title}}</h3><p>${{msg}}</p><button onclick="resetAll()">Reset Thresholds &amp; Filters</button></div>`;
}}

function render() {{
  const res = computeAnalytics();
  const darkFont = {{ color: "#E2E8F0", family: "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" }};

  // KPIs
  kBaskets.textContent = res.N.toLocaleString();
  const singlePct = res.N > 0 ? (res.singleCnt / res.N * 100).toFixed(1) : "0.0";
  kBasketsSub.textContent = `${{res.singleCnt.toLocaleString()}} single-item (${{singlePct}}%) • ${{res.multiCnt.toLocaleString()}} multi-item`;
  kProducts.textContent = res.activeProdCount.toLocaleString();
  kProductsSub.textContent = `${{res.activeProdCount - res.rareActive}} core • ${{res.rareActive}} rare SKUs`;
  kPairs.textContent = res.qualPairs.length.toLocaleString();
  kPairsSub.textContent = `Out of ${{res.allPairs.length.toLocaleString()}} observed pairs`;
  kRules.textContent = res.qualRules.length.toLocaleString();
  kRulesSub.textContent = `Directional A → B rules passing active thresholds`;

  activeThreshPill.textContent = `Sup ≥ ${{Number(state.minSup).toFixed(1)}}% | Conf ≥ ${{state.minConf}}% | Lift ≥ ${{Number(state.minLift).toFixed(1)}}x | Min Baskets ≥ ${{state.minCnt}}`;

  // 1. Top 10 Pairs Table
  const top10 = res.qualPairs.slice(0, 10);
  if (top10.length === 0) {{
    top10Container.innerHTML = emptyStateHtml(
      "No Qualifying Item Pairs Found",
      "Your current filters or thresholds (Min Support, Min Confidence, Min Lift, or Min Pair Baskets) returned 0 qualifying pairs."
    );
  }} else {{
    top10Container.innerHTML = `<table>
      <thead><tr>
        <th>Rank</th><th>Product Pair (A &amp; B)</th><th>Categories</th>
        <th class="num">Pair Baskets</th><th class="num">Baskets A / B</th>
        <th class="num">Pair Support</th><th class="num">Conf (A &rarr; B)</th>
        <th class="num">Conf (B &rarr; A)</th><th class="num">Lift</th>
      </tr></thead>
      <tbody>` +
      top10.map((p, idx) => `<tr>
        <td><strong>#${{idx + 1}}</strong></td>
        <td><strong>${{p.pa.name}}</strong> &amp; <strong>${{p.pb.name}}</strong> ${{p.rare ? '<span class="pill pill-rare">RARE</span>' : ''}}</td>
        <td><span class="pill pill-cat">${{p.pa.cat}}</span> + <span class="pill pill-cat">${{p.pb.cat}}</span></td>
        <td class="num"><strong>${{p.cnt}}</strong></td>
        <td class="num">${{p.ba}} / ${{p.bb}}</td>
        <td class="num">${{(p.pairSup * 100).toFixed(2)}}%</td>
        <td class="num"><strong>${{(p.confAB * 100).toFixed(2)}}%</strong></td>
        <td class="num"><strong>${{(p.confBA * 100).toFixed(2)}}%</strong></td>
        <td class="num"><span class="pill pill-lift">${{p.lift.toFixed(3)}}x</span></td>
      </tr>`).join("") + `</tbody></table>`;
  }}

  // 2. Product-Pair Matrix Heatmap
  const matrixEl = document.getElementById("matrixChart");
  if (res.qualRules.length === 0) {{
    Plotly.purge(matrixEl);
    matrixEl.innerHTML = emptyStateHtml("No Pairs for Matrix Heatmap", "Lower Min Support, Min Confidence, or Min Lift to populate the product-pair matrix.");
  }} else {{
    matrixEl.innerHTML = "";
    const prodCounts = new Map();
    res.qualRules.forEach(r => {{
      prodCounts.set(r.ant.name, (prodCounts.get(r.ant.name) || 0) + r.cnt);
      prodCounts.set(r.con.name, (prodCounts.get(r.con.name) || 0) + r.cnt);
    }});
    const topNames = [...prodCounts.entries()].sort((a,b) => b[1] - a[1]).slice(0, 14).map(e => e[0]);
    const ruleMap = new Map(res.qualRules.map(r => [r.ant.name + "|" + r.con.name, r]));

    const z = topNames.map(rName => topNames.map(cName => {{
      const r = ruleMap.get(rName + "|" + cName);
      if (!r) return null;
      return state.matrixMetric === "lift" ? Number(r.lift.toFixed(3)) : Number((r.conf * 100).toFixed(2));
    }}));
    const hover = topNames.map(rName => topNames.map(cName => {{
      const r = ruleMap.get(rName + "|" + cName);
      if (!r) return "";
      return `${{r.ant.name}} &rarr; ${{r.con.name}}<br>Lift: ${{r.lift.toFixed(3)}}x<br>Conf: ${{(r.conf*100).toFixed(2)}}%<br>Support: ${{(r.pairSup*100).toFixed(2)}}% (${{r.cnt}} baskets)`;
    }}));

    Plotly.newPlot(matrixEl, [{{
      type: "heatmap",
      x: topNames,
      y: topNames,
      z,
      text: hover,
      hoverinfo: "text",
      hoverongaps: false,
      colorscale: "YlGnBu",
      reversescale: false,
      colorbar: {{ title: state.matrixMetric === "lift" ? "Lift" : "Conf %", tickfont: {{color:"#CBD5E1"}} }}
    }}], {{
      paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "#0F172A", font: darkFont,
      margin: {{t: 15, b: 105, l: 130, r: 20}},
      xaxis: {{ tickangle: -35, tickfont: {{size: 10.5, color: "#CBD5E1"}}, gridcolor: "#1E293B" }},
      yaxis: {{ autorange: "reversed", tickfont: {{size: 10.5, color: "#CBD5E1"}}, gridcolor: "#1E293B" }}
    }}, {{responsive: true}});
  }}

  // 3. Support vs Lift Scatterplot
  const scatterEl = document.getElementById("scatterChart");
  if (res.allPairs.length === 0) {{
    Plotly.purge(scatterEl);
    scatterEl.innerHTML = emptyStateHtml("No Pairs in Current Slice", "No co-occurring pairs match your current Period / Store / Category / Product filters.");
  }} else {{
    scatterEl.innerHTML = "";
    const qual = res.allPairs.filter(p => p.qual);
    const nonQualCore = res.allPairs.filter(p => !p.qual && !p.rare);
    const rareNoise = res.allPairs.filter(p => !p.qual && p.rare);

    const makeTrace = (arr, name, color, opacity, sizeScale) => ({{
      type: "scatter", mode: "markers", name: `${{name}} (${{arr.length}})`,
      x: arr.map(p => Number((p.pairSup * 100).toFixed(3))),
      y: arr.map(p => Number(p.lift.toFixed(3))),
      text: arr.map(p =>
        `<b>${{p.pa.name}} &amp; ${{p.pb.name}}</b><br>` +
        `Categories: ${{p.pa.cat}} + ${{p.pb.cat}}<br>` +
        `Pair Baskets: ${{p.cnt}} | Pair Support: ${{(p.pairSup*100).toFixed(2)}}%<br>` +
        `Conf (${{p.pa.name}} &rarr; ${{p.pb.name}}): ${{(p.confAB*100).toFixed(2)}}%<br>` +
        `Conf (${{p.pb.name}} &rarr; ${{p.pa.name}}): ${{(p.confBA*100).toFixed(2)}}%<br>` +
        `Lift: ${{p.lift.toFixed(3)}}x`
      ),
      hoverinfo: "text",
      marker: {{
        color, opacity,
        size: arr.map(p => Math.min(26, Math.max(7, Math.sqrt(p.cnt) * sizeScale))),
        line: {{ color: "#0B1120", width: 1 }}
      }}
    }});

    const traces = [
      makeTrace(qual, "Qualifying Pairs", "#38BDF8", 0.90, 1.5),
      makeTrace(nonQualCore, "Below Threshold (Core)", "#64748B", 0.35, 1.1)
    ];
    if (rareNoise.length > 0) traces.push(makeTrace(rareNoise, "Rare-Item Pairs (Filtered)", "#EF4444", 0.85, 1.6));

    Plotly.newPlot(scatterEl, traces, {{
      paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)", font: darkFont,
      margin: {{t: 20, b: 48, l: 55, r: 15}},
      xaxis: {{ title: "Pair Support (%)", gridcolor: "#1E293B", zerolinecolor: "#334155" }},
      yaxis: {{ title: "Lift (Log Scale)", type: "log", gridcolor: "#1E293B", zerolinecolor: "#334155" }},
      shapes: [
        {{ type: "line", x0: state.minSup, x1: state.minSup, y0: 0, y1: 1, yref: "paper", line: {{ color: "#F59E0B", width: 1.5, dash: "dash" }} }},
        {{ type: "line", x0: 0, x1: 1, xref: "paper", y0: state.minLift, y1: state.minLift, line: {{ color: "#10B981", width: 1.5, dash: "dot" }} }}
      ],
      legend: {{ orientation: "h", y: 1.12, font: {{size: 11, color: "#CBD5E1"}} }},
      hoverlabel: {{ bgcolor: "#0F172A", bordercolor: "#334155", font: {{color: "#F8FAFC"}} }}
    }}, {{responsive: true}});
  }}

  // 4. Category Cross-Shopping Affinity
  const catEl = document.getElementById("catChart");
  const topCats = res.catPairs.slice(0, 10).reverse();
  if (topCats.length === 0) {{
    Plotly.purge(catEl);
    catEl.innerHTML = emptyStateHtml("No Cross-Category Pairings", "Adjust Category or Product filters to view cross-category basket pairings.");
  }} else {{
    catEl.innerHTML = "";
    const maxCatCnt = Math.max(...topCats.map(c => c.cnt), 1);
    Plotly.newPlot(catEl, [{{
      type: "bar", orientation: "h",
      y: topCats.map(c => `${{c.ca}} + ${{c.cb}}`),
      x: topCats.map(c => c.cnt),
      marker: {{ color: "#14B8A6" }},
      text: topCats.map(c => `${{c.cnt}} bsk (Lift ${{c.lift.toFixed(2)}}x)`),
      textposition: "outside",
      cliponaxis: false,
      hovertemplate: "%{{y}}<br>Co-occurring Baskets: %{{x}}<br>Support: %{{customdata[0]}}%<br>Lift: %{{customdata[1]}}x<extra></extra>",
      customdata: topCats.map(c => [(c.psup * 100).toFixed(2), c.lift.toFixed(3)])
    }}], {{
      paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)", font: darkFont,
      margin: {{t: 10, b: 40, l: 215, r: 25}},
      xaxis: {{ title: "Co-Occurring Baskets", gridcolor: "#1E293B", range: [0, maxCatCnt * 1.36] }},
      yaxis: {{ tickfont: {{size: 10.5, color: "#E2E8F0"}} }}
    }}, {{responsive: true}});
  }}

  // 5. Directional Rules Table
  const topRules = res.qualRules.slice(0, 25);
  if (topRules.length === 0) {{
    rulesContainer.innerHTML = emptyStateHtml(
      "No Qualifying Directional Rules",
      "No directional A → B rules pass the active support, confidence, lift, and basket-count thresholds."
    );
  }} else {{
    rulesContainer.innerHTML = `<table>
      <thead><tr>
        <th>Rule (Antecedent &rarr; Consequent)</th>
        <th class="num">Pair Bsk</th>
        <th class="num">Support</th>
        <th class="num">Confidence</th>
        <th class="num">Lift</th>
      </tr></thead><tbody>` +
      topRules.map(r => `<tr>
        <td><strong>${{r.ant.name}}</strong> &rarr; ${{r.con.name}}</td>
        <td class="num">${{r.cnt}}</td>
        <td class="num">${{(r.pairSup * 100).toFixed(2)}}%</td>
        <td class="num"><strong>${{(r.conf * 100).toFixed(2)}}%</strong></td>
        <td class="num"><span class="pill pill-lift">${{r.lift.toFixed(3)}}x</span></td>
      </tr>`).join("") + `</tbody></table>`;
  }}
}}

fMonth.onchange = () => {{ state.month = fMonth.value; render(); }};
fChannel.onchange = () => {{ state.channel = fChannel.value; render(); }};
fCategory.onchange = () => {{ state.category = fCategory.value; render(); }};
fProduct.onchange = () => {{ state.product = fProduct.value; render(); }};
fRare.onchange = () => {{ state.rare = fRare.value; render(); }};
sMinSup.oninput = () => {{ state.minSup = parseFloat(sMinSup.value); vMinSup.textContent = state.minSup.toFixed(2) + "%"; render(); }};
sMinConf.oninput = () => {{ state.minConf = parseInt(sMinConf.value, 10); vMinConf.textContent = state.minConf + "%"; render(); }};
sMinLift.oninput = () => {{ state.minLift = parseFloat(sMinLift.value); vMinLift.textContent = state.minLift.toFixed(2) + "x"; render(); }};
sMinCnt.oninput = () => {{ state.minCnt = parseInt(sMinCnt.value, 10); vMinCnt.textContent = String(state.minCnt); render(); }};
mLiftBtn.onclick = () => {{ state.matrixMetric = "lift"; mLiftBtn.classList.add("active"); mConfBtn.classList.remove("active"); render(); }};
mConfBtn.onclick = () => {{ state.matrixMetric = "conf"; mConfBtn.classList.add("active"); mLiftBtn.classList.remove("active"); render(); }};
resetBtn.onclick = resetAll;

initControls();
render();
</script>
</body>
</html>
"""

    out_path = DASHBOARD_DIR / "index.html"
    out_path.write_text(html, encoding="utf-8")
    print(f"Generated interactive offline HTML dashboard: {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build_dashboard()
