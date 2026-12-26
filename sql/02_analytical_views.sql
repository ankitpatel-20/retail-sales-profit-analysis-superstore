-- =============================================================================
-- Retail Sales & Profit Analysis - Reusable Analytical Views
-- =============================================================================

DROP VIEW IF EXISTS vw_monthly_kpis;
DROP VIEW IF EXISTS vw_category_profitability;
DROP VIEW IF EXISTS vw_regional_performance;
DROP VIEW IF EXISTS vw_discount_impact;
DROP VIEW IF EXISTS vw_loss_making_products;
DROP VIEW IF EXISTS vw_customer_rfm;

CREATE VIEW vw_monthly_kpis AS
SELECT
    d.year,
    d.quarter,
    d.quarter_label,
    d.month,
    d.month_name,
    d.year_month,
    COUNT(DISTINCT f.order_id) AS total_orders,
    COUNT(*) AS line_items,
    SUM(f.quantity) AS total_units,
    ROUND(SUM(f.sales), 2) AS total_sales,
    ROUND(SUM(f.profit), 2) AS total_profit,
    ROUND(SUM(f.profit) * 100.0 / NULLIF(SUM(f.sales), 0), 2) AS profit_margin_pct,
    ROUND(SUM(f.sales) / NULLIF(COUNT(DISTINCT f.order_id), 0), 2) AS avg_order_value,
    ROUND(AVG(f.discount) * 100.0, 2) AS avg_discount_pct
FROM fact_sales f
JOIN dim_date d ON f.order_date_key = d.date_key
GROUP BY d.year, d.quarter, d.quarter_label, d.month, d.month_name, d.year_month
ORDER BY d.year, d.month;

CREATE VIEW vw_category_profitability AS
SELECT
    p.category,
    p.sub_category,
    COUNT(DISTINCT f.order_id) AS total_orders,
    SUM(f.quantity) AS total_units,
    ROUND(SUM(f.sales), 2) AS total_sales,
    ROUND(SUM(f.profit), 2) AS total_profit,
    ROUND(SUM(f.profit) * 100.0 / NULLIF(SUM(f.sales), 0), 2) AS profit_margin_pct,
    ROUND(AVG(f.discount) * 100.0, 2) AS avg_discount_pct,
    SUM(CASE WHEN f.profit < 0 THEN 1 ELSE 0 END) AS loss_making_lines,
    ROUND(SUM(CASE WHEN f.profit < 0 THEN f.profit ELSE 0 END), 2) AS total_loss_amount
FROM fact_sales f
JOIN dim_product p ON f.product_key = p.product_key
GROUP BY p.category, p.sub_category
ORDER BY total_profit DESC;

CREATE VIEW vw_regional_performance AS
SELECT
    g.region,
    g.regional_manager,
    g.state,
    COUNT(DISTINCT f.order_id) AS total_orders,
    COUNT(DISTINCT f.customer_id) AS unique_customers,
    ROUND(SUM(f.sales), 2) AS total_sales,
    ROUND(SUM(f.profit), 2) AS total_profit,
    ROUND(SUM(f.profit) * 100.0 / NULLIF(SUM(f.sales), 0), 2) AS profit_margin_pct,
    ROUND(AVG(f.discount) * 100.0, 2) AS avg_discount_pct,
    ROUND(COUNT(DISTINCT CASE WHEN f.is_returned = 1 THEN f.order_id END) * 100.0
          / NULLIF(COUNT(DISTINCT f.order_id), 0), 2) AS return_rate_pct
FROM fact_sales f
JOIN dim_geography g ON f.geo_key = g.geo_key
GROUP BY g.region, g.regional_manager, g.state;

CREATE VIEW vw_discount_impact AS
SELECT
    f.discount_band,
    COUNT(*) AS line_items,
    ROUND(AVG(f.discount) * 100.0, 2) AS avg_discount_pct,
    ROUND(SUM(f.sales), 2) AS total_sales,
    ROUND(SUM(f.profit), 2) AS total_profit,
    ROUND(SUM(f.profit) * 100.0 / NULLIF(SUM(f.sales), 0), 2) AS profit_margin_pct,
    ROUND(AVG(f.profit), 2) AS avg_profit_per_line,
    ROUND(SUM(CASE WHEN f.profit < 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS loss_line_rate_pct
FROM fact_sales f
GROUP BY f.discount_band
ORDER BY avg_discount_pct;

CREATE VIEW vw_loss_making_products AS
SELECT
    p.product_id,
    p.product_name,
    p.category,
    p.sub_category,
    COUNT(*) AS order_lines,
    SUM(f.quantity) AS units_sold,
    ROUND(SUM(f.sales), 2) AS total_sales,
    ROUND(SUM(f.profit), 2) AS total_profit,
    ROUND(SUM(f.profit) * 100.0 / NULLIF(SUM(f.sales), 0), 2) AS profit_margin_pct,
    ROUND(AVG(f.discount) * 100.0, 2) AS avg_discount_pct
FROM fact_sales f
JOIN dim_product p ON f.product_key = p.product_key
GROUP BY p.product_id, p.product_name, p.category, p.sub_category
HAVING SUM(f.profit) < 0
ORDER BY total_profit ASC;

CREATE VIEW vw_customer_rfm AS
WITH max_dt AS (
    SELECT MAX(full_date) AS max_order_date FROM dim_date
    WHERE date_key IN (SELECT DISTINCT order_date_key FROM fact_sales)
)
SELECT
    c.customer_id,
    c.customer_name,
    c.segment,
    CAST(julianday((SELECT max_order_date FROM max_dt)) - julianday(MAX(d.full_date)) AS INTEGER) AS recency_days,
    COUNT(DISTINCT f.order_id) AS frequency_orders,
    ROUND(SUM(f.sales), 2) AS monetary_sales,
    ROUND(SUM(f.profit), 2) AS total_profit,
    ROUND(SUM(f.profit) * 100.0 / NULLIF(SUM(f.sales), 0), 2) AS profit_margin_pct
FROM fact_sales f
JOIN dim_customer c ON f.customer_id = c.customer_id
JOIN dim_date d ON f.order_date_key = d.date_key
GROUP BY c.customer_id, c.customer_name, c.segment;
