"""Build a multi-sheet, formula-driven executive Excel workbook using openpyxl.

Creates excel/Retail_Sales_Profit_Analysis.xlsx containing:
  1. Executive_Dashboard (dynamic KPIs, Yearly/Category/Region tables, native charts)
  2. SubCategory_Analysis (17 sub-categories with conditional formatting & bar chart)
  3. Discount_&_Returns (discount band profit cliff, ship mode SLA & chart)
  4. State_Performance (49 US states/DC ranked by profit with conditional highlights)
  5. Clean_Data (9,993 cleaned transactional records with filters & frozen headers)
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_CSV_PATH = PROJECT_ROOT / "data" / "processed" / "superstore_clean.csv"
EXCEL_PATH = PROJECT_ROOT / "excel" / "Retail_Sales_Profit_Analysis.xlsx"

NAVY_FILL = PatternFill("solid", fgColor="1B365D")
SLATE_FILL = PatternFill("solid", fgColor="2C5282")
SUBHEADER_FILL = PatternFill("solid", fgColor="EBF2FA")
CARD_BG_FILL = PatternFill("solid", fgColor="F7FAFC")
ZEBRA_FILL = PatternFill("solid", fgColor="F8FAFC")
RED_FILL = PatternFill("solid", fgColor="FADBD8")
GREEN_FILL = PatternFill("solid", fgColor="D4EFDF")

TITLE_FONT = Font(name="Calibri", size=16, bold=True, color="FFFFFF")
SUBTITLE_FONT = Font(name="Calibri", size=10, italic=True, color="E2E8F0")
SECTION_FONT = Font(name="Calibri", size=12, bold=True, color="1B365D")
HEADER_FONT = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
BOLD_FONT = Font(name="Calibri", size=10, bold=True, color="1A202C")
REGULAR_FONT = Font(name="Calibri", size=10, color="1A202C")
KPI_LABEL_FONT = Font(name="Calibri", size=9, bold=True, color="4A5568")
KPI_VAL_FONT = Font(name="Calibri", size=14, bold=True, color="1B365D")

THIN_GRAY = Side(style="thin", color="CBD5E0")
MED_NAVY = Side(style="medium", color="1B365D")
CELL_BORDER = Border(left=THIN_GRAY, right=THIN_GRAY, top=THIN_GRAY, bottom=THIN_GRAY)
CARD_BORDER = Border(left=MED_NAVY, right=THIN_GRAY, top=THIN_GRAY, bottom=THIN_GRAY)

FMT_CURRENCY = "$#,##0.00;($#,##0.00);\"-\""
FMT_CURRENCY_INT = "$#,##0;($#,##0);\"-\""
FMT_INT = "#,##0"
FMT_PCT = "0.00%"
FMT_DEC = "0.00"


def _style_banner(ws, max_col: int, title: str, subtitle: str) -> None:
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max_col)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max_col)
    c1 = ws.cell(row=1, column=1, value=title)
    c2 = ws.cell(row=2, column=1, value=subtitle)
    for col in range(1, max_col + 1):
        ws.cell(row=1, column=col).fill = NAVY_FILL
        ws.cell(row=2, column=col).fill = NAVY_FILL
    c1.font = TITLE_FONT
    c1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    c2.font = SUBTITLE_FONT
    c2.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 28
    ws.row_dimensions[2].height = 18


def _style_table_header(ws, row: int, headers: list[str], start_col: int = 1) -> None:
    ws.row_dimensions[row].height = 22
    for idx, text in enumerate(headers):
        cell = ws.cell(row=row, column=start_col + idx, value=text)
        cell.fill = SLATE_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = CELL_BORDER


def _apply_row_style(ws, row: int, start_col: int, end_col: int, formats: dict[int, str], bold: bool = False) -> None:
    fill = ZEBRA_FILL if row % 2 == 1 and not bold else PatternFill(fill_type=None)
    if bold:
        fill = SUBHEADER_FILL
    for col in range(start_col, end_col + 1):
        cell = ws.cell(row=row, column=col)
        cell.font = BOLD_FONT if bold else REGULAR_FONT
        if fill.fill_type:
            cell.fill = fill
        cell.border = CELL_BORDER
        if col in formats:
            cell.number_format = formats[col]
            cell.alignment = Alignment(horizontal="right", vertical="center")
        else:
            cell.alignment = Alignment(horizontal="left", vertical="center")


def _auto_fit_columns(ws, min_width: int = 11, max_width: int = 44) -> None:
    for col_cells in ws.columns:
        col_idx = col_cells[0].column
        col_letter = get_column_letter(col_idx)
        max_len = 0
        for cell in col_cells[:300]:
            if cell.row in (1, 2):
                continue
            val = cell.value
            if val is None:
                continue
            s = str(val)
            if s.startswith("="):
                s = "$123,456.78"
            max_len = max(max_len, len(s))
        ws.column_dimensions[col_letter].width = max(min_width, min(max_len + 4, max_width))


def build_excel_workbook() -> Path:
    """Build and save the Excel analytics workbook."""
    if not CLEAN_CSV_PATH.exists():
        raise FileNotFoundError(
            f"Clean CSV missing at {CLEAN_CSV_PATH}. Run src/clean_and_transform.py first."
        )

    EXCEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(CLEAN_CSV_PATH, dtype={"postal_code": str})
    df["order_date"] = pd.to_datetime(df["order_date"])
    df["ship_date"] = pd.to_datetime(df["ship_date"])

    n_rows = len(df)
    last_data_row = n_rows + 1

    wb = Workbook()
    # Clean_Data created last, Executive_Dashboard is default active sheet
    ws_dash = wb.active
    ws_dash.title = "Executive_Dashboard"
    ws_sub = wb.create_sheet("SubCategory_Analysis")
    ws_disc = wb.create_sheet("Discount_&_Returns")
    ws_state = wb.create_sheet("State_Performance")
    ws_data = wb.create_sheet("Clean_Data")

    # -------------------------------------------------------------------------
    # 1. Populate Clean_Data first so we know exact Excel column letters
    # -------------------------------------------------------------------------
    export_cols = [
        "row_id",
        "order_id",
        "order_date",
        "ship_date",
        "ship_mode",
        "ship_days",
        "customer_id",
        "customer_name",
        "segment",
        "country",
        "region",
        "regional_manager",
        "state",
        "city",
        "postal_code",
        "product_id",
        "category",
        "sub_category",
        "product_name",
        "sales",
        "quantity",
        "unit_price",
        "discount",
        "discount_band",
        "profit",
        "estimated_cost",
        "is_profitable",
        "is_returned",
        "returned_status",
        "order_year",
        "order_quarter",
        "order_month",
        "order_year_month",
    ]
    col_letter = {name: get_column_letter(idx + 1) for idx, name in enumerate(export_cols)}

    ws_data.append(export_cols)
    for col_idx in range(1, len(export_cols) + 1):
        c = ws_data.cell(row=1, column=col_idx)
        c.fill = NAVY_FILL
        c.font = HEADER_FONT
        c.alignment = Alignment(horizontal="center", vertical="center")

    for row_vals in df[export_cols].itertuples(index=False, name=None):
        ws_data.append(list(row_vals))

    ws_data.freeze_panes = "A2"
    ws_data.auto_filter.ref = f"A1:{get_column_letter(len(export_cols))}{last_data_row}"

    # Format Clean_Data columns
    date_cols_idx = [export_cols.index("order_date") + 1, export_cols.index("ship_date") + 1]
    curr_cols_idx = [
        export_cols.index("sales") + 1,
        export_cols.index("unit_price") + 1,
        export_cols.index("profit") + 1,
        export_cols.index("estimated_cost") + 1,
    ]
    pct_cols_idx = [export_cols.index("discount") + 1]
    text_zip_idx = export_cols.index("postal_code") + 1

    for r in range(2, last_data_row + 1):
        for ci in date_cols_idx:
            ws_data.cell(row=r, column=ci).number_format = "yyyy-mm-dd"
        for ci in curr_cols_idx:
            ws_data.cell(row=r, column=ci).number_format = FMT_CURRENCY
        for ci in pct_cols_idx:
            ws_data.cell(row=r, column=ci).number_format = FMT_PCT
        ws_data.cell(row=r, column=text_zip_idx).number_format = "@"

    def rng(col_name: str) -> str:
        ltr = col_letter[col_name]
        return f"Clean_Data!${ltr}$2:${ltr}${last_data_row}"

    # -------------------------------------------------------------------------
    # 2. Executive_Dashboard Sheet
    # -------------------------------------------------------------------------
    ws_dash.views.sheetView[0].showGridLines = False
    _style_banner(
        ws_dash,
        max_col=9,
        title="RETAIL SALES & PROFIT ANALYSIS — EXECUTIVE DASHBOARD",
        subtitle="Source: Sample Superstore (2015–2018) | Dynamic Excel Formulas Linked to Clean_Data (9,993 Line Items)",
    )

    ws_dash.cell(row=4, column=1, value="KEY PERFORMANCE INDICATORS").font = SECTION_FONT

    kpi_cards = [
        (1, "Total Sales", f"=SUM({rng('sales')})", FMT_CURRENCY_INT),
        (3, "Total Profit", f"=SUM({rng('profit')})", FMT_CURRENCY_INT),
        (5, "Profit Margin %", "=C6/A6", FMT_PCT),
        (7, "Total Line Items", f"=COUNTA({rng('row_id')})", FMT_INT),
        (9, "Total Units Sold", f"=SUM({rng('quantity')})", FMT_INT),
    ]
    for col, label, formula, num_fmt in kpi_cards:
        lbl_cell = ws_dash.cell(row=5, column=col, value=label)
        val_cell = ws_dash.cell(row=6, column=col, value=formula)
        lbl_cell.font = KPI_LABEL_FONT
        lbl_cell.fill = CARD_BG_FILL
        lbl_cell.border = CARD_BORDER
        lbl_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        val_cell.font = KPI_VAL_FONT
        val_cell.fill = CARD_BG_FILL
        val_cell.border = CARD_BORDER
        val_cell.number_format = num_fmt
        val_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)

    kpi_cards_row2 = [
        (1, "Avg Discount %", f"=AVERAGE({rng('discount')})", FMT_PCT),
        (3, "Avg Ship Days", f"=AVERAGE({rng('ship_days')})", FMT_DEC),
        (5, "Loss-Making Lines", f'=COUNTIF({rng("profit")}, "<0")', FMT_INT),
        (7, "Loss Line Rate %", "=E9/G6", FMT_PCT),
        (9, "Returned Line Items", f"=SUM({rng('is_returned')})", FMT_INT),
    ]
    for col, label, formula, num_fmt in kpi_cards_row2:
        lbl_cell = ws_dash.cell(row=8, column=col, value=label)
        val_cell = ws_dash.cell(row=9, column=col, value=formula)
        lbl_cell.font = KPI_LABEL_FONT
        lbl_cell.fill = CARD_BG_FILL
        lbl_cell.border = CARD_BORDER
        lbl_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        val_cell.font = KPI_VAL_FONT
        val_cell.fill = CARD_BG_FILL
        val_cell.border = CARD_BORDER
        val_cell.number_format = num_fmt
        val_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws_dash.row_dimensions[6].height = 24
    ws_dash.row_dimensions[9].height = 24

    # Yearly Performance Table (Rows 12-17)
    ws_dash.cell(row=11, column=1, value="YEARLY PERFORMANCE & YOY GROWTH").font = SECTION_FONT
    _style_table_header(
        ws_dash,
        12,
        ["Year", "Line Items", "Units Sold", "Total Sales", "Total Profit", "Margin %", "Avg Discount %", "YoY Sales %", "YoY Profit %"],
    )
    years = sorted(df["order_year"].unique().tolist())
    for idx, yr in enumerate(years):
        r = 13 + idx
        ws_dash.cell(row=r, column=1, value=int(yr))
        ws_dash.cell(row=r, column=2, value=f"=COUNTIF({rng('order_year')}, A{r})")
        ws_dash.cell(row=r, column=3, value=f"=SUMIF({rng('order_year')}, A{r}, {rng('quantity')})")
        ws_dash.cell(row=r, column=4, value=f"=SUMIF({rng('order_year')}, A{r}, {rng('sales')})")
        ws_dash.cell(row=r, column=5, value=f"=SUMIF({rng('order_year')}, A{r}, {rng('profit')})")
        ws_dash.cell(row=r, column=6, value=f"=E{r}/D{r}")
        ws_dash.cell(row=r, column=7, value=f"=AVERAGEIF({rng('order_year')}, A{r}, {rng('discount')})")
        ws_dash.cell(row=r, column=8, value=0 if idx == 0 else f"=(D{r}-D{r-1})/D{r-1}")
        ws_dash.cell(row=r, column=9, value=0 if idx == 0 else f"=(E{r}-E{r-1})/E{r-1}")
        _apply_row_style(
            ws_dash,
            r,
            1,
            9,
            {2: FMT_INT, 3: FMT_INT, 4: FMT_CURRENCY_INT, 5: FMT_CURRENCY_INT, 6: FMT_PCT, 7: FMT_PCT, 8: FMT_PCT, 9: FMT_PCT},
        )
    yr_total_row = 13 + len(years)
    ws_dash.cell(row=yr_total_row, column=1, value="Total")
    ws_dash.cell(row=yr_total_row, column=2, value=f"=SUM(B13:B{yr_total_row-1})")
    ws_dash.cell(row=yr_total_row, column=3, value=f"=SUM(C13:C{yr_total_row-1})")
    ws_dash.cell(row=yr_total_row, column=4, value=f"=SUM(D13:D{yr_total_row-1})")
    ws_dash.cell(row=yr_total_row, column=5, value=f"=SUM(E13:E{yr_total_row-1})")
    ws_dash.cell(row=yr_total_row, column=6, value=f"=E{yr_total_row}/D{yr_total_row}")
    ws_dash.cell(row=yr_total_row, column=7, value=f"=AVERAGE({rng('discount')})")
    ws_dash.cell(row=yr_total_row, column=8, value="")
    ws_dash.cell(row=yr_total_row, column=9, value="")
    _apply_row_style(
        ws_dash,
        yr_total_row,
        1,
        9,
        {2: FMT_INT, 3: FMT_INT, 4: FMT_CURRENCY_INT, 5: FMT_CURRENCY_INT, 6: FMT_PCT, 7: FMT_PCT},
        bold=True,
    )

    # Category Summary Table (Rows 20-24)
    ws_dash.cell(row=19, column=1, value="CATEGORY PROFITABILITY BREAKDOWN").font = SECTION_FONT
    _style_table_header(
        ws_dash,
        20,
        ["Category", "Line Items", "Units Sold", "Total Sales", "Total Profit", "Margin %", "Sales Share %", "Profit Share %", "Avg Discount %"],
    )
    categories = ["Technology", "Office Supplies", "Furniture"]
    for idx, cat in enumerate(categories):
        r = 21 + idx
        ws_dash.cell(row=r, column=1, value=cat)
        ws_dash.cell(row=r, column=2, value=f"=COUNTIF({rng('category')}, A{r})")
        ws_dash.cell(row=r, column=3, value=f"=SUMIF({rng('category')}, A{r}, {rng('quantity')})")
        ws_dash.cell(row=r, column=4, value=f"=SUMIF({rng('category')}, A{r}, {rng('sales')})")
        ws_dash.cell(row=r, column=5, value=f"=SUMIF({rng('category')}, A{r}, {rng('profit')})")
        ws_dash.cell(row=r, column=6, value=f"=E{r}/D{r}")
        ws_dash.cell(row=r, column=7, value=f"=D{r}/$D$24")
        ws_dash.cell(row=r, column=8, value=f"=E{r}/$E$24")
        ws_dash.cell(row=r, column=9, value=f"=AVERAGEIF({rng('category')}, A{r}, {rng('discount')})")
        _apply_row_style(
            ws_dash,
            r,
            1,
            9,
            {2: FMT_INT, 3: FMT_INT, 4: FMT_CURRENCY_INT, 5: FMT_CURRENCY_INT, 6: FMT_PCT, 7: FMT_PCT, 8: FMT_PCT, 9: FMT_PCT},
        )
    ws_dash.cell(row=24, column=1, value="Total")
    ws_dash.cell(row=24, column=2, value="=SUM(B21:B23)")
    ws_dash.cell(row=24, column=3, value="=SUM(C21:C23)")
    ws_dash.cell(row=24, column=4, value="=SUM(D21:D23)")
    ws_dash.cell(row=24, column=5, value="=SUM(E21:E23)")
    ws_dash.cell(row=24, column=6, value="=E24/D24")
    ws_dash.cell(row=24, column=7, value="=SUM(G21:G23)")
    ws_dash.cell(row=24, column=8, value="=SUM(H21:H23)")
    ws_dash.cell(row=24, column=9, value=f"=AVERAGE({rng('discount')})")
    _apply_row_style(
        ws_dash,
        24,
        1,
        9,
        {2: FMT_INT, 3: FMT_INT, 4: FMT_CURRENCY_INT, 5: FMT_CURRENCY_INT, 6: FMT_PCT, 7: FMT_PCT, 8: FMT_PCT, 9: FMT_PCT},
        bold=True,
    )

    # Regional Scorecard Table (Rows 27-32)
    ws_dash.cell(row=26, column=1, value="REGIONAL & MANAGER SCORECARD").font = SECTION_FONT
    _style_table_header(
        ws_dash,
        27,
        ["Region", "Regional Manager", "Line Items", "Total Sales", "Total Profit", "Margin %", "Avg Discount %", "Returned Lines", "Return Line %"],
    )
    reg_mgrs = (
        df[["region", "regional_manager"]]
        .drop_duplicates()
        .sort_values("region")
        .values.tolist()
    )
    # Order West, East, South, Central cleanly by profit/custom order
    order_map = {"West": 0, "East": 1, "South": 2, "Central": 3}
    reg_mgrs.sort(key=lambda x: order_map.get(x[0], 99))
    for idx, (reg, mgr) in enumerate(reg_mgrs):
        r = 28 + idx
        ws_dash.cell(row=r, column=1, value=reg)
        ws_dash.cell(row=r, column=2, value=mgr)
        ws_dash.cell(row=r, column=3, value=f"=COUNTIF({rng('region')}, A{r})")
        ws_dash.cell(row=r, column=4, value=f"=SUMIF({rng('region')}, A{r}, {rng('sales')})")
        ws_dash.cell(row=r, column=5, value=f"=SUMIF({rng('region')}, A{r}, {rng('profit')})")
        ws_dash.cell(row=r, column=6, value=f"=E{r}/D{r}")
        ws_dash.cell(row=r, column=7, value=f"=AVERAGEIF({rng('region')}, A{r}, {rng('discount')})")
        ws_dash.cell(row=r, column=8, value=f"=SUMIFS({rng('is_returned')}, {rng('region')}, A{r})")
        ws_dash.cell(row=r, column=9, value=f"=H{r}/C{r}")
        _apply_row_style(
            ws_dash,
            r,
            1,
            9,
            {3: FMT_INT, 4: FMT_CURRENCY_INT, 5: FMT_CURRENCY_INT, 6: FMT_PCT, 7: FMT_PCT, 8: FMT_INT, 9: FMT_PCT},
        )
    ws_dash.cell(row=32, column=1, value="Total")
    ws_dash.cell(row=32, column=2, value="-")
    ws_dash.cell(row=32, column=3, value="=SUM(C28:C31)")
    ws_dash.cell(row=32, column=4, value="=SUM(D28:D31)")
    ws_dash.cell(row=32, column=5, value="=SUM(E28:E31)")
    ws_dash.cell(row=32, column=6, value="=E32/D32")
    ws_dash.cell(row=32, column=7, value=f"=AVERAGE({rng('discount')})")
    ws_dash.cell(row=32, column=8, value="=SUM(H28:H31)")
    ws_dash.cell(row=32, column=9, value="=H32/C32")
    _apply_row_style(
        ws_dash,
        32,
        1,
        9,
        {3: FMT_INT, 4: FMT_CURRENCY_INT, 5: FMT_CURRENCY_INT, 6: FMT_PCT, 7: FMT_PCT, 8: FMT_INT, 9: FMT_PCT},
        bold=True,
    )

    # Native Charts on Executive_Dashboard (Columns K+)
    yr_chart = LineChart()
    yr_chart.title = "Yearly Sales & Profit Trend (2015–2018)"
    yr_chart.style = 10
    yr_chart.y_axis.title = "USD ($)"
    yr_chart.width = 16
    yr_chart.height = 9
    data_ref = Reference(ws_dash, min_col=4, max_col=5, min_row=12, max_row=16)
    cats_ref = Reference(ws_dash, min_col=1, min_row=13, max_row=16)
    yr_chart.add_data(data_ref, titles_from_data=True)
    yr_chart.set_categories(cats_ref)
    ws_dash.add_chart(yr_chart, "K4")

    cat_chart = BarChart()
    cat_chart.type = "col"
    cat_chart.title = "Sales vs. Profit by Category"
    cat_chart.style = 10
    cat_chart.y_axis.title = "USD ($)"
    cat_chart.width = 16
    cat_chart.height = 9
    cat_data = Reference(ws_dash, min_col=4, max_col=5, min_row=20, max_row=23)
    cat_cats = Reference(ws_dash, min_col=1, min_row=21, max_row=23)
    cat_chart.add_data(cat_data, titles_from_data=True)
    cat_chart.set_categories(cat_cats)
    ws_dash.add_chart(cat_chart, "K20")

    # -------------------------------------------------------------------------
    # 3. SubCategory_Analysis Sheet
    # -------------------------------------------------------------------------
    ws_sub.views.sheetView[0].showGridLines = False
    _style_banner(
        ws_sub,
        max_col=8,
        title="SUB-CATEGORY PROFITABILITY & LOSS DIAGNOSTICS",
        subtitle="Sorted by Total Profit Descending | Negative Profit & Margins Highlighted Automatically",
    )
    _style_table_header(
        ws_sub,
        4,
        ["Category", "Sub-Category", "Line Items", "Units Sold", "Total Sales", "Total Profit", "Margin %", "Avg Discount %"],
    )
    sub_order = (
        df.groupby(["category", "sub_category"], as_index=False)["profit"]
        .sum()
        .sort_values("profit", ascending=False)
    )
    for idx, rec in enumerate(sub_order.itertuples(index=False)):
        r = 5 + idx
        ws_sub.cell(row=r, column=1, value=rec.category)
        ws_sub.cell(row=r, column=2, value=rec.sub_category)
        ws_sub.cell(row=r, column=3, value=f"=COUNTIF({rng('sub_category')}, B{r})")
        ws_sub.cell(row=r, column=4, value=f"=SUMIF({rng('sub_category')}, B{r}, {rng('quantity')})")
        ws_sub.cell(row=r, column=5, value=f"=SUMIF({rng('sub_category')}, B{r}, {rng('sales')})")
        ws_sub.cell(row=r, column=6, value=f"=SUMIF({rng('sub_category')}, B{r}, {rng('profit')})")
        ws_sub.cell(row=r, column=7, value=f"=F{r}/E{r}")
        ws_sub.cell(row=r, column=8, value=f"=AVERAGEIF({rng('sub_category')}, B{r}, {rng('discount')})")
        _apply_row_style(
            ws_sub,
            r,
            1,
            8,
            {3: FMT_INT, 4: FMT_INT, 5: FMT_CURRENCY_INT, 6: FMT_CURRENCY_INT, 7: FMT_PCT, 8: FMT_PCT},
        )
    sub_end = 5 + len(sub_order) - 1
    ws_sub.conditional_formatting.add(
        f"F5:F{sub_end}", CellIsRule(operator="lessThan", formula=["0"], fill=RED_FILL)
    )
    ws_sub.conditional_formatting.add(
        f"F5:F{sub_end}", CellIsRule(operator="greaterThan", formula=["25000"], fill=GREEN_FILL)
    )

    sub_chart = BarChart()
    sub_chart.type = "bar"
    sub_chart.title = "Total Profit by Sub-Category ($)"
    sub_chart.style = 10
    sub_chart.width = 16
    sub_chart.height = 12
    sub_chart.legend = None
    sub_chart.add_data(Reference(ws_sub, min_col=6, min_row=4, max_row=sub_end), titles_from_data=True)
    sub_chart.set_categories(Reference(ws_sub, min_col=2, min_row=5, max_row=sub_end))
    ws_sub.add_chart(sub_chart, "J4")

    # -------------------------------------------------------------------------
    # 4. Discount_&_Returns Sheet
    # -------------------------------------------------------------------------
    ws_disc.views.sheetView[0].showGridLines = False
    _style_banner(
        ws_disc,
        max_col=8,
        title="DISCOUNT PROFIT CLIFF & SHIPPING MODE ANALYSIS",
        subtitle="Quantifying Margin Erosion Above 30% Discount & Fulfillment Economics",
    )
    ws_disc.cell(row=4, column=1, value="DISCOUNT BAND PROFITABILITY IMPACT").font = SECTION_FONT
    _style_table_header(
        ws_disc,
        5,
        ["Discount Band", "Line Items", "Avg Discount %", "Total Sales", "Total Profit", "Margin %", "Loss-Making Lines", "Loss Line Rate %"],
    )
    bands = ["No Discount (0%)", "Low (1%-15%)", "Moderate (16%-30%)", "High (>30%)"]
    for idx, b in enumerate(bands):
        r = 6 + idx
        ws_disc.cell(row=r, column=1, value=b)
        ws_disc.cell(row=r, column=2, value=f"=COUNTIF({rng('discount_band')}, A{r})")
        ws_disc.cell(row=r, column=3, value=f"=AVERAGEIF({rng('discount_band')}, A{r}, {rng('discount')})")
        ws_disc.cell(row=r, column=4, value=f"=SUMIF({rng('discount_band')}, A{r}, {rng('sales')})")
        ws_disc.cell(row=r, column=5, value=f"=SUMIF({rng('discount_band')}, A{r}, {rng('profit')})")
        ws_disc.cell(row=r, column=6, value=f"=E{r}/D{r}")
        ws_disc.cell(row=r, column=7, value=f'=COUNTIFS({rng("discount_band")}, A{r}, {rng("profit")}, "<0")')
        ws_disc.cell(row=r, column=8, value=f"=G{r}/B{r}")
        _apply_row_style(
            ws_disc,
            r,
            1,
            8,
            {2: FMT_INT, 3: FMT_PCT, 4: FMT_CURRENCY_INT, 5: FMT_CURRENCY_INT, 6: FMT_PCT, 7: FMT_INT, 8: FMT_PCT},
        )
    ws_disc.conditional_formatting.add(
        "E6:E9", CellIsRule(operator="lessThan", formula=["0"], fill=RED_FILL)
    )

    ws_disc.cell(row=12, column=1, value="SHIPPING MODE ECONOMICS").font = SECTION_FONT
    _style_table_header(
        ws_disc,
        13,
        ["Ship Mode", "Line Items", "Avg Ship Days", "Total Sales", "Total Profit", "Margin %", "Returned Lines", "Return Line %"],
    )
    ship_modes = ["Standard Class", "Second Class", "First Class", "Same Day"]
    for idx, sm in enumerate(ship_modes):
        r = 14 + idx
        ws_disc.cell(row=r, column=1, value=sm)
        ws_disc.cell(row=r, column=2, value=f"=COUNTIF({rng('ship_mode')}, A{r})")
        ws_disc.cell(row=r, column=3, value=f"=AVERAGEIF({rng('ship_mode')}, A{r}, {rng('ship_days')})")
        ws_disc.cell(row=r, column=4, value=f"=SUMIF({rng('ship_mode')}, A{r}, {rng('sales')})")
        ws_disc.cell(row=r, column=5, value=f"=SUMIF({rng('ship_mode')}, A{r}, {rng('profit')})")
        ws_disc.cell(row=r, column=6, value=f"=E{r}/D{r}")
        ws_disc.cell(row=r, column=7, value=f"=SUMIFS({rng('is_returned')}, {rng('ship_mode')}, A{r})")
        ws_disc.cell(row=r, column=8, value=f"=G{r}/B{r}")
        _apply_row_style(
            ws_disc,
            r,
            1,
            8,
            {2: FMT_INT, 3: FMT_DEC, 4: FMT_CURRENCY_INT, 5: FMT_CURRENCY_INT, 6: FMT_PCT, 7: FMT_INT, 8: FMT_PCT},
        )

    disc_chart = BarChart()
    disc_chart.type = "col"
    disc_chart.title = "Total Profit by Discount Band ($)"
    disc_chart.style = 10
    disc_chart.width = 15
    disc_chart.height = 9
    disc_chart.legend = None
    disc_chart.add_data(Reference(ws_disc, min_col=5, min_row=5, max_row=9), titles_from_data=True)
    disc_chart.set_categories(Reference(ws_disc, min_col=1, min_row=6, max_row=9))
    ws_disc.add_chart(disc_chart, "J4")

    # -------------------------------------------------------------------------
    # 5. State_Performance Sheet
    # -------------------------------------------------------------------------
    ws_state.views.sheetView[0].showGridLines = False
    _style_banner(
        ws_state,
        max_col=7,
        title="STATE-LEVEL SALES & PROFITABILITY RANKING",
        subtitle="All 49 US States / Districts Ranked by Profit Descending",
    )
    _style_table_header(
        ws_state,
        4,
        ["State", "Region", "Line Items", "Total Sales", "Total Profit", "Margin %", "Avg Discount %"],
    )
    state_order = (
        df.groupby(["state", "region"], as_index=False)["profit"]
        .sum()
        .sort_values("profit", ascending=False)
    )
    for idx, rec in enumerate(state_order.itertuples(index=False)):
        r = 5 + idx
        ws_state.cell(row=r, column=1, value=rec.state)
        ws_state.cell(row=r, column=2, value=rec.region)
        ws_state.cell(row=r, column=3, value=f"=COUNTIF({rng('state')}, A{r})")
        ws_state.cell(row=r, column=4, value=f"=SUMIF({rng('state')}, A{r}, {rng('sales')})")
        ws_state.cell(row=r, column=5, value=f"=SUMIF({rng('state')}, A{r}, {rng('profit')})")
        ws_state.cell(row=r, column=6, value=f"=E{r}/D{r}")
        ws_state.cell(row=r, column=7, value=f"=AVERAGEIF({rng('state')}, A{r}, {rng('discount')})")
        _apply_row_style(
            ws_state,
            r,
            1,
            7,
            {3: FMT_INT, 4: FMT_CURRENCY_INT, 5: FMT_CURRENCY_INT, 6: FMT_PCT, 7: FMT_PCT},
        )
    st_end = 5 + len(state_order) - 1
    ws_state.conditional_formatting.add(
        f"E5:E{st_end}", CellIsRule(operator="lessThan", formula=["0"], fill=RED_FILL)
    )
    ws_state.conditional_formatting.add(
        f"E5:E{st_end}", CellIsRule(operator="greaterThan", formula=["15000"], fill=GREEN_FILL)
    )

    for sheet in (ws_dash, ws_sub, ws_disc, ws_state, ws_data):
        _auto_fit_columns(sheet)

    # Fine-tune KPI card column spacing on Dashboard
    for col_ltr in ("A", "C", "E", "G", "I"):
        ws_dash.column_dimensions[col_ltr].width = max(ws_dash.column_dimensions[col_ltr].width or 14, 18)

    wb.save(EXCEL_PATH)
    return EXCEL_PATH


if __name__ == "__main__":
    out_path = build_excel_workbook()
    print(f"Saved Excel workbook: {out_path}")
