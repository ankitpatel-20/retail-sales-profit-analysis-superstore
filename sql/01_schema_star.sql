-- =============================================================================
-- Retail Sales & Profit Analysis - SQLite Star Schema DDL
-- =============================================================================
-- Surrogate keys (product_key, geo_key) resolve real-world source quirks:
--   * 32 Product IDs in Sample Superstore map to more than one Product Name.
--   * Geography is uniquely identified by (country, region, state, city, postal_code).
-- =============================================================================

PRAGMA foreign_keys = OFF;

DROP TABLE IF EXISTS fact_sales;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_product;
DROP TABLE IF EXISTS dim_geography;
DROP TABLE IF EXISTS dim_date;

PRAGMA foreign_keys = ON;

CREATE TABLE dim_customer (
    customer_id   TEXT PRIMARY KEY,
    customer_name TEXT NOT NULL,
    segment       TEXT NOT NULL
);

CREATE TABLE dim_product (
    product_key   INTEGER PRIMARY KEY,
    product_id    TEXT NOT NULL,
    product_name  TEXT NOT NULL,
    category      TEXT NOT NULL,
    sub_category  TEXT NOT NULL,
    UNIQUE (product_id, product_name)
);

CREATE TABLE dim_geography (
    geo_key          INTEGER PRIMARY KEY,
    country          TEXT NOT NULL,
    region           TEXT NOT NULL,
    regional_manager TEXT NOT NULL,
    state            TEXT NOT NULL,
    city             TEXT NOT NULL,
    postal_code      TEXT NOT NULL,
    UNIQUE (country, region, state, city, postal_code)
);

CREATE TABLE dim_date (
    date_key       INTEGER PRIMARY KEY,
    full_date      TEXT NOT NULL UNIQUE,
    year           INTEGER NOT NULL,
    quarter        INTEGER NOT NULL,
    quarter_label  TEXT NOT NULL,
    month          INTEGER NOT NULL,
    month_name     TEXT NOT NULL,
    year_month     TEXT NOT NULL,
    day_of_week    TEXT NOT NULL,
    is_weekend     INTEGER NOT NULL
);

CREATE TABLE fact_sales (
    row_id            INTEGER PRIMARY KEY,
    order_id          TEXT NOT NULL,
    order_date_key    INTEGER NOT NULL REFERENCES dim_date(date_key),
    ship_date_key     INTEGER NOT NULL REFERENCES dim_date(date_key),
    customer_id       TEXT NOT NULL REFERENCES dim_customer(customer_id),
    product_key       INTEGER NOT NULL REFERENCES dim_product(product_key),
    geo_key           INTEGER NOT NULL REFERENCES dim_geography(geo_key),
    ship_mode         TEXT NOT NULL,
    ship_days         INTEGER NOT NULL,
    sales             REAL NOT NULL,
    quantity          INTEGER NOT NULL,
    unit_price        REAL NOT NULL,
    discount          REAL NOT NULL,
    discount_band     TEXT NOT NULL,
    profit            REAL NOT NULL,
    estimated_cost    REAL NOT NULL,
    profit_margin_pct REAL NOT NULL,
    is_profitable     INTEGER NOT NULL,
    is_returned       INTEGER NOT NULL
);

CREATE INDEX idx_fact_order_id ON fact_sales(order_id);
CREATE INDEX idx_fact_order_date ON fact_sales(order_date_key);
CREATE INDEX idx_fact_customer ON fact_sales(customer_id);
CREATE INDEX idx_fact_product ON fact_sales(product_key);
CREATE INDEX idx_fact_geo ON fact_sales(geo_key);
CREATE INDEX idx_fact_discount_band ON fact_sales(discount_band);
