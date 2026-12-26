"""Interactive Streamlit BI Dashboard for Retail Sales & Profit Analysis."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
import seaborn as sns
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_CSV_PATH = PROJECT_ROOT / "data" / "processed" / "superstore_clean.csv"
DB_PATH = PROJECT_ROOT / "data" / "processed" / "retail_analytics.db"

NAVY = "#1B365D"
BLUE = "#2B6CB0"
TEAL = "#0D9488"
RED = "#C0392B"
GREEN = "#1E8449"
AMBER = "#D97706"

st.set_page_config(
    page_title="Retail Sales & Profit Analysis",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

sns.set_theme(style="whitegrid")


@st.cache_data
def load_clean_data() -> pd.DataFrame:
    df = pd.read_csv(CLEAN_CSV_PATH, dtype={"postal_code": str})
    df["order_date"] = pd.to_datetime(df["order_date"])
    df["ship_date"] = pd.to_datetime(df["ship_date"])
    return df


def run_readonly_sql(query: str) -> pd.DataFrame:
    stripped = query.strip().lstrip(";").strip()
    upper = stripped.upper()
    if not (upper.startswith("SELECT") or upper.startswith("WITH")):
        raise ValueError("Only read-only SELECT or CTE (WITH) queries are allowed.")
    forbidden = ("INSERT ", "UPDATE ", "DELETE ", "DROP ", "ALTER ", "CREATE ", "ATTACH ", "PRAGMA ")
    if any(tok in upper for tok in forbidden):
        raise ValueError("Write or DDL SQL keywords are blocked in the explorer.")
    with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as conn:
        return pd.read_sql_query(stripped, conn)


def _fmt_k(x: float, _pos: int) -> str:
    if abs(x) >= 1_000_000:
        return f"${x / 1_000_000:.1f}M"
    if abs(x) >= 1_000:
        return f"${x / 1_000:.0f}K"
    return f"${x:.0f}"


def main() -> None:
    if not CLEAN_CSV_PATH.exists():
        st.error("Cleaned dataset not found. Please run `python src/run_pipeline.py` first.")
        st.stop()

    df = load_clean_data()

    st.title("Retail Sales & Profit Analysis Dashboard")
    st.caption(
        "Executive BI Workspace | Public Sample Superstore Dataset (2015–2018) | "
        "Powered by Python, Pandas, SQLite Star Schema, Matplotlib & Seaborn"
    )

    # -------------------------------------------------------------------------
    # Sidebar Filters
    # -------------------------------------------------------------------------
    st.sidebar.header("Dashboard Filters")
    min_dt = df["order_date"].min().date()
    max_dt = df["order_date"].max().date()
    date_range = st.sidebar.date_input("Order Date Range", value=(min_dt, max_dt), min_value=min_dt, max_value=max_dt)

    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_dt, end_dt = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
    else:
        start_dt, end_dt = pd.to_datetime(min_dt), pd.to_datetime(max_dt)

    selected_regions = st.sidebar.multiselect(
        "Region", options=sorted(df["region"].unique()), default=sorted(df["region"].unique())
    )
    selected_segments = st.sidebar.multiselect(
        "Customer Segment", options=sorted(df["segment"].unique()), default=sorted(df["segment"].unique())
    )
    selected_categories = st.sidebar.multiselect(
        "Product Category", options=sorted(df["category"].unique()), default=sorted(df["category"].unique())
    )
    selected_ship_modes = st.sidebar.multiselect(
        "Ship Mode", options=sorted(df["ship_mode"].unique()), default=sorted(df["ship_mode"].unique())
    )

    filtered = df[
        (df["order_date"] >= start_dt)
        & (df["order_date"] <= end_dt)
        & (df["region"].isin(selected_regions))
        & (df["segment"].isin(selected_segments))
        & (df["category"].isin(selected_categories))
        & (df["ship_mode"].isin(selected_ship_modes))
    ].copy()

    if filtered.empty:
        st.warning("No records match the current filter selection. Please widen your filters.")
        st.stop()

    # -------------------------------------------------------------------------
    # Top KPI Strip
    # -------------------------------------------------------------------------
    total_sales = float(filtered["sales"].sum())
    total_profit = float(filtered["profit"].sum())
    margin_pct = (total_profit / total_sales * 100.0) if total_sales else 0.0
    total_orders = int(filtered["order_id"].nunique())
    aov = total_sales / total_orders if total_orders else 0.0
    loss_rate = float((filtered["profit"] < 0).mean() * 100.0)
    returned_orders = int(filtered.loc[filtered["is_returned"] == 1, "order_id"].nunique())
    return_rate = (returned_orders / total_orders * 100.0) if total_orders else 0.0

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Total Sales", f"${total_sales:,.0f}", f"{len(filtered):,} line items")
    k2.metric("Total Profit", f"${total_profit:,.0f}", f"{margin_pct:.2f}% margin")
    k3.metric("Total Orders", f"{total_orders:,}", f"AOV ${aov:,.2f}")
    k4.metric("Loss Line Rate", f"{loss_rate:.1f}%", f"{int((filtered['profit'] < 0).sum()):,} unprofitable lines", delta_color="inverse")
    k5.metric("Order Return Rate", f"{return_rate:.2f}%", f"{returned_orders:,} returned orders", delta_color="inverse")

    st.divider()

    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        [
            "Executive Overview",
            "Category & Sub-Category",
            "Discount & What-If Simulator",
            "Geography & Customers",
            "SQL Explorer & Export",
        ]
    )

    # -------------------------------------------------------------------------
    # Tab 1: Executive Overview
    # -------------------------------------------------------------------------
    with tab1:
        c_left, c_right = st.columns([1.45, 1])
        with c_left:
            st.subheader("Monthly Sales & Profit Trend")
            monthly = (
                filtered.groupby("order_year_month", as_index=False)
                .agg(sales=("sales", "sum"), profit=("profit", "sum"))
                .sort_values("order_year_month")
            )
            monthly["dt"] = pd.to_datetime(monthly["order_year_month"] + "-01")
            fig, ax = plt.subplots(figsize=(9, 4.2))
            ax.plot(monthly["dt"], monthly["sales"], color=BLUE, linewidth=2, marker="o", markersize=3.5, label="Sales")
            ax.plot(monthly["dt"], monthly["profit"], color=TEAL, linewidth=2, marker="s", markersize=3.5, label="Profit")
            ax.fill_between(monthly["dt"], monthly["sales"], color=BLUE, alpha=0.08)
            ax.yaxis.set_major_formatter(mtick.FuncFormatter(_fmt_k))
            ax.legend(loc="upper left")
            ax.set_xlabel("Order Month")
            ax.set_ylabel("USD ($)")
            plt.xticks(rotation=25)
            sns.despine(fig=fig)
            st.pyplot(fig, width="stretch")
            plt.close(fig)

        with c_right:
            st.subheader("Yearly Performance Summary")
            yearly = (
                filtered.groupby("order_year", as_index=False)
                .agg(
                    Orders=("order_id", "nunique"),
                    Sales=("sales", "sum"),
                    Profit=("profit", "sum"),
                    Avg_Discount=("discount", lambda s: s.mean() * 100.0),
                )
                .sort_values("order_year")
            )
            yearly["Margin %"] = (yearly["Profit"] / yearly["Sales"] * 100.0).round(2)
            yearly["YoY Sales %"] = (yearly["Sales"].pct_change() * 100.0).round(2)
            st.dataframe(
                yearly.style.format(
                    {
                        "Orders": "{:,}",
                        "Sales": "${:,.2f}",
                        "Profit": "${:,.2f}",
                        "Avg_Discount": "{:.2f}%",
                        "Margin %": "{:.2f}%",
                        "YoY Sales %": "{:.2f}%",
                    },
                    na_rep="-",
                ),
                width="stretch",
                hide_index=True,
            )

            st.subheader("Quarterly Seasonality")
            qtr = (
                filtered.groupby("order_quarter", as_index=False)
                .agg(Orders=("order_id", "nunique"), Sales=("sales", "sum"), Profit=("profit", "sum"))
                .sort_values("order_quarter")
            )
            qtr["Quarter"] = "Q" + qtr["order_quarter"].astype(str)
            qtr["Margin %"] = (qtr["Profit"] / qtr["Sales"] * 100.0).round(2)
            st.dataframe(
                qtr[["Quarter", "Orders", "Sales", "Profit", "Margin %"]].style.format(
                    {"Orders": "{:,}", "Sales": "${:,.2f}", "Profit": "${:,.2f}", "Margin %": "{:.2f}%"}
                ),
                width="stretch",
                hide_index=True,
            )

    # -------------------------------------------------------------------------
    # Tab 2: Category & Sub-Category
    # -------------------------------------------------------------------------
    with tab2:
        c1, c2 = st.columns([1.2, 1])
        sub_df = (
            filtered.groupby(["category", "sub_category"], as_index=False)
            .agg(
                Orders=("order_id", "nunique"),
                Units=("quantity", "sum"),
                Sales=("sales", "sum"),
                Profit=("profit", "sum"),
                Avg_Discount=("discount", lambda s: s.mean() * 100.0),
                Loss_Lines=("profit", lambda s: int((s < 0).sum())),
            )
            .sort_values("Profit", ascending=True)
        )
        sub_df["Margin %"] = (sub_df["Profit"] / sub_df["Sales"] * 100.0).round(2)

        with c1:
            st.subheader("Sub-Category Profit Ranking")
            fig, ax = plt.subplots(figsize=(8, 6))
            colors = [RED if p < 0 else (TEAL if p >= 25000 else BLUE) for p in sub_df["Profit"]]
            ax.barh(sub_df["sub_category"], sub_df["Profit"], color=colors)
            ax.axvline(0, color="#4A5568", linewidth=1)
            ax.xaxis.set_major_formatter(mtick.FuncFormatter(_fmt_k))
            ax.set_xlabel("Total Profit (USD)")
            sns.despine(fig=fig)
            st.pyplot(fig, width="stretch")
            plt.close(fig)

        with c2:
            st.subheader("Sub-Category Margin & Loss Scorecard")
            st.dataframe(
                sub_df.sort_values("Profit", ascending=False).style.format(
                    {
                        "Orders": "{:,}",
                        "Units": "{:,}",
                        "Sales": "${:,.2f}",
                        "Profit": "${:,.2f}",
                        "Avg_Discount": "{:.2f}%",
                        "Margin %": "{:.2f}%",
                    }
                ),
                width="stretch",
                hide_index=True,
                height=480,
            )

        st.subheader("Top 10 Loss-Making Products in Current Selection")
        loss_prods = (
            filtered.groupby(["product_id", "product_name", "category", "sub_category"], as_index=False)
            .agg(Lines=("row_id", "count"), Sales=("sales", "sum"), Profit=("profit", "sum"), Avg_Discount=("discount", lambda s: s.mean() * 100.0))
        )
        loss_prods = loss_prods[loss_prods["Profit"] < 0].sort_values("Profit").head(10)
        st.dataframe(
            loss_prods.style.format({"Sales": "${:,.2f}", "Profit": "${:,.2f}", "Avg_Discount": "{:.1f}%"}),
            width="stretch",
            hide_index=True,
        )

    # -------------------------------------------------------------------------
    # Tab 3: Discount Diagnostics & What-If Simulator
    # -------------------------------------------------------------------------
    with tab3:
        st.subheader("Interactive Discount Cap What-If Simulator")
        st.markdown(
            "Test how capping maximum line-item discounts impacts net profit and margin "
            "(recomputing revenue at `(1 - capped_discount) / (1 - actual_discount)` while holding estimated product cost constant)."
        )
        cap_pct = st.slider("Maximum Allowed Discount (%)", min_value=0, max_value=80, value=20, step=5)
        cap_dec = cap_pct / 100.0

        sim_df = filtered.copy()
        over_cap = sim_df["discount"] > cap_dec
        gross_list_price = np.where(sim_df["discount"] < 1.0, sim_df["sales"] / (1.0 - sim_df["discount"]), sim_df["sales"])
        sim_sales = np.where(over_cap, gross_list_price * (1.0 - cap_dec), sim_df["sales"])
        sim_profit = sim_sales - sim_df["estimated_cost"]

        actual_p = float(sim_df["profit"].sum())
        projected_p = float(sim_profit.sum())
        projected_s = float(sim_sales.sum())
        projected_margin = (projected_p / projected_s * 100.0) if projected_s else 0.0

        s1, s2, s3 = st.columns(3)
        s1.metric("Affected Line Items", f"{int(over_cap.sum()):,}", f"{over_cap.mean() * 100.0:.1f}% of selection")
        s2.metric("Simulated Total Profit", f"${projected_p:,.0f}", f"+${projected_p - actual_p:,.0f} vs actual")
        s3.metric("Simulated Margin %", f"{projected_margin:.2f}%", f"{projected_margin - margin_pct:+.2f} pp")

        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Discount % vs. Profit Margin %")
            fig, ax = plt.subplots(figsize=(7, 4.5))
            sns.regplot(
                x=filtered["discount"] * 100.0,
                y=filtered["profit_margin_pct"],
                ax=ax,
                scatter_kws={"alpha": 0.25, "s": 16, "color": BLUE},
                line_kws={"color": RED, "linewidth": 2},
            )
            ax.axhline(0, color="#4A5568", linestyle="--", linewidth=1)
            ax.axvline(cap_pct, color=AMBER, linestyle=":", linewidth=1.8, label=f"Simulated Cap ({cap_pct}%)")
            ax.set_xlabel("Discount (%)")
            ax.set_ylabel("Profit Margin (%)")
            ax.legend()
            sns.despine(fig=fig)
            st.pyplot(fig, width="stretch")
            plt.close(fig)

        with c2:
            st.subheader("Profitability by Discount Band")
            band_order = ["No Discount (0%)", "Low (1%-15%)", "Moderate (16%-30%)", "High (>30%)"]
            b_df = (
                filtered.groupby("discount_band", as_index=False)
                .agg(
                    Lines=("row_id", "count"),
                    Sales=("sales", "sum"),
                    Profit=("profit", "sum"),
                    Loss_Rate=("profit", lambda s: (s < 0).mean() * 100.0),
                )
            )
            b_df["discount_band"] = pd.Categorical(b_df["discount_band"], categories=band_order, ordered=True)
            b_df = b_df.sort_values("discount_band")
            b_df["Margin %"] = (b_df["Profit"] / b_df["Sales"] * 100.0).round(2)
            st.dataframe(
                b_df.style.format({"Lines": "{:,}", "Sales": "${:,.2f}", "Profit": "${:,.2f}", "Loss_Rate": "{:.1f}%", "Margin %": "{:.2f}%"}),
                width="stretch",
                hide_index=True,
            )

    # -------------------------------------------------------------------------
    # Tab 4: Geography & Customers
    # -------------------------------------------------------------------------
    with tab4:
        st.subheader("Regional & Manager Scorecard")
        reg_df = (
            filtered.groupby(["region", "regional_manager"], as_index=False)
            .agg(
                Orders=("order_id", "nunique"),
                Customers=("customer_id", "nunique"),
                Sales=("sales", "sum"),
                Profit=("profit", "sum"),
                Avg_Discount=("discount", lambda s: s.mean() * 100.0),
            )
            .sort_values("Profit", ascending=False)
        )
        reg_df["Margin %"] = (reg_df["Profit"] / reg_df["Sales"] * 100.0).round(2)
        st.dataframe(
            reg_df.style.format({"Orders": "{:,}", "Customers": "{:,}", "Sales": "${:,.2f}", "Profit": "${:,.2f}", "Avg_Discount": "{:.2f}%", "Margin %": "{:.2f}%"}),
            width="stretch",
            hide_index=True,
        )

        g1, g2 = st.columns(2)
        state_agg = filtered.groupby("state", as_index=False).agg(Sales=("sales", "sum"), Profit=("profit", "sum"))
        with g1:
            st.subheader("Top 10 States by Profit")
            st.dataframe(
                state_agg.sort_values("Profit", ascending=False).head(10).style.format({"Sales": "${:,.2f}", "Profit": "${:,.2f}"}),
                width="stretch",
                hide_index=True,
            )
        with g2:
            st.subheader("Bottom 10 States by Profit")
            st.dataframe(
                state_agg.sort_values("Profit", ascending=True).head(10).style.format({"Sales": "${:,.2f}", "Profit": "${:,.2f}"}),
                width="stretch",
                hide_index=True,
            )

        st.subheader("Top 10 Customers by Sales")
        cust_top = (
            filtered.groupby(["customer_id", "customer_name", "segment"], as_index=False)
            .agg(Orders=("order_id", "nunique"), Sales=("sales", "sum"), Profit=("profit", "sum"))
            .sort_values("Sales", ascending=False)
            .head(10)
        )
        cust_top["Margin %"] = (cust_top["Profit"] / cust_top["Sales"] * 100.0).round(2)
        st.dataframe(
            cust_top.style.format({"Sales": "${:,.2f}", "Profit": "${:,.2f}", "Margin %": "{:.2f}%"}),
            width="stretch",
            hide_index=True,
        )

    # -------------------------------------------------------------------------
    # Tab 5: SQLite Explorer & Export
    # -------------------------------------------------------------------------
    with tab5:
        st.subheader("SQLite Star Schema Query Explorer")
        preset_queries = {
            "Monthly KPIs (vw_monthly_kpis)": "SELECT * FROM vw_monthly_kpis LIMIT 24;",
            "Category Profitability (vw_category_profitability)": "SELECT * FROM vw_category_profitability;",
            "Discount Band Impact (vw_discount_impact)": "SELECT * FROM vw_discount_impact;",
            "Regional Performance (vw_regional_performance)": "SELECT * FROM vw_regional_performance ORDER BY total_profit DESC LIMIT 15;",
            "Top 10 Loss-Making Products": "SELECT * FROM vw_loss_making_products LIMIT 10;",
            "Top 10 Customers by RFM Sales": "SELECT * FROM vw_customer_rfm ORDER BY monetary_sales DESC LIMIT 10;",
        }
        chosen = st.selectbox("Select Analytical View / Preset Query", list(preset_queries.keys()))
        sql_input = st.text_area("Read-Only SQL Query (SQLite)", value=preset_queries[chosen], height=110)

        if DB_PATH.exists():
            try:
                res_df = run_readonly_sql(sql_input)
                st.dataframe(res_df, width="stretch", hide_index=True)
            except Exception as exc:
                st.error(f"SQL Error: {exc}")
        else:
            st.warning("SQLite database not found. Run `python src/build_database.py` first.")

        st.subheader("Download Filtered Dataset")
        csv_bytes = filtered.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download Filtered Clean Data (CSV)",
            data=csv_bytes,
            file_name="superstore_filtered.csv",
            mime="text/csv",
        )


if __name__ == "__main__":
    main()
