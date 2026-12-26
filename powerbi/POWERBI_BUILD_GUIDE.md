# Power BI Desktop Build & Manual Import Guide

> **Note:** Native `.pbix` binary generation is not executed automatically because `.pbix` is a proprietary desktop format without an open CLI compiler in this environment. All Star Schema tables, Power Query M scripts, DAX measures, and theme JSON are supplied below so you can assemble the exact 3-page dashboard in Power BI Desktop in ~10 minutes.

---

## 1. Star Schema Data Model

Import the 5 pre-cleaned CSV files generated in [`data/processed/powerbi/`](../data/processed/powerbi/):

| Table | Role | Key Columns | Row Count |
|---|---|---|---|
| `fact_sales.csv` | Fact (Order Line Items) | `row_id` (PK), `order_date_key`, `ship_date_key`, `customer_id`, `product_key`, `geo_key` | 9,993 |
| `dim_customer.csv` | Dimension | `customer_id` (PK), `customer_name`, `segment` | 793 |
| `dim_product.csv` | Dimension | `product_key` (PK), `product_id`, `product_name`, `category`, `sub_category` | 1,894 |
| `dim_geography.csv` | Dimension | `geo_key` (PK), `country`, `region`, `regional_manager`, `state`, `city`, `postal_code` | 632 |
| `dim_date.csv` | Date Dimension | `date_key` (PK), `full_date`, `year`, `quarter`, `month`, `year_month` | 1,464 |

> **Why `product_key` instead of `product_id`?** In the public Sample Superstore dataset, **32 `Product ID` values map to multiple `Product Name` strings**. Using a surrogate `product_key` guarantees clean 1-to-many (`1:*`) Star Schema relationships with zero many-to-many ambiguity.

---

## 2. Step-by-Step Import Instructions

### Step 1: Load Data via CSV or Power Query M
- **Quick Import:** Open Power BI Desktop -> **Get Data** -> **Text/CSV** -> load each of the 5 CSVs in `data/processed/powerbi/`. Ensure `postal_code` in `dim_geography` stays **Text** (to preserve leading zeros like `05401` for Burlington, VT).
- **Automated Power Query M Import (Recommended):**
  1. Go to **Home** -> **Transform Data** -> **Manage Parameters** -> create text parameter `p_ProjectRoot` set to your local repo folder path.
  2. Create a **Blank Query** for each table in [`power_query_m_scripts.pq`](power_query_m_scripts.pq), open **Advanced Editor**, paste the matching M script, and click **Close & Apply**.

### Step 2: Configure Star Schema Relationships (Model View)
Create the following relationships (all **Many-to-One `*:1`**, **Single** cross-filter direction):
1. `fact_sales[customer_id]` -> `dim_customer[customer_id]` *(Active)*
2. `fact_sales[product_key]` -> `dim_product[product_key]` *(Active)*
3. `fact_sales[geo_key]` -> `dim_geography[geo_key]` *(Active)*
4. `fact_sales[order_date_key]` -> `dim_date[date_key]` *(Active)*
5. `fact_sales[ship_date_key]` -> `dim_date[date_key]` *(Inactive — activated by `[Shipped Sales (By Ship Date)]` via `USERELATIONSHIP`)*

### Step 3: Mark Date Table & Sort Columns
1. Right-click `dim_date` -> **Mark as date table** -> select `full_date`.
2. In Data View, select `dim_date[month_name]` -> **Sort by column** -> `month`.
3. Select `dim_date[year_month]` -> **Sort by column** -> `year` / chronological text order.

### Step 4: Load DAX Measures & Theme
1. Click **Home -> Enter Data** -> create an empty table named `_Measures`.
2. Paste measures from [`dax_measures.dax`](dax_measures.dax) into `_Measures` and assign formatting:
   - Currency (`$#,##0.00` or `$#,##0`): `Total Sales`, `Total Profit`, `Average Order Value (AOV)`, `Gross Loss on Unprofitable Lines`, `PY Sales`, `YTD Sales`
   - Percentage (`0.0%`): `Profit Margin %`, `YoY Sales Growth %`, `YoY Profit Growth %`, `Avg Discount %`, `Loss Line Rate %`, `Order Return Rate %`, `Repeat Customer Rate %`
3. Go to **View -> Themes -> Browse for themes** -> select [`retail_theme.json`](retail_theme.json).

---

## 3. Recommended 3-Page Report Blueprint

### Page 1: Executive Sales & Profit Overview
- **Top Slicer Bar:** `dim_date[year]`, `dim_geography[region]`, `dim_customer[segment]`, `dim_product[category]`
- **KPI Card Row (5 Cards):** `Total Sales` ($2.30M), `Total Profit` ($286.4K), `Profit Margin %` (12.5%), `Total Orders` (5,009), `Average Order Value (AOV)` ($458.56)
- **Visual 1 (Line & Clustered Column Chart):** Axis = `dim_date[year_month]`, Column = `Total Sales`, Line = `Profit Margin %`
- **Visual 2 (Clustered Bar Chart):** Axis = `dim_product[category]`, Values = `Total Sales`, `Total Profit`
- **Visual 3 (Matrix / Table):** Rows = `dim_geography[region]` & `regional_manager`, Values = `Total Sales`, `Total Profit`, `Profit Margin %`, `Avg Discount %`, `Order Return Rate %`

### Page 2: Discount Erosion & Sub-Category Diagnostics
- **KPI Cards:** `Loss-Making Line Items` (1,870), `Loss Line Rate %` (18.7%), `Gross Loss on Unprofitable Lines` (-$156.1K), `Full-Price Margin %` (29.5%)
- **Visual 1 (Clustered Column Chart):** Axis = `fact_sales[discount_band]`, Values = `Total Profit` (conditional color using `[Profit Status Color]`), Tooltips = `Loss Line Rate %`
- **Visual 2 (Horizontal Bar Chart):** Axis = `dim_product[sub_category]`, Values = `Total Profit`, conditional color = `[Profit Status Color]` (highlights `Tables`, `Bookcases`, `Supplies` in red)
- **Visual 3 (Scatter Plot):** Values = `dim_product[sub_category]`, X = `Avg Discount %`, Y = `Profit Margin %`, Size = `Total Sales`, Legend = `dim_product[category]`
- **Visual 4 (Top-N Loss Table):** `dim_product[product_name]`, `sub_category`, `Total Sales`, `Total Profit`, `Avg Discount %` (Visual Filter: `SubCategory` or Top 10 bottom `Total Profit`)

### Page 3: Geographic & Customer Intelligence
- **Visual 1 (Filled Map / Shape Map):** Location = `dim_geography[state]`, Color saturation = `Total Profit` (diverging Red -> Neutral -> Navy)
- **Visual 2 (Donut / Bar Chart):** Legend = `dim_customer[segment]`, Values = `Total Sales`, `Profit Margin %`
- **Visual 3 (Clustered Bar Chart):** Top 10 & Bottom 10 States by `Total Profit`
- **Visual 4 (Customer Table):** `customer_name`, `segment`, `Total Orders`, `Total Sales`, `Total Profit`, `Profit Margin %` (reveals high-revenue/negative-profit discounted accounts like `Sean Miller`)
