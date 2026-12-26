# Entry-Level Data Analyst & BI Developer — Project Interview Prep

Use these 15 concise, data-backed answers to walk interviewers confidently through your **Retail Sales & Profit Analysis** project.

---

### Business & Analytical Insights
**1. Walk me through this project in 60 seconds.**  
> I analyzed 4 years of US retail transactions (`9,993` cleaned line items, `$2.30M` sales, `$286.4K` profit, `12.47%` margin) using Python, SQLite, Excel, Streamlit, and Power BI. The business grew top-line sales by 51.5% from 2015 to 2018, but **18.71% of transactions lost money (`-$156.1K`)**. My analysis proved that **discounts above 30% caused `-$125.0K` in net losses (`97.77%` loss rate, `r = -0.8645`)**, **Furniture (`2.49%` margin)** underperformed **Technology (`17.40%`)** due to `Tables` and `Bookcases`, and the **West region** had an outlier **11.73% return rate**.

**2. What was your single biggest insight, and what action did you recommend?**  
> Orders with `0%` discount averaged a **29.51% margin ($321K profit)**, whereas orders discounted `>30%` averaged **-48.16% margin (-$125K loss)**—concentrated heavily in **Texas, Ohio, Pennsylvania, and Illinois** (all averaging `32%–39%` discounts). I recommended capping standard discounts at **20%** with manager sign-off above that threshold and built an interactive **What-If Discount Cap Simulator** in Streamlit to quantify the profit recovery.

**3. Why did Furniture generate nearly a third of revenue ($742K) but only 6.45% of profit ($18.5K)?**  
> Two sub-categories pulled the entire category down: **Tables (`-$17,725.48`, `-8.56%` margin, `26.13%` avg discount)** and **Bookcases (`-$3,472.56`, `-3.02%` margin)**, offsetting `Chairs` (`$26.6K`) and `Furnishings` (`$13.1K`). Heavy discounting on high-shipping-weight items erased unit margins.

---

### Data Cleaning & Engineering (Python / Pandas / NumPy)
**4. What data quality issues did you find in the raw dataset, and how did you handle them?**  
> Three concrete issues:  
> 1. The raw CSV (`10,800` lines) concatenated **three sections** (`9,994` Orders, `4` Regional Managers, and `800` Returns entries) into one file—I dynamically parsed and split them instead of dropping rows.  
> 2. **11 rows** in `Burlington, Vermont` were missing `Postal Code`, and numeric parsing dropped leading zeros—I imputed `'05401'` and formatted all ZIPs as 5-character text strings.  
> 3. **1 exact duplicate order line** (`US-2015-150119`, `FUR-CH-10002965`) had a distinct synthetic `Row ID` (`3406` vs `3407`). Deduplicating across business columns excluding `Row ID` removed that duplicate (`9,993` clean rows) while preserving `7` legitimate same-order multi-line purchases.

**5. Why did you keep `Postal Code` as a string instead of an integer?**  
> Northeast US ZIP codes like `05401` (Burlington, VT) and `01040` (Holyoke, MA) start with `0`. Storing them as integers strips the leading zero and breaks downstream joins and Power BI / Excel geographic mapping.

**6. How did you use NumPy alongside Pandas?**  
> I used `np.corrcoef()` to quantify the linear correlation between discount and profit margin (`r = -0.8645`), `np.cumsum()` and `np.searchsorted()` to calculate exact Pareto 80/20 customer concentration (`396` customers = `49.94%` drive `80%` of sales), and `np.where()` for vectorized feature engineering and What-If discount simulation.

---

### SQL & Data Modeling
**7. Why did you build a Star Schema instead of keeping one flat table?**  
> A Star Schema (`fact_sales` connected to `dim_customer`, `dim_product`, `dim_geography`, `dim_date`) eliminates repeated text attributes, accelerates filtering/grouping in both SQLite and Power BI, enables proper Time Intelligence via a continuous `dim_date` table, and enforces referential integrity (`PRAGMA foreign_key_check`).

**8. What modeling trap did you discover in `dim_product`?**  
> In Sample Superstore, **32 `Product ID` values map to multiple distinct `Product Name` strings**. Making `product_id` the primary key causes duplicate key violations or many-to-many join blowups. I introduced an integer surrogate key `product_key` on unique `(product_id, product_name)` pairs (`1,894` rows).

**9. Explain a window function you wrote in SQL.**  
> In `sql/03_business_queries.sql`, I used `LAG(sales) OVER (ORDER BY year)` inside a CTE to compute YoY sales/profit growth (`-2.78%` in 2016, `+29.47%` in 2017, `+20.36%` in 2018), `RANK() OVER (PARTITION BY category ORDER BY total_profit DESC)` to rank sub-categories within each category, and `SUM(total_sales) OVER (PARTITION BY year ORDER BY month)` for YTD running totals.

---

### Power BI (DAX & Power Query)
**10. How do you handle two date columns (`Order Date` and `Ship Date`) in Power BI?**  
> I connect `fact_sales[order_date_key]` -> `dim_date[date_key]` as the **Active** relationship, and `fact_sales[ship_date_key]` -> `dim_date[date_key]` as an **Inactive** relationship. When analyzing shipped sales, I activate the second path inside DAX using `CALCULATE([Total Sales], USERELATIONSHIP(fact_sales[ship_date_key], dim_date[date_key]))`.

**11. Why did you use `DIVIDE()` instead of `/` in DAX, and why create a dedicated `_Measures` table?**  
> `DIVIDE(num, den, 0)` safely handles divide-by-zero conditions without throwing `Infinity` or `NaN` errors in report cards. Storing all measures in a dedicated `_Measures` folder keeps the Fields pane clean and separates business logic from raw storage tables.

**12. How does your Power Query M script prevent refresh failures?**  
> It parameterizes the project root (`p_ProjectRoot`), explicitly pins column types (`Postal Code` as `type text` with `Text.PadStart(..., 5, "0")`), filters out the concatenated `Person`/`Returned` footer rows if reading raw CSV, and uses `"en-US"` locale parsing so `MM/DD/YYYY` dates don't fail on non-US regional machines.

---

### Excel, Visualization & Testing
**13. How did you avoid hardcoded numbers in Excel?**  
> All KPI cards and summary tables in `Executive_Dashboard`, `SubCategory_Analysis`, `Discount_&_Returns`, and `State_Performance` use live dynamic Excel formulas (`SUM`, `SUMIF`, `COUNTIF`, `COUNTIFS`, `AVERAGEIF`) referencing the `Clean_Data` sheet, paired with conditional formatting and native Excel charts.

**14. Why did you build both static Matplotlib/Seaborn charts and an interactive Streamlit app?**  
> Static 300 DPI Matplotlib/Seaborn figures embed cleanly into executive PDFs, slide decks, and GitHub READMEs with precise annotations, while Streamlit empowers stakeholders to slice by region/category/date, run read-only SQLite queries, and test discount policies interactively.

**15. How did you test and validate your analytics pipeline?**  
> I wrote **13 `pytest` automated tests** checking raw/clean invariants (`0` nulls, `0` exact duplicates, `05401` Burlington ZIP fix, `ship_date >= order_date`), SQLite foreign keys and all 12 SQL queries, floating-point reconciliation between Pandas and SQL (`<$0.05` tolerance across `$2.30M`), Excel workbook sheet/formula integrity, chart file validity, and SQL-injection/write protection in the Streamlit SQL Explorer.
