-- =============================================================================
-- Retail Sales & Profit Analysis - 12 Business Analytical Queries
-- Demonstrates Joins, Aggregations, CTEs, Window Functions, YoY & Pareto 80/20
-- =============================================================================

-- Q1: Executive KPI Summary (Total Sales, Profit, Margin %, Orders, Customers, AOV)
SELECT
    COUNT(DISTINCT order_id) AS total_orders,
    COUNT(*) AS total_line_items,
    COUNT(DISTINCT customer_id) AS unique_customers,
    SUM(quantity) AS total_units_sold,
    ROUND(SUM(sales), 2) AS total_sales,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(SUM(profit) * 100.0 / NULLIF(SUM(sales), 0), 2) AS profit_margin_pct,
    ROUND(SUM(sales) / NULLIF(COUNT(DISTINCT order_id), 0), 2) AS avg_order_value,
    ROUND(AVG(discount) * 100.0, 2) AS avg_discount_pct,
    ROUND(AVG(ship_days), 2) AS avg_ship_days
FROM fact_sales;

-- Q2: Year-over-Year (YoY) Sales & Profit Growth using LAG()
WITH yearly AS (
    SELECT
        d.year,
        COUNT(DISTINCT f.order_id) AS orders,
        ROUND(SUM(f.sales), 2) AS sales,
        ROUND(SUM(f.profit), 2) AS profit,
        ROUND(SUM(f.profit) * 100.0 / NULLIF(SUM(f.sales), 0), 2) AS margin_pct
    FROM fact_sales f
    JOIN dim_date d ON f.order_date_key = d.date_key
    GROUP BY d.year
)
SELECT
    year,
    orders,
    sales,
    profit,
    margin_pct,
    ROUND((sales - LAG(sales) OVER (ORDER BY year)) * 100.0 / NULLIF(LAG(sales) OVER (ORDER BY year), 0), 2) AS yoy_sales_growth_pct,
    ROUND((profit - LAG(profit) OVER (ORDER BY year)) * 100.0 / NULLIF(LAG(profit) OVER (ORDER BY year), 0), 2) AS yoy_profit_growth_pct
FROM yearly
ORDER BY year;

-- Q3: Category & Sub-Category Ranking with Profit Margin & Loss Flag
SELECT
    category,
    sub_category,
    total_orders,
    total_units,
    total_sales,
    total_profit,
    profit_margin_pct,
    avg_discount_pct,
    RANK() OVER (PARTITION BY category ORDER BY total_profit DESC) AS rank_within_category
FROM vw_category_profitability
ORDER BY category, rank_within_category;

-- Q4: Regional Performance & Manager Scorecard
SELECT
    g.region,
    g.regional_manager,
    COUNT(DISTINCT f.order_id) AS total_orders,
    COUNT(DISTINCT f.customer_id) AS unique_customers,
    ROUND(SUM(f.sales), 2) AS total_sales,
    ROUND(SUM(f.sales) * 100.0 / SUM(SUM(f.sales)) OVER (), 2) AS sales_share_pct,
    ROUND(SUM(f.profit), 2) AS total_profit,
    ROUND(SUM(f.profit) * 100.0 / NULLIF(SUM(f.sales), 0), 2) AS profit_margin_pct,
    ROUND(AVG(f.discount) * 100.0, 2) AS avg_discount_pct
FROM fact_sales f
JOIN dim_geography g ON f.geo_key = g.geo_key
GROUP BY g.region, g.regional_manager
ORDER BY total_profit DESC;

-- Q5: Discount Band Impact on Margin and Loss Rate
SELECT * FROM vw_discount_impact;

-- Q6: Top 10 Most Profitable States vs Bottom 10 Loss-Making States
WITH state_perf AS (
    SELECT
        g.state,
        g.region,
        ROUND(SUM(f.sales), 2) AS total_sales,
        ROUND(SUM(f.profit), 2) AS total_profit,
        ROUND(SUM(f.profit) * 100.0 / NULLIF(SUM(f.sales), 0), 2) AS profit_margin_pct,
        ROUND(AVG(f.discount) * 100.0, 2) AS avg_discount_pct
    FROM fact_sales f
    JOIN dim_geography g ON f.geo_key = g.geo_key
    GROUP BY g.state, g.region
)
SELECT 'Top Profitable' AS tier, * FROM (SELECT * FROM state_perf ORDER BY total_profit DESC LIMIT 10)
UNION ALL
SELECT 'Bottom / Loss States' AS tier, * FROM (SELECT * FROM state_perf ORDER BY total_profit ASC LIMIT 10);

-- Q7: Top 10 Loss-Making Products Dragging Down Margin
SELECT * FROM vw_loss_making_products LIMIT 10;

-- Q8: Customer Segment Profitability & Basket Size
SELECT
    c.segment,
    COUNT(DISTINCT c.customer_id) AS customers,
    COUNT(DISTINCT f.order_id) AS total_orders,
    ROUND(SUM(f.sales), 2) AS total_sales,
    ROUND(SUM(f.profit), 2) AS total_profit,
    ROUND(SUM(f.profit) * 100.0 / NULLIF(SUM(f.sales), 0), 2) AS profit_margin_pct,
    ROUND(SUM(f.sales) / NULLIF(COUNT(DISTINCT f.order_id), 0), 2) AS avg_order_value
FROM fact_sales f
JOIN dim_customer c ON f.customer_id = c.customer_id
GROUP BY c.segment
ORDER BY total_sales DESC;

-- Q9: Pareto 80/20 Analysis - Customer Revenue Concentration
WITH cust_rev AS (
    SELECT
        customer_id,
        SUM(sales) AS cust_sales
    FROM fact_sales
    GROUP BY customer_id
),
ranked_cust AS (
    SELECT
        customer_id,
        cust_sales,
        ROW_NUMBER() OVER (ORDER BY cust_sales DESC) AS rn,
        COUNT(*) OVER () AS total_custs,
        SUM(cust_sales) OVER (ORDER BY cust_sales DESC) AS running_sales,
        SUM(cust_sales) OVER () AS grand_sales
    FROM cust_rev
)
SELECT
    ROUND(MIN(CASE WHEN running_sales * 1.0 / grand_sales >= 0.80 THEN rn * 100.0 / total_custs END), 2) AS pct_customers_for_80pct_sales,
    ROUND(MAX(CASE WHEN rn <= CAST(total_custs * 0.20 AS INTEGER) THEN running_sales * 100.0 / grand_sales END), 2) AS top_20pct_customers_sales_share
FROM ranked_cust;

-- Q10: Shipping Mode Economics & Return Rates
SELECT
    ship_mode,
    COUNT(DISTINCT order_id) AS total_orders,
    ROUND(AVG(ship_days), 2) AS avg_ship_days,
    ROUND(SUM(sales), 2) AS total_sales,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(SUM(profit) * 100.0 / NULLIF(SUM(sales), 0), 2) AS profit_margin_pct,
    ROUND(COUNT(DISTINCT CASE WHEN is_returned = 1 THEN order_id END) * 100.0
          / NULLIF(COUNT(DISTINCT order_id), 0), 2) AS return_rate_pct
FROM fact_sales
GROUP BY ship_mode
ORDER BY total_orders DESC;

-- Q11: Monthly Running Total Sales within Each Year (Window Function)
SELECT
    year,
    month,
    year_month,
    total_sales,
    total_profit,
    ROUND(SUM(total_sales) OVER (PARTITION BY year ORDER BY month), 2) AS ytd_running_sales,
    ROUND(SUM(total_profit) OVER (PARTITION BY year ORDER BY month), 2) AS ytd_running_profit
FROM vw_monthly_kpis
ORDER BY year, month;

-- Q12: Seasonal Quarterly Performance Across All Years
SELECT
    quarter_label,
    COUNT(DISTINCT f.order_id) AS total_orders,
    ROUND(SUM(f.sales), 2) AS total_sales,
    ROUND(SUM(f.profit), 2) AS total_profit,
    ROUND(SUM(f.profit) * 100.0 / NULLIF(SUM(f.sales), 0), 2) AS profit_margin_pct
FROM fact_sales f
JOIN dim_date d ON f.order_date_key = d.date_key
GROUP BY d.quarter, d.quarter_label
ORDER BY d.quarter;
