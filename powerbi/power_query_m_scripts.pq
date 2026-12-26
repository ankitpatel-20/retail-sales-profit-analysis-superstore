// =============================================================================
// Retail Sales & Profit Analysis - Power Query (M) Scripts
// =============================================================================
// Option A (Recommended): Import pre-cleaned Star Schema CSVs from
//   data/processed/powerbi/ (fact_sales, dim_customer, dim_product,
//   dim_geography, dim_date).
// Option B: Transform raw sample_superstore_raw.csv directly inside Power Query.
//
// Replace <PROJECT_ROOT> with your local absolute folder path, e.g.:
//   C:\Users\ankit\.gemini\antigravity\scratch\retail-sales-profit-analysis
// =============================================================================

// -----------------------------------------------------------------------------
// Query 1: p_ProjectRoot (Parameter)
// -----------------------------------------------------------------------------
"<PROJECT_ROOT>" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]

// -----------------------------------------------------------------------------
// Query 2: fact_sales (Option A - Clean Star Schema CSV)
// -----------------------------------------------------------------------------
let
    Source = Csv.Document(
        File.Contents(p_ProjectRoot & "\data\processed\powerbi\fact_sales.csv"),
        [Delimiter=",", Columns=19, Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedType = Table.TransformColumnTypes(
        PromotedHeaders,
        {
            {"row_id", Int64.Type},
            {"order_id", type text},
            {"order_date_key", Int64.Type},
            {"ship_date_key", Int64.Type},
            {"customer_id", type text},
            {"product_key", Int64.Type},
            {"geo_key", Int64.Type},
            {"ship_mode", type text},
            {"ship_days", Int64.Type},
            {"sales", type number},
            {"quantity", Int64.Type},
            {"unit_price", type number},
            {"discount", Percentage.Type},
            {"discount_band", type text},
            {"profit", type number},
            {"estimated_cost", type number},
            {"profit_margin_pct", type number},
            {"is_profitable", Int64.Type},
            {"is_returned", Int64.Type}
        }
    )
in
    ChangedType

// -----------------------------------------------------------------------------
// Query 3: dim_customer
// -----------------------------------------------------------------------------
let
    Source = Csv.Document(
        File.Contents(p_ProjectRoot & "\data\processed\powerbi\dim_customer.csv"),
        [Delimiter=",", Columns=3, Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedType = Table.TransformColumnTypes(
        PromotedHeaders,
        {
            {"customer_id", type text},
            {"customer_name", type text},
            {"segment", type text}
        }
    )
in
    ChangedType

// -----------------------------------------------------------------------------
// Query 4: dim_product
// -----------------------------------------------------------------------------
let
    Source = Csv.Document(
        File.Contents(p_ProjectRoot & "\data\processed\powerbi\dim_product.csv"),
        [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedType = Table.TransformColumnTypes(
        PromotedHeaders,
        {
            {"product_key", Int64.Type},
            {"product_id", type text},
            {"product_name", type text},
            {"category", type text},
            {"sub_category", type text}
        }
    )
in
    ChangedType

// -----------------------------------------------------------------------------
// Query 5: dim_geography (Preserves 5-digit text Postal Code e.g. 05401)
// -----------------------------------------------------------------------------
let
    Source = Csv.Document(
        File.Contents(p_ProjectRoot & "\data\processed\powerbi\dim_geography.csv"),
        [Delimiter=",", Columns=7, Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedType = Table.TransformColumnTypes(
        PromotedHeaders,
        {
            {"geo_key", Int64.Type},
            {"country", type text},
            {"region", type text},
            {"regional_manager", type text},
            {"state", type text},
            {"city", type text},
            {"postal_code", type text}
        }
    ),
    PaddedZip = Table.TransformColumns(
        ChangedType,
        {{"postal_code", each Text.PadStart(Text.Trim(_), 5, "0"), type text}}
    )
in
    PaddedZip

// -----------------------------------------------------------------------------
// Query 6: dim_date
// -----------------------------------------------------------------------------
let
    Source = Csv.Document(
        File.Contents(p_ProjectRoot & "\data\processed\powerbi\dim_date.csv"),
        [Delimiter=",", Columns=10, Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedType = Table.TransformColumnTypes(
        PromotedHeaders,
        {
            {"date_key", Int64.Type},
            {"full_date", type date},
            {"year", Int64.Type},
            {"quarter", Int64.Type},
            {"quarter_label", type text},
            {"month", Int64.Type},
            {"month_name", type text},
            {"year_month", type text},
            {"day_of_week", type text},
            {"is_weekend", Int64.Type}
        }
    )
in
    ChangedType

// -----------------------------------------------------------------------------
// Query 7 (Optional Option B): Direct Raw Superstore Cleaning in Power Query
// Mirrors src/clean_and_transform.py inside Power BI if connecting to raw CSV
// -----------------------------------------------------------------------------
let
    RawCsv = Csv.Document(
        File.Contents(p_ProjectRoot & "\data\raw\sample_superstore_raw.csv"),
        [Delimiter=",", Columns=21, Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(RawCsv, [PromoteAllScalars=true]),
    // Filter out concatenated People & Returns sections from raw CSV
    FilterOrdersOnly = Table.SelectRows(
        PromotedHeaders,
        each [Order Date] <> null and [Order Date] <> "" and Text.Trim([Row ID]) <> "Person" and Text.Trim([Row ID]) <> "Returned"
    ),
    TypedOrders = Table.TransformColumnTypes(
        FilterOrdersOnly,
        {
            {"Row ID", Int64.Type},
            {"Order ID", type text},
            {"Order Date", type date},
            {"Ship Date", type date},
            {"Ship Mode", type text},
            {"Customer ID", type text},
            {"Customer Name", type text},
            {"Segment", type text},
            {"Country", type text},
            {"City", type text},
            {"State", type text},
            {"Postal Code", type text},
            {"Region", type text},
            {"Product ID", type text},
            {"Category", type text},
            {"Sub-Category", type text},
            {"Product Name", type text},
            {"Sales", type number},
            {"Quantity", Int64.Type},
            {"Discount", Percentage.Type},
            {"Profit", type number}
        },
        "en-US"
    ),
    ImputeBurlingtonZip = Table.ReplaceValue(
        TypedOrders,
        null,
        "05401",
        Replacer.ReplaceValue,
        {"Postal Code"}
    ),
    PadZip = Table.TransformColumns(
        ImputeBurlingtonZip,
        {{"Postal Code", each Text.PadStart(Text.Trim(_), 5, "0"), type text}}
    ),
    DeduplicateBusinessColumns = Table.Distinct(
        PadZip,
        {"Order ID", "Order Date", "Ship Date", "Ship Mode", "Customer ID", "Product ID", "Sales", "Quantity", "Discount", "Profit"}
    ),
    AddShipDays = Table.AddColumn(
        DeduplicateBusinessColumns,
        "Ship Days",
        each Duration.Days([Ship Date] - [Order Date]),
        Int64.Type
    ),
    AddDiscountBand = Table.AddColumn(
        AddShipDays,
        "Discount Band",
        each if [Discount] <= 0 then "No Discount (0%)"
             else if [Discount] <= 0.15 then "Low (1%-15%)"
             else if [Discount] <= 0.30 then "Moderate (16%-30%)"
             else "High (>30%)",
        type text
    )
in
    AddDiscountBand
