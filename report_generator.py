"""
report_generator.py
===================
KYC Report Generation Module
Exports verification results as Excel (.xlsx) with formatted sheets.

Author: KYC System
Version: 1.0.0
"""

import io
import pandas as pd
from datetime import datetime
import openpyxl
from openpyxl.styles import (
    PatternFill, Font, Alignment, Border, Side
)
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, PieChart, Reference
from openpyxl.chart.label import DataLabel


# ─────────────────────────────────────────────
#  COLOR PALETTE
# ─────────────────────────────────────────────

COLORS = {
    "header_bg":    "0D1117",    # Near-black
    "header_fg":    "F0F6FC",    # Off-white
    "high_risk":    "FF4444",    # Red
    "medium_risk":  "FF8C00",    # Orange
    "low_risk":     "00C851",    # Green
    "valid":        "00C851",
    "invalid":      "FF4444",
    "row_alt":      "F6F8FA",    # Light grey
    "accent":       "0969DA",    # Blue
    "suspicious":   "9B59B6",    # Purple
}


def _header_fill(hex_color: str) -> PatternFill:
    return PatternFill("solid", fgColor=hex_color)


def _border() -> Border:
    thin = Side(style="thin", color="D0D7DE")
    return Border(left=thin, right=thin, top=thin, bottom=thin)


def _auto_width(ws, min_width=10, max_width=50):
    """Auto-fit column widths based on cell content."""
    for col in ws.columns:
        max_len = max_width
        col_letter = get_column_letter(col[0].column)
        lengths = [len(str(cell.value or "")) for cell in col]
        best = max(lengths) + 2 if lengths else min_width
        ws.column_dimensions[col_letter].width = min(max(best, min_width), max_width)


# ─────────────────────────────────────────────
#  SHEET 1 – SUMMARY
# ─────────────────────────────────────────────

def _write_summary_sheet(wb: openpyxl.Workbook, stats: dict):
    ws = wb.create_sheet("Summary", 0)
    ws.sheet_view.showGridLines = False

    # Title
    ws.merge_cells("A1:D1")
    title_cell = ws["A1"]
    title_cell.value = "KYC VERIFICATION REPORT"
    title_cell.font = Font(name="Calibri", bold=True, size=18, color=COLORS["header_fg"])
    title_cell.fill = _header_fill(COLORS["header_bg"])
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 35

    # Timestamp
    ws.merge_cells("A2:D2")
    ts = ws["A2"]
    ts.value = f"Generated: {datetime.now().strftime('%d %b %Y, %H:%M:%S')}  |  Analyst: KYC System"
    ts.font = Font(name="Calibri", size=10, italic=True, color="6E7781")
    ts.alignment = Alignment(horizontal="center")

    ws.append([])  # Blank row

    headers = ["Metric", "Value", "Status", "Note"]
    ws.append(headers)
    for col_idx, h in enumerate(headers, 1):
        cell = ws.cell(row=4, column=col_idx)
        cell.font = Font(bold=True, color=COLORS["header_fg"], name="Calibri")
        cell.fill = _header_fill("1F6FEB")
        cell.alignment = Alignment(horizontal="center")
        cell.border = _border()

    rows = [
        ("Total Customers",       stats["total_customers"],    "ℹ️",  "Full dataset loaded"),
        ("Verified Customers",    stats["verified_customers"], "✅",  "All fields valid"),
        ("Invalid Records",       stats["invalid_records"],    "❌",  "One or more field errors"),
        ("High Risk",             stats["high_risk"],          "🔴",  "Score ≥ 60"),
        ("Medium Risk",           stats["medium_risk"],        "🟠",  "Score 30–59"),
        ("Low Risk",              stats["low_risk"],           "🟢",  "Score 0–29"),
        ("Suspicious Activity",   stats["suspicious_count"],   "⚠️",  "Multiple red flags"),
        ("Avg Risk Score",        stats["avg_risk_score"],     "📊",  "Out of 100"),
        ("Verification Rate",     f"{stats['verification_rate']}%", "📈", "% fully valid records"),
    ]

    for r_idx, (metric, value, status, note) in enumerate(rows, 5):
        ws.cell(r_idx, 1, metric).font = Font(bold=True, name="Calibri")
        ws.cell(r_idx, 2, value).alignment = Alignment(horizontal="center")
        ws.cell(r_idx, 3, status).alignment = Alignment(horizontal="center")
        ws.cell(r_idx, 4, note).font = Font(italic=True, color="6E7781", name="Calibri")

        fill_color = COLORS["row_alt"] if r_idx % 2 == 0 else "FFFFFF"
        for c in range(1, 5):
            cell = ws.cell(r_idx, c)
            cell.fill = _header_fill(fill_color)
            cell.border = _border()

    _auto_width(ws)
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 18


# ─────────────────────────────────────────────
#  SHEET 2 – CUSTOMER DETAILS
# ─────────────────────────────────────────────

def _write_customer_sheet(wb: openpyxl.Workbook, df: pd.DataFrame,
                           validation_results: list, risk_df: pd.DataFrame):
    ws = wb.create_sheet("Customer Details")
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A2"

    # Merge risk info
    combined = df.copy()
    combined["risk_tier"]   = risk_df["risk_tier"].values
    combined["risk_score"]  = risk_df["risk_score"].values
    combined["flags"]       = risk_df["flags"].apply(lambda f: " | ".join(f) if f else "None").values
    combined["is_valid"]    = [v.get("is_valid", False) for v in validation_results]
    combined["errors"]      = ["; ".join(v.get("errors", {}).values()) for v in validation_results]

    cols = ["customer_id","full_name","dob","pan_number","aadhaar_number",
            "email","mobile","annual_income","transaction_amount",
            "is_valid","errors","risk_tier","risk_score","flags"]

    display = combined[[c for c in cols if c in combined.columns]]
    headers = [c.replace("_", " ").title() for c in display.columns]

    # Header row
    ws.append(headers)
    for col_idx, _ in enumerate(headers, 1):
        cell = ws.cell(1, col_idx)
        cell.font = Font(bold=True, color=COLORS["header_fg"], name="Calibri", size=10)
        cell.fill = _header_fill(COLORS["header_bg"])
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = _border()
    ws.row_dimensions[1].height = 28

    # Data rows
    risk_color_map = {
        "High Risk":   COLORS["high_risk"],
        "Medium Risk": COLORS["medium_risk"],
        "Low Risk":    COLORS["low_risk"],
    }

    for r_idx, row_data in enumerate(display.itertuples(index=False), 2):
        row_list = list(row_data)
        ws.append(row_list)
        alt_fill = _header_fill(COLORS["row_alt"] if r_idx % 2 == 0 else "FFFFFF")

        for c_idx, _ in enumerate(row_list, 1):
            cell = ws.cell(r_idx, c_idx)
            cell.font = Font(name="Calibri", size=9)
            cell.fill = alt_fill
            cell.border = _border()
            cell.alignment = Alignment(vertical="center")

        # Color-code risk tier column
        try:
            risk_col_idx = list(display.columns).index("risk_tier") + 1
            risk_val = ws.cell(r_idx, risk_col_idx).value
            if risk_val in risk_color_map:
                ws.cell(r_idx, risk_col_idx).fill = _header_fill(risk_color_map[risk_val])
                ws.cell(r_idx, risk_col_idx).font = Font(bold=True, color="FFFFFF", name="Calibri", size=9)
        except ValueError:
            pass

        # Color-code is_valid column
        try:
            valid_col_idx = list(display.columns).index("is_valid") + 1
            is_valid = ws.cell(r_idx, valid_col_idx).value
            ws.cell(r_idx, valid_col_idx).value = "✅ YES" if is_valid else "❌ NO"
            ws.cell(r_idx, valid_col_idx).fill = _header_fill(
                COLORS["valid"] if is_valid else COLORS["invalid"]
            )
            ws.cell(r_idx, valid_col_idx).font = Font(bold=True, color="FFFFFF", name="Calibri", size=9)
        except ValueError:
            pass

    _auto_width(ws)


# ─────────────────────────────────────────────
#  SHEET 3 – HIGH RISK ALERTS
# ─────────────────────────────────────────────

def _write_alerts_sheet(wb: openpyxl.Workbook, df: pd.DataFrame,
                         validation_results: list, risk_df: pd.DataFrame):
    ws = wb.create_sheet("High Risk Alerts")
    ws.sheet_view.showGridLines = False

    # Filter high risk & suspicious
    mask = (risk_df["risk_tier"] == "High Risk") | (risk_df["is_suspicious"])
    hr_risk = risk_df[mask].copy()
    hr_df   = df[mask].copy()

    ws.merge_cells("A1:F1")
    title = ws["A1"]
    title.value = f"⚠️  HIGH RISK ALERTS  –  {len(hr_risk)} Customers Flagged"
    title.font = Font(bold=True, size=14, color="FFFFFF", name="Calibri")
    title.fill = _header_fill(COLORS["high_risk"])
    title.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 30

    headers = ["Customer ID", "Full Name", "Risk Score", "Risk Tier", "Flag Count", "Flags Raised"]
    ws.append(headers)
    for c_idx, h in enumerate(headers, 1):
        cell = ws.cell(2, c_idx)
        cell.font = Font(bold=True, color="FFFFFF", name="Calibri")
        cell.fill = _header_fill("3D1C02")
        cell.alignment = Alignment(horizontal="center")
        cell.border = _border()

    for r_offset, (_, risk_row) in enumerate(hr_risk.iterrows(), 3):
        cid = risk_row["customer_id"]
        name_match = hr_df[hr_df["customer_id"] == cid]["full_name"]
        name = name_match.values[0] if not name_match.empty else "N/A"
        flags_str = " | ".join(risk_row["flags"]) if risk_row["flags"] else "None"

        ws.cell(r_offset, 1, cid)
        ws.cell(r_offset, 2, name)
        ws.cell(r_offset, 3, risk_row["risk_score"])
        ws.cell(r_offset, 4, risk_row["risk_tier"])
        ws.cell(r_offset, 5, risk_row["flag_count"])
        ws.cell(r_offset, 6, flags_str)

        for c in range(1, 7):
            cell = ws.cell(r_offset, c)
            cell.fill = _header_fill("FFF5F5")
            cell.border = _border()
            cell.font = Font(name="Calibri", size=9)

        ws.cell(r_offset, 3).font = Font(bold=True, color=COLORS["high_risk"], name="Calibri", size=9)

    _auto_width(ws)
    ws.column_dimensions["F"].width = 60


# ─────────────────────────────────────────────
#  MAIN EXPORT FUNCTION
# ─────────────────────────────────────────────

def generate_excel_report(df: pd.DataFrame, validation_results: list,
                           risk_df: pd.DataFrame, stats: dict) -> bytes:
    """
    Generate a fully formatted Excel workbook with:
      - Sheet 1: Summary dashboard
      - Sheet 2: Full customer details
      - Sheet 3: High risk alerts
    Returns bytes for Streamlit download.
    """
    wb = openpyxl.Workbook()
    # Remove default sheet
    if "Sheet" in wb.sheetnames:
        del wb["Sheet"]

    _write_summary_sheet(wb, stats)
    _write_customer_sheet(wb, df, validation_results, risk_df)
    _write_alerts_sheet(wb, df, validation_results, risk_df)

    # Set active sheet to Summary
    wb.active = wb["Summary"]

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()
