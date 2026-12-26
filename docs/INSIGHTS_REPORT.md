# Business Insights & Profit Recovery Report
**Project:** Retail Sales & Profit Analysis (2015–2018)  
**Source Data:** Sample Superstore (9,993 cleaned order line items | 5,009 orders | 793 customers)

---

## 1. Executive Scorecard

| Metric | 2015–2018 Value | Key Takeaway |
|---|---|---|
| **Total Sales** | $2,296,919.49 | Strong multi-year top-line expansion (+51.5% from 2015 to 2018) |
| **Total Profit** | $286,409.08 | 12.47% blended net margin |
| **Estimated Cost** | $2,010,510.41 | 87.53% cost-to-revenue ratio |
| **Orders / Units** | 5,009 / 37,871 | Average Order Value (AOV) of $458.56 ($57.18 profit/order) |
| **Unprofitable Lines** | 1,870 (18.71%) | Gross losses of **-$156,119.23** across **306** products |
| **Order Return Rate** | 5.91% (296 orders) | Heavily skewed toward West region (11.73%) |

---

## 2. Yearly Growth & Seasonality Analysis

| Year | Orders | Total Sales | YoY Sales % | Total Profit | YoY Profit % | Margin % | Avg Discount % |
|---|---:|---:|---:|---:|---:|---:|---:|
| **2015** | 969 | $483,966.13 | — | $49,556.03 | — | 10.24% | 15.82% |
| **2016** | 1,038 | $470,532.51 | -2.78% | $61,618.60 | +24.34% | 13.10% | 15.56% |
| **2017** | 1,315 | $609,205.60 | +29.47% | $81,795.17 | +32.74% | 13.43% | 15.47% |
| **2018** | 1,687 | $733,215.26 | +20.36% | $93,439.27 | +14.24% | 12.74% | 15.65% |

- **2016 Profit Efficiency:** Even when revenue dipped `-2.78%` in 2016, net profit climbed `+24.34%` as margin expanded by `+286 bps` (`10.24% -> 13.10%`).
- **Q4 Concentration:** Q4 generates **$878,077.56 (38.23% of total sales)** and **$110,621.66 in profit**, compared to Q1 at **$359,681.58 (15.66%)**. November 2018 marked the single highest sales month at **$118,448**.

---

## 3. Root-Cause Diagnosis: Where Is Profit Leaking?

### A. Aggressive Discounting (>30% Threshold Cliff)
Statistical analysis across all 9,993 transactions reveals a Pearson correlation of **`r = -0.8645`** between discount rate and profit margin %.

| Discount Band | Line Items | Avg Discount | Total Sales | Total Profit | Margin % | Loss Line Rate |
|---|---:|---:|---:|---:|---:|---:|
| **No Discount (0%)** | 4,798 | 0.00% | $1,087,908.47 | $320,987.60 | **29.51%** | **0.0%** |
| **Low (1%–15%)** | 146 | 11.78% | $81,927.87 | $10,448.17 | 12.75% | 14.38% |
| **Moderate (16%–30%)** | 3,883 | 20.58% | $867,539.65 | $79,980.09 | 9.22% | 18.26% |
| **High (>30%)** | 1,166 | **63.84%** | $259,543.49 | **-$125,006.78** | **-48.16%** | **97.77%** |

- **Critical Insight:** Almost **98 out of every 100** line items sold above a 30% discount lose money (`1,140 / 1,166` lines), erasing **43.6%** of the company's net profit potential.

### B. Category & Sub-Category Imbalance
- **Technology (`$145,454.95` profit, `17.40%` margin):** Generates **50.79% of total profit** from **36.40% of sales**. Led by **Copiers (`$55,617.82`, `37.20%` margin, `0` loss lines)**, **Phones (`$44,515.73`)**, and **Accessories (`$41,936.64`)**. However, **Machines** earns just **1.79% margin (`$3,384.76`)** on `$189,238.63` sales because of heavy discounts (`30.61%` avg) on high-ticket printers like *Cubify CubeX 3D Printer Double Head Print* (`-$8,879.97` profit).
- **Office Supplies (`$122,490.80` profit, `17.04%` margin):** High-margin staples **Paper (`43.39%` margin, `0` loss lines)**, **Labels (`44.42%`)**, and **Envelopes (`42.27%`)** subsidize **Supplies (`-$1,189.10`, `-2.55%`)** and **613 loss-making Binder transactions** (`37.23%` avg discount).
- **Furniture (`$18,463.33` profit, `2.49%` margin):** Contributes **32.29% of revenue ($741,718.42)** but only **6.45% of profit**. **Tables (`-$17,725.48`, `-8.56%` margin, `26.13%` avg discount)** and **Bookcases (`-$3,472.56`, `-3.02%` margin)** wipe out over half of Chairs' `$26,602.23` profit.

### C. Geographic & State Profit Divergence
- **Central Region Bottleneck:** Managed at a **24.04% average discount**, Central generates `$501,239.89` in sales (`21.82%` share) yet yields only **$39,706.36 in profit (7.92% margin)**—less than South (`$46,749.43` on `$391,721.90` sales).
- **Loss-Making States:** Four states account for **`-$70,856.53` in combined net losses**, all characterized by >32% average discounting:
  1. **Texas (Central):** `-$25,729.36` (`37.02%` avg discount)
  2. **Ohio (East):** `-$16,959.32` (`32.50%` avg discount)
  3. **Pennsylvania (East):** `-$15,559.96` (`32.86%` avg discount)
  4. **Illinois (Central):** `-$12,607.89` (`39.00%` avg discount)
- **Top Profit Engines:** **California (`$76,381.39`, `7.28%` avg discount)** and **New York (`$74,038.55`, `5.53%` avg discount)** together generate **52.5%** of company-wide net profit.
- **West Return Rate Outlier:** **West** drives **63.9%** of all returned orders (`189 / 296`), yielding an **11.73% return rate** vs. `2.92%–3.32%` in all other regions.

### D. Customer Loyalty & Revenue Concentration
- **High Retention:** `781` of `793` customers (**98.49%**) placed repeat orders.
- **Moderate Pareto Concentration:** Top **20%** of customers drive **47.96%** of sales, and **396 customers (49.94%)** account for **80%** of revenue.
- **Unprofitable VIP Alert:** The highest-revenue customer (`Sean Miller`, `$25,043.05` across `5` orders) generated **`-$1,980.74` net loss (`-7.91%` margin)** due to discounted Machines purchases.

---

## 4. Actionable Recommendations

1. **Implement Hard Discount Guardrails (Max 20% Standard Cap):** Require director approval for any discount above `20%`, and eliminate `50%–80%` clearance markdowns on **Binders**, **Machines**, and **Tables** in **TX, OH, PA, and IL**. *(Use the interactive Discount Cap Simulator in the Streamlit app to quantify margin lift.)*
2. **Re-Price or Rationalize Furniture SKUs:** Audit freight/handling margins on **Tables** (`-$17,725.48`) and **Bookcases** (`-$3,472.56`); shift promotional spend toward high-margin **Copiers**, **Accessories**, and **Paper**.
3. **Conduct West Region Return-Reason Root-Cause Audit:** Partner with West Regional Manager (`Anna Andreadi`) to isolate whether high returns (`11.73%`) stem from specific carriers, `Same Day`/`Standard Class` damage, or specific `Technology`/`Furniture` SKUs.
4. **Shift Customer Incentives from Margin-Killing Discounts to Volume Rebates:** Protect high-spend accounts like `Sean Miller` (`$25K` sales, negative margin) by replacing upfront 40%–50% line discounts with tiered annual volume credits or bundled `Office Supplies` perks.
