# Retail Sales & Profit Analysis

An end-to-end entry-level **Data Analyst & Business Intelligence** portfolio project analyzing **4 years of US retail transactions (2015–2018)** across **Excel**, **SQL (SQLite Star Schema)**, **Python (`Pandas`, `NumPy`, `Matplotlib`, `Seaborn`)**, **Streamlit**, and **Power BI** (Power Query M, DAX, Theme JSON & Star Schema Exports).

---

## Executive Summary & Business Problem

Despite achieving **$2.30M in revenue** across **5,009 orders** and growing annual sales from **$484.0K (2015)** to **$733.2K (2018)**, overall retail profitability is constrained to a **12.47% net margin ($286,409.08 profit)** because **18.71% of all order line items (1,870 lines)** lose money—eroding **$156,119.23** in gross margin.

This project builds a fully reproducible analytics pipeline to diagnose margin leakage by **discount tier**, **product sub-category**, **state/region**, **customer concentration**, and **fulfillment & return patterns**, turning raw multi-section transaction data into executive dashboards and quantified profit-recovery recommendations.

---

## Key Verified Insights (2015–2018)

| KPI Metric | Verified Value | Diagnostic Context |
|---|---|---|
| **Total Sales** | **$2,296,919.49** | 9,993 cleaned order line items across 5,009 unique orders |
| **Total Profit** | **$286,409.08** | **12.47%** blended profit margin (`$2,010,510.41` estimated cost) |
| **Average Order Value (AOV)** | **$458.56** | Average profit of **$57.18** per order (`37,871` units sold) |
| **Loss-Making Line Items** | **1,870 (18.71%)** | **`-$156,119.23`** gross loss concentrated across **306** unprofitable SKUs |
| **Discount vs. Margin Correlation** | **`r = -0.8645`** | Strong negative Pearson correlation between discount % and profit margin % |
| **Order Return Rate** | **5.91% (296 orders)** | **West** drives **11.73%** return rate (`189` of `296` returned orders) |
| **Repeat Customer Rate** | **98.49% (781 / 793)** | Top **20%** of customers drive **47.96%** of revenue |

### Top Business Findings
1. **The >30% Discount Cliff (`-$125K` Net Loss):** Full-price sales (`0%` discount, `4,798` lines) deliver **$320,987.60 profit (29.51% margin, 0.0% loss rate)**. In contrast, orders discounted above `30%` (`1,166` lines, avg `63.84%` discount) yield **`-$125,006.78` net loss (`-48.16%` margin)** with **97.77%** of lines unprofitable.
2. **Furniture Margin Bottleneck (`2.49%` vs `17.40%`):** **Furniture** generates **32.29% of total sales ($741,718.42)**—nearly matching Technology ($836,154.03)—yet contributes just **6.45% of total profit ($18,463.33)** due to **Tables (`-$17,725.48`, `-8.56%` margin)** and **Bookcases (`-$3,472.56`, `-3.02%` margin)**.
3. **Regional Margin Split (`West 14.94%` vs `Central 7.92%`):** **Central** (`$501,239.89` sales) suffers from a **24.04% average discount** (more than double West's `10.93%`), dragged down by **Texas (`-$25,729.36`, `37.02%` avg discount)** and **Illinois (`-$12,607.89`, `39.00%` avg discount)**. Meanwhile **East** faces heavy losses in **Ohio (`-$16,959.32`)** and **Pennsylvania (`-$15,559.96`)**.
4. **West Region Return Anomaly:** Although **West** is the highest-profit region (**$108,418.45**), its order return rate is **11.73%**—more than **3.5x** East (`3.14%`), Central (`3.32%`), and South (`2.92%`).
5. **Strong Q4 Seasonality & YoY Expansion:** **Q4** contributes **38.23% of total sales ($878,077.56)** and **$110,621.66** in profit. Annual sales grew `+29.47%` in 2017 and `+20.36%` in 2018 (`$733,215.26`).

---

## Visual Showcase

| Monthly Sales & Profit Trajectory | Category & Sub-Category Profitability |
|---|---|
| ![Monthly Sales and Profit Trend](reports/figures/01_monthly_sales_profit_trend.png) | ![Category and Sub-Category Profitability](reports/figures/02_category_subcategory_profitability.png) |

| Discount Profit Cliff (`r = -0.864`) | Regional & State Performance |
|---|---|
| ![Discount Profit Cliff](reports/figures/03_discount_profit_cliff.png) | ![Regional and State Performance](reports/figures/04_regional_and_state_performance.png) |

| Quarterly Seasonality & Segments | Customer Pareto & Shipping SLA |
|---|---|
| ![Quarterly Seasonality Heatmap](reports/figures/05_quarterly_seasonality_heatmap.png) | ![Customer Pareto and Shipping](reports/figures/06_customer_pareto_and_shipping.png) |

---

## Dataset Source & Data Cleaning Audit

- **Dataset:** Sample - Superstore (US Retail Transactions, 2015–2018)
- **Original Publisher:** Tableau (Salesforce) Public Sample Data (educational/demonstration benchmark)
- **Source Mirror:** `https://raw.githubusercontent.com/leonism/sample-superstore/master/data/superstore.csv` (provenance & SHA-256 logged in [`data/raw/DATASET_METADATA.json`](data/raw/DATASET_METADATA.json))
- **Real-World Data Cleaning Handled by [`src/clean_and_transform.py`](src/clean_and_transform.py):**
  1. **Multi-Section CSV Parsing:** Dynamically split `10,800` raw lines into `9,994` Orders lines, `4` Regional Managers (`People`), and `296` unique Returned Order IDs (`800` return lines).
  2. **Missing Postal Code Imputation:** Repaired `11` missing postal codes for `Burlington, Vermont` with `'05401'` and enforced 5-digit zero-padded strings (`05401`, `01040`).
  3. **Exact Deduplication:** Removed `1` exact duplicate business row (`US-2015-150119`, `FUR-CH-10002965`) while preserving `7` legitimate multi-line order entries -> **9,993 clean rows**, `0` missing values.
  4. **Surrogate Dimension Keys:** Handled `32` `Product ID` values mapped to multiple `Product Name` descriptions using deterministic surrogate keys (`product_key` across `1,894` SKUs; `geo_key` across `632` locations).

---

## Tech Stack & Architecture

```
retail-sales-profit-analysis/
├── data/
│   ├── raw/                     # Raw CSV + DATASET_METADATA.json (SHA-256, provenance)
│   └── processed/               # superstore_clean.csv, retail_analytics.db, kpi_summary.json, powerbi/*.csv
├── src/
│   ├── fetch_data.py            # Public dataset download & schema/checksum verification
│   ├── clean_and_transform.py   # Multi-section parsing, imputation, deduplication, feature engineering
│   ├── build_database.py        # SQLite Star Schema loader & Power BI CSV exporter
│   ├── analyze_kpis.py          # Pandas & NumPy KPI computation + SQLite reconciliation
│   ├── generate_charts.py       # 6 publication-grade 300 DPI Matplotlib/Seaborn figures
│   ├── build_excel_workbook.py  # Dynamic formula-driven Excel dashboard workbook
│   └── run_pipeline.py          # Single-command end-to-end pipeline orchestrator
├── sql/
│   ├── 01_schema_star.sql       # Normalized Star Schema DDL (fact_sales + 4 dimensions)
│   ├── 02_analytical_views.sql  # 6 reusable BI analytical views
│   └── 03_business_queries.sql  # 12 analytical queries (CTEs, LAG YoY, RANK, Pareto 80/20)
├── excel/
│   └── Retail_Sales_Profit_Analysis.xlsx  # 5-sheet workbook with live SUMIFS, charts & conditional formatting
├── powerbi/
│   ├── power_query_m_scripts.pq # Power Query M scripts (Star Schema & raw transformation)
│   ├── dax_measures.dax         # 30+ DAX measures (Time Intelligence, Margins, Discounts, Returns)
│   ├── retail_theme.json        # Corporate Power BI theme JSON
│   └── POWERBI_BUILD_GUIDE.md   # Step-by-step Star Schema & 3-page dashboard build guide
├── dashboard/
│   ├── .streamlit/config.toml   # Clean light theme
│   └── app.py                   # Interactive 5-tab Streamlit BI app + Discount Cap What-If Simulator + SQL Explorer
├── reports/figures/             # Exported 300 DPI charts
├── docs/
│   ├── INSIGHTS_REPORT.md       # Business findings, root-cause diagnostics & recommendations
│   ├── RESUME_AND_PORTFOLIO.md  # ATS resume bullets, portfolio card & GitHub repo summary
│   └── INTERVIEW_PREP.md        # 15 entry-level Data Analyst/BI interview Q&As backed by project metrics
└── tests/                       # Pytest suite (data quality, SQL Star Schema, KPI & artifact verification)
```

---

## How to Run Locally

### 1. Create Environment & Install Dependencies
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Run the Full Data, SQL, Chart & Excel Pipeline
```bash
python src/run_pipeline.py
```
*(Pass `--force-fetch` to re-download the raw dataset from GitHub/Hugging Face mirrors.)*

### 3. Launch the Interactive Streamlit Dashboard
```bash
streamlit run dashboard/app.py
```

### 4. Run Automated Verification Tests
```bash
pytest -v
```

### 5. Build the Power BI Desktop Report
Native `.pbix` files are not compiled via CLI; open **Power BI Desktop** and follow [`powerbi/POWERBI_BUILD_GUIDE.md`](powerbi/POWERBI_BUILD_GUIDE.md) using the Star Schema CSVs in `data/processed/powerbi/`, [`powerbi/power_query_m_scripts.pq`](powerbi/power_query_m_scripts.pq), [`powerbi/dax_measures.dax`](powerbi/dax_measures.dax), and [`powerbi/retail_theme.json`](powerbi/retail_theme.json).

---

## Recommendations & Business Impact
1. **Enforce a 20%–25% Discount Approval Gate:** Discounts above `30%` account for **`-$125,006.78` in losses** (`97.77%` unprofitable lines). Introducing manager sign-off above `20%` and halting >`30%` promos in `Texas`, `Ohio`, `Pennsylvania`, and `Illinois` directly targets the largest margin drain.
2. **Restructure Furniture Pricing (`Tables` & `Bookcases`):** Renegotiate supplier freight or bundle `Tables` (`-8.56%` margin) with high-margin `Chairs` (`8.11%`) and `Office Supplies` (`Paper` `43.39%` margin).
3. **Audit West Region Order Returns:** Investigate the `11.73%` return rate in the `West` region (`189` returned orders vs `2.92%–3.32%` elsewhere) by SKU/carrier to recover fulfillment costs.

---

## Additional Documentation
- [Business Insights & Recommendations Report](docs/INSIGHTS_REPORT.md)
- [ATS Resume Bullets & Portfolio Card](docs/RESUME_AND_PORTFOLIO.md)
- [Entry-Level Data Analyst & BI Interview Q&A](docs/INTERVIEW_PREP.md)
- [Power BI Build Guide](powerbi/POWERBI_BUILD_GUIDE.md)
