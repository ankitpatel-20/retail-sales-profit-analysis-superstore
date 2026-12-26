"""Generate publication-grade Matplotlib and Seaborn charts for Retail Sales & Profit Analysis."""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
import seaborn as sns

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_CSV_PATH = PROJECT_ROOT / "data" / "processed" / "superstore_clean.csv"
FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"

NAVY = "#1B365D"
BLUE = "#2B6CB0"
TEAL = "#0D9488"
AMBER = "#D97706"
RED = "#C0392B"
GREEN = "#1E8449"
SLATE = "#4A5568"
LIGHT_GRAY = "#E2E8F0"


def _apply_theme() -> None:
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update(
        {
            "figure.facecolor": "#FFFFFF",
            "axes.facecolor": "#FFFFFF",
            "axes.edgecolor": "#CBD5E0",
            "grid.color": "#EDF2F7",
            "grid.linestyle": "--",
            "grid.linewidth": 0.7,
            "font.family": "sans-serif",
            "axes.titleweight": "bold",
            "axes.titlesize": 13,
            "axes.labelsize": 10.5,
            "xtick.labelsize": 9.5,
            "ytick.labelsize": 9.5,
        }
    )


def _currency_k_formatter(x: float, _pos: int) -> str:
    if abs(x) >= 1_000_000:
        return f"${x / 1_000_000:.1f}M"
    if abs(x) >= 1_000:
        return f"${x / 1_000:.0f}K"
    return f"${x:.0f}"


def generate_all_charts() -> list[Path]:
    """Create and save all 6 analytical figures to reports/figures/."""
    if not CLEAN_CSV_PATH.exists():
        raise FileNotFoundError(
            f"Clean CSV missing at {CLEAN_CSV_PATH}. Run src/clean_and_transform.py first."
        )

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    _apply_theme()

    df = pd.read_csv(CLEAN_CSV_PATH, dtype={"postal_code": str})
    df["order_date"] = pd.to_datetime(df["order_date"])

    saved_paths: list[Path] = []

    # -------------------------------------------------------------------------
    # Figure 1: Monthly Sales & Profit Trend with Q4 Seasonality Callouts
    # -------------------------------------------------------------------------
    monthly = (
        df.groupby("order_year_month", as_index=False)
        .agg(sales=("sales", "sum"), profit=("profit", "sum"))
        .sort_values("order_year_month")
    )
    monthly["dt"] = pd.to_datetime(monthly["order_year_month"] + "-01")
    monthly["sales_ma3"] = monthly["sales"].rolling(3, min_periods=1).mean()

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 7.5), sharex=True, gridspec_kw={"height_ratios": [2, 1.3]})
    ax1.plot(monthly["dt"], monthly["sales"], color=BLUE, linewidth=2.0, marker="o", markersize=4, label="Monthly Sales")
    ax1.plot(monthly["dt"], monthly["sales_ma3"], color=AMBER, linewidth=2.0, linestyle="--", label="3-Month Moving Avg")
    ax1.fill_between(monthly["dt"], monthly["sales"], color=BLUE, alpha=0.08)
    ax1.yaxis.set_major_formatter(mtick.FuncFormatter(_currency_k_formatter))
    ax1.set_title("Monthly Retail Sales & Profit Trajectory (2015–2018)", pad=12, color=NAVY)
    ax1.set_ylabel("Sales (USD)")
    ax1.legend(loc="upper left", frameon=True)

    # Highlight peak sales month
    peak_idx = monthly["sales"].idxmax()
    peak_row = monthly.loc[peak_idx]
    ax1.annotate(
        f"Peak: {peak_row['order_year_month']}\n(${peak_row['sales']:,.0f})",
        xy=(peak_row["dt"], peak_row["sales"]),
        xytext=(-85, -18),
        textcoords="offset points",
        fontsize=9,
        fontweight="bold",
        color=NAVY,
        arrowprops={"arrowstyle": "->", "color": NAVY, "lw": 1.1},
    )

    bar_colors = [GREEN if p >= 0 else RED for p in monthly["profit"]]
    ax2.bar(monthly["dt"], monthly["profit"], width=22, color=bar_colors, alpha=0.88)
    ax2.axhline(0, color=SLATE, linewidth=0.9)
    ax2.yaxis.set_major_formatter(mtick.FuncFormatter(_currency_k_formatter))
    ax2.set_ylabel("Profit (USD)")
    ax2.set_xlabel("Order Month")
    ax2.xaxis.set_major_locator(mdates.MonthLocator(interval=4))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    plt.xticks(rotation=30)
    sns.despine(fig=fig)
    fig.tight_layout()
    p1 = FIGURES_DIR / "01_monthly_sales_profit_trend.png"
    fig.savefig(p1, dpi=300, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(p1)

    # -------------------------------------------------------------------------
    # Figure 2: Category & Sub-Category Profitability Breakdown
    # -------------------------------------------------------------------------
    cat_df = (
        df.groupby("category", as_index=False)
        .agg(sales=("sales", "sum"), profit=("profit", "sum"))
        .sort_values("sales", ascending=False)
    )
    cat_df["margin_pct"] = cat_df["profit"] / cat_df["sales"] * 100.0

    sub_df = (
        df.groupby(["category", "sub_category"], as_index=False)
        .agg(sales=("sales", "sum"), profit=("profit", "sum"))
        .sort_values("profit", ascending=True)
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6.8), gridspec_kw={"width_ratios": [1, 1.45]})
    x = np.arange(len(cat_df))
    w = 0.36
    b1 = ax1.bar(x - w / 2, cat_df["sales"], width=w, color=BLUE, label="Total Sales")
    b2 = ax1.bar(x + w / 2, cat_df["profit"], width=w, color=TEAL, label="Total Profit")
    ax1.set_xticks(x)
    ax1.set_xticklabels(cat_df["category"], fontweight="bold")
    ax1.yaxis.set_major_formatter(mtick.FuncFormatter(_currency_k_formatter))
    ax1.set_title("Category Sales vs. Profit & Margin %", color=NAVY, pad=10)
    ax1.set_ylabel("USD ($)")
    ax1.legend(loc="upper right")
    for idx, row in enumerate(cat_df.itertuples(index=False)):
        ax1.text(idx + w / 2, row.profit + 14000, f"{row.margin_pct:.1f}%\nmargin", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=NAVY)
        ax1.text(idx - w / 2, row.sales + 12000, f"${row.sales / 1000:.0f}K", ha="center", va="bottom", fontsize=8.5, color=SLATE)
    ax1.set_ylim(0, cat_df["sales"].max() * 1.15)

    sub_colors = [RED if p < 0 else (TEAL if p >= 25000 else BLUE) for p in sub_df["profit"]]
    ax2.barh(sub_df["sub_category"], sub_df["profit"], color=sub_colors, alpha=0.92)
    ax2.axvline(0, color=SLATE, linewidth=1.0)
    ax2.xaxis.set_major_formatter(mtick.FuncFormatter(_currency_k_formatter))
    ax2.set_title("Sub-Category Profit Ranking (Loss Makers Highlighted)", color=NAVY, pad=10)
    ax2.set_xlabel("Total Profit (USD)")
    for idx, val in enumerate(sub_df["profit"]):
        offset = 1200 if val >= 0 else -1200
        ha = "left" if val >= 0 else "right"
        ax2.text(val + offset, idx, f"${val:,.0f}", va="center", ha=ha, fontsize=8.3, color=RED if val < 0 else NAVY, fontweight="bold" if val < 0 or val > 40000 else "normal")
    ax2.set_xlim(sub_df["profit"].min() * 1.65, sub_df["profit"].max() * 1.24)
    sns.despine(fig=fig)
    fig.tight_layout()
    p2 = FIGURES_DIR / "02_category_subcategory_profitability.png"
    fig.savefig(p2, dpi=300, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(p2)

    # -------------------------------------------------------------------------
    # Figure 3: Discount Profit Cliff (Scatter + Band Summary)
    # -------------------------------------------------------------------------
    band_order = ["No Discount (0%)", "Low (1%-15%)", "Moderate (16%-30%)", "High (>30%)"]
    band_df = (
        df.groupby("discount_band", as_index=False)
        .agg(
            profit=("profit", "sum"),
            sales=("sales", "sum"),
            loss_rate=("profit", lambda s: (s < 0).mean() * 100.0),
        )
    )
    band_df["discount_band"] = pd.Categorical(band_df["discount_band"], categories=band_order, ordered=True)
    band_df = band_df.sort_values("discount_band")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.8))
    sns.regplot(
        data=df,
        x=df["discount"] * 100.0,
        y="profit_margin_pct",
        ax=ax1,
        scatter_kws={"alpha": 0.25, "s": 18, "color": BLUE},
        line_kws={"color": RED, "linewidth": 2.2},
    )
    ax1.axhline(0, color=SLATE, linestyle="--", linewidth=1.0)
    ax1.axvline(30, color=AMBER, linestyle=":", linewidth=1.4, label="30% Discount Cliff")
    corr_r = float(np.corrcoef(df["discount"], df["profit_margin_pct"])[0, 1])
    ax1.set_title(f"Discount % vs. Profit Margin % (Pearson r = {corr_r:.3f})", color=NAVY, pad=10)
    ax1.set_xlabel("Discount (%)")
    ax1.set_ylabel("Profit Margin (%)")
    ax1.legend(loc="upper right")

    b_colors = [GREEN if p > 0 else RED for p in band_df["profit"]]
    bars = ax2.bar(band_df["discount_band"], band_df["profit"], color=b_colors, width=0.55)
    ax2.axhline(0, color=SLATE, linewidth=1.0)
    ax2.yaxis.set_major_formatter(mtick.FuncFormatter(_currency_k_formatter))
    ax2.set_title("Total Profit & Loss Line Rate by Discount Band", color=NAVY, pad=10)
    ax2.set_ylabel("Total Profit (USD)")
    ax2.tick_params(axis="x", rotation=12)
    for bar, row in zip(bars, band_df.itertuples(index=False)):
        y_val = bar.get_height()
        va = "bottom" if y_val >= 0 else "top"
        y_pos = y_val + 8000 if y_val >= 0 else y_val - 8000
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            y_pos,
            f"${y_val / 1000:,.0f}K\n({row.loss_rate:.1f}% loss)",
            ha="center",
            va=va,
            fontsize=8.5,
            fontweight="bold",
            color=NAVY if y_val >= 0 else RED,
        )
    ax2.set_ylim(band_df["profit"].min() * 1.35, band_df["profit"].max() * 1.22)
    sns.despine(fig=fig)
    fig.tight_layout()
    p3 = FIGURES_DIR / "03_discount_profit_cliff.png"
    fig.savefig(p3, dpi=300, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(p3)

    # -------------------------------------------------------------------------
    # Figure 4: Regional Scorecard & Top/Bottom 8 States
    # -------------------------------------------------------------------------
    reg_df = (
        df.groupby("region", as_index=False)
        .agg(sales=("sales", "sum"), profit=("profit", "sum"), avg_disc=("discount", lambda s: s.mean() * 100.0))
        .sort_values("profit", ascending=False)
    )
    reg_df["margin_pct"] = reg_df["profit"] / reg_df["sales"] * 100.0

    state_df = df.groupby("state", as_index=False)["profit"].sum().sort_values("profit", ascending=False)
    top_bottom_states = pd.concat([state_df.head(8), state_df.tail(8)]).sort_values("profit", ascending=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.2, 6.2), gridspec_kw={"width_ratios": [1.05, 1.3]})
    rx = np.arange(len(reg_df))
    ax1.bar(rx - 0.20, reg_df["sales"], width=0.34, color=BLUE, label="Sales")
    ax1.bar(rx + 0.20, reg_df["profit"], width=0.34, color=TEAL, label="Profit")
    ax1.set_xticks(rx)
    ax1.set_xticklabels(reg_df["region"], fontweight="bold")
    ax1.yaxis.set_major_formatter(mtick.FuncFormatter(_currency_k_formatter))
    ax1.set_title("Regional Sales, Profit & Margin %", color=NAVY, pad=10)
    ax1.set_ylabel("USD ($)")
    ax1.legend(loc="upper right")
    for idx, row in enumerate(reg_df.itertuples(index=False)):
        ax1.text(idx + 0.22, row.profit + 14000, f"{row.margin_pct:.1f}%\n({row.avg_disc:.0f}% disc)", ha="center", va="bottom", fontsize=8.0, color=NAVY, fontweight="bold")
    ax1.set_ylim(0, reg_df["sales"].max() * 1.18)

    st_colors = [RED if p < 0 else GREEN for p in top_bottom_states["profit"]]
    ax2.barh(top_bottom_states["state"], top_bottom_states["profit"], color=st_colors, alpha=0.9)
    ax2.axvline(0, color=SLATE, linewidth=1.0)
    ax2.xaxis.set_major_formatter(mtick.FuncFormatter(_currency_k_formatter))
    ax2.set_title("Top 8 Profitable vs. Bottom 8 Loss-Making States", color=NAVY, pad=10)
    ax2.set_xlabel("Total Profit (USD)")
    for idx, val in enumerate(top_bottom_states["profit"]):
        offset = 1500 if val >= 0 else -1500
        ha = "left" if val >= 0 else "right"
        ax2.text(val + offset, idx, f"${val:,.0f}", va="center", ha=ha, fontsize=8.3, color=RED if val < 0 else NAVY)
    ax2.set_xlim(top_bottom_states["profit"].min() * 1.55, top_bottom_states["profit"].max() * 1.25)
    sns.despine(fig=fig)
    fig.tight_layout()
    p4 = FIGURES_DIR / "04_regional_and_state_performance.png"
    fig.savefig(p4, dpi=300, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(p4)

    # -------------------------------------------------------------------------
    # Figure 5: Year x Quarter Sales Heatmap & Segment Margin Comparison
    # -------------------------------------------------------------------------
    heat_pivot = df.pivot_table(
        index="order_year",
        columns="order_quarter",
        values="sales",
        aggfunc="sum",
    )
    heat_pivot.columns = [f"Q{c}" for c in heat_pivot.columns]

    seg_df = (
        df.groupby("segment", as_index=False)
        .agg(sales=("sales", "sum"), profit=("profit", "sum"))
        .sort_values("sales", ascending=False)
    )
    seg_df["margin_pct"] = seg_df["profit"] / seg_df["sales"] * 100.0

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2), gridspec_kw={"width_ratios": [1.25, 1]})
    sns.heatmap(
        heat_pivot / 1000.0,
        annot=True,
        fmt=",.1f",
        cmap="Blues",
        linewidths=0.6,
        cbar_kws={"label": "Sales ($ Thousands)"},
        ax=ax1,
    )
    ax1.set_title("Quarterly Sales Seasonality Heatmap ($K)", color=NAVY, pad=10)
    ax1.set_xlabel("Order Quarter")
    ax1.set_ylabel("Order Year")

    sx = np.arange(len(seg_df))
    ax2.bar(sx - 0.18, seg_df["sales"], width=0.35, color=NAVY, label="Sales")
    ax2.bar(sx + 0.18, seg_df["profit"], width=0.35, color=AMBER, label="Profit")
    ax2.set_xticks(sx)
    ax2.set_xticklabels(seg_df["segment"], fontweight="bold")
    ax2.yaxis.set_major_formatter(mtick.FuncFormatter(_currency_k_formatter))
    ax2.set_title("Customer Segment Revenue & Margin %", color=NAVY, pad=10)
    ax2.set_ylabel("USD ($)")
    ax2.legend(loc="upper right")
    for idx, row in enumerate(seg_df.itertuples(index=False)):
        ax2.text(idx + 0.18, row.profit + 20000, f"{row.margin_pct:.1f}%\nmargin", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=NAVY)
    ax2.set_ylim(0, seg_df["sales"].max() * 1.15)
    sns.despine(fig=fig, left=False)
    fig.tight_layout()
    p5 = FIGURES_DIR / "05_quarterly_seasonality_heatmap.png"
    fig.savefig(p5, dpi=300, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(p5)

    # -------------------------------------------------------------------------
    # Figure 6: Customer Pareto Curve & Shipping Mode SLA vs Margin
    # -------------------------------------------------------------------------
    cust_sales = df.groupby("customer_id")["sales"].sum().sort_values(ascending=False).to_numpy()
    cum_cust_pct = np.arange(1, len(cust_sales) + 1) / len(cust_sales) * 100.0
    cum_rev_pct = np.cumsum(cust_sales) / cust_sales.sum() * 100.0
    idx_80 = int(np.searchsorted(cum_rev_pct, 80.0))
    pct_cust_80 = float(cum_cust_pct[idx_80])

    ship_df = (
        df.groupby("ship_mode", as_index=False)
        .agg(avg_days=("ship_days", "mean"), sales=("sales", "sum"), profit=("profit", "sum"))
        .sort_values("avg_days")
    )
    ship_df["margin_pct"] = ship_df["profit"] / ship_df["sales"] * 100.0

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.4))
    ax1.plot(cum_cust_pct, cum_rev_pct, color=NAVY, linewidth=2.3, label="Cumulative Revenue %")
    ax1.plot([0, 100], [0, 100], color=SLATE, linestyle="--", linewidth=1.0, label="Equality Line")
    ax1.axhline(80, color=RED, linestyle=":", linewidth=1.2)
    ax1.axvline(pct_cust_80, color=RED, linestyle=":", linewidth=1.2)
    ax1.scatter([pct_cust_80], [80.0], color=RED, s=55, zorder=5)
    ax1.annotate(
        f"{pct_cust_80:.1f}% of customers\ndrive 80% of sales",
        xy=(pct_cust_80, 80.0),
        xytext=(12, 87),
        fontsize=9,
        fontweight="bold",
        color=RED,
        arrowprops={"arrowstyle": "->", "color": RED, "lw": 1.2},
    )
    ax1.set_title("Customer Revenue Concentration (Pareto Curve)", color=NAVY, pad=10)
    ax1.set_xlabel("Cumulative % of Customers (Ranked by Sales)")
    ax1.set_ylabel("Cumulative % of Total Sales")
    ax1.legend(loc="lower right")

    bars = ax2.bar(ship_df["ship_mode"], ship_df["margin_pct"], color=TEAL, width=0.52)
    ax2.set_title("Shipping Mode Margin % & Avg Delivery Days", color=NAVY, pad=10)
    ax2.set_ylabel("Profit Margin (%)")
    ax2.set_ylim(0, ship_df["margin_pct"].max() * 1.28)
    for bar, row in zip(bars, ship_df.itertuples(index=False)):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.35,
            f"{row.margin_pct:.2f}%\n({row.avg_days:.2f} days)",
            ha="center",
            va="bottom",
            fontsize=8.7,
            fontweight="bold",
            color=NAVY,
        )
    sns.despine(fig=fig)
    fig.tight_layout()
    p6 = FIGURES_DIR / "06_customer_pareto_and_shipping.png"
    fig.savefig(p6, dpi=300, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(p6)

    return saved_paths


if __name__ == "__main__":
    paths = generate_all_charts()
    for p in paths:
        print(f"Generated: {p}")
