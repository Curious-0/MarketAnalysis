// ============================================================================
// Power Query (M) Data Ingestion Scripts for Market Basket Analysis Star Schema
// Update parameter `pDataFolder` to your local `data/curated` folder path
// ============================================================================

// Parameter: pDataFolder (Text) e.g. "D:\Codex\MBT\data\curated"

// 1. DIM_DATE
let
    Source = Csv.Document(File.Contents(pDataFolder & "\dim_date.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"date_key", Int64.Type}, {"full_date", type date}, {"year_num", Int64.Type},
        {"quarter_num", Int64.Type}, {"month_num", Int64.Type}, {"month_name", type text},
        {"year_month", type text}, {"day_of_month", Int64.Type}, {"day_of_week", Int64.Type},
        {"day_name", type text}, {"is_weekend", type text}
    })
in
    Typed

// 2. DIM_PRODUCT
let
    Source = Csv.Document(File.Contents(pDataFolder & "\dim_product.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"product_key", Int64.Type}, {"product_id", type text}, {"product_name", type text},
        {"category_name", type text}, {"department_name", type text},
        {"unit_price", Currency.Type}, {"is_rare_item", type text}
    })
in
    Typed

// 3. DIM_STORE
let
    Source = Csv.Document(File.Contents(pDataFolder & "\dim_store.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"store_key", Int64.Type}, {"store_id", type text}, {"store_name", type text},
        {"region", type text}, {"channel", type text}
    })
in
    Typed

// 4. FACT_BASKETS
let
    Source = Csv.Document(File.Contents(pDataFolder & "\fact_baskets.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"basket_key", Int64.Type}, {"basket_id", type text}, {"date_key", Int64.Type},
        {"store_key", Int64.Type}, {"year_month", type text}, {"txn_timestamp", type datetime},
        {"distinct_item_count", Int64.Type}, {"total_units", Int64.Type},
        {"basket_revenue", Currency.Type}, {"is_single_item_basket", type text}
    })
in
    Typed

// 5. FACT_BASKET_ITEMS
let
    Source = Csv.Document(File.Contents(pDataFolder & "\fact_basket_items.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"basket_item_key", Int64.Type}, {"basket_key", Int64.Type}, {"product_key", Int64.Type},
        {"date_key", Int64.Type}, {"store_key", Int64.Type}, {"basket_id", type text},
        {"product_id", type text}, {"quantity", Int64.Type},
        {"line_revenue", Currency.Type}, {"merged_raw_lines", Int64.Type}
    })
in
    Typed

// 6. PRODUCT_PAIR_AFFINITY (Pre-aggregated Star-Compatible Pair Mart / Oracle View Export)
let
    Source = Csv.Document(File.Contents(pDataFolder & "\product_pair_affinity.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"pair_rank", Int64.Type}, {"product_a_key", Int64.Type}, {"product_b_key", Int64.Type},
        {"product_a_id", type text}, {"product_b_id", type text},
        {"product_a_name", type text}, {"product_b_name", type text},
        {"category_a", type text}, {"category_b", type text}, {"involves_rare_item", type text},
        {"total_eligible_baskets", Int64.Type}, {"baskets_a", Int64.Type}, {"baskets_b", Int64.Type},
        {"pair_baskets", Int64.Type}, {"support_a", type number}, {"support_b", type number},
        {"pair_support", type number}, {"conf_a_to_b", type number}, {"conf_b_to_a", type number},
        {"lift", type number}, {"leverage", type number}, {"qualifies_default", type text}
    })
in
    Typed

// 7. ASSOCIATION_RULES (Directional Rules: Antecedent -> Consequent)
let
    Source = Csv.Document(File.Contents(pDataFolder & "\association_rules.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"rule_id", type text}, {"antecedent_key", Int64.Type}, {"consequent_key", Int64.Type},
        {"antecedent_id", type text}, {"consequent_id", type text},
        {"antecedent_name", type text}, {"consequent_name", type text},
        {"antecedent_category", type text}, {"consequent_category", type text},
        {"antecedent_baskets", Int64.Type}, {"consequent_baskets", Int64.Type},
        {"pair_baskets", Int64.Type}, {"pair_support", type number},
        {"confidence", type number}, {"lift", type number}, {"leverage", type number},
        {"qualifies_default", type text}
    })
in
    Typed

// 8. CATEGORY_PAIR_AFFINITY
let
    Source = Csv.Document(File.Contents(pDataFolder & "\category_pair_affinity.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"category_a", type text}, {"category_b", type text},
        {"baskets_a", Int64.Type}, {"baskets_b", Int64.Type}, {"pair_baskets", Int64.Type},
        {"pair_support", type number}, {"conf_a_to_b", type number}, {"conf_b_to_a", type number},
        {"lift", type number}
    })
in
    Typed
