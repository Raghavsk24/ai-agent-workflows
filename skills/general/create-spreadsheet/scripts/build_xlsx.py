"""Build a formatted .xlsx from a JSON spec. Requires: pip install openpyxl

Usage: python build_xlsx.py spec.json output.xlsx
Spec format: see SKILL.md ("Spec format").
"""
import json
import sys
from datetime import date

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

HEADER_FILL = PatternFill("solid", fgColor="F9CB9C")  # Google Sheets "light orange 2"
BORDER = Border(*(Side(style="thin"),) * 4)
# Pastel fills for dropdown categories; the 7th (orange) is skipped so none matches the header.
PALETTE = ["D9EAD3", "CFE2F3", "FFF2CC", "EAD1DC", "D9D2E9", "D0E0E3", "F4CCCC", "C9DAF8"]
FORMATS = {"currency": "$#,##0.00", "percent": "0.0%", "date": "yyyy-mm-dd", "number": "#,##0.##"}
MIN_W, MAX_W = 10, 60  # narrower than 10 looks cramped; wider than 60 is unreadable on screen
LAST_ROW = 1000  # summary formulas cover rows 2..1000 so rows added later are counted
FUNCS = {"sum": "SUM", "average": "AVERAGE", "count": "COUNTA", "min": "MIN", "max": "MAX"}


def cell_value(col, v):
    if col.get("type") == "date" and isinstance(v, str) and v:
        return date.fromisoformat(v)
    return v


def style_table(ws, top, left, height, width):
    for r in range(top, top + height):
        for c in range(left, left + width):
            ws.cell(r, c).border = BORDER


def style_header(ws, row, left, labels):
    for i, label in enumerate(labels):
        c = ws.cell(row, left + i, label)
        c.font = Font(bold=True)
        c.fill = HEADER_FILL
        c.alignment = Alignment(wrap_text=True, vertical="center")


def build_sheet(wb, spec, first):
    ws = wb.active if first else wb.create_sheet()
    ws.title = spec["name"]
    cols, rows = spec["columns"], spec.get("rows", [])
    last = len(rows) + 1 + spec.get("extra_rows", 20)  # extra blank styled rows to fill in
    col_idx = {c["header"]: i + 1 for i, c in enumerate(cols)}
    style_header(ws, 1, 1, [c["header"] for c in cols])
    for r, row in enumerate(rows, 2):
        for i, v in enumerate(row):
            ws.cell(r, i + 1, cell_value(cols[i], v))

    for i, col in enumerate(cols, 1):
        letter = L(i)
        lengths = [len(col["header"])] + [len(str(r[i - 1])) for r in rows if i - 1 < len(r) and r[i - 1] is not None]
        ws.column_dimensions[letter].width = col.get("width") or max(MIN_W, min(MAX_W, max(lengths) + 2))
        clip = col.get("clip", False)  # clip is for URLs; everything else wraps
        fmt = FORMATS.get(col.get("type"))
        for r in range(2, last + 1):
            c = ws.cell(r, i)
            c.alignment = Alignment(wrap_text=not clip, vertical="top")
            if fmt:
                c.number_format = fmt
        options = col.get("options")
        if options:
            dv = DataValidation(type="list", formula1='"' + ",".join(options) + '"', allow_blank=True)
            ws.add_data_validation(dv)
            dv.add(f"{letter}2:{letter}{last}")
            for k, opt in enumerate(options):
                color = PALETTE[k % len(PALETTE)]
                fill = PatternFill(fill_type="solid", start_color=color, end_color=color)
                ws.conditional_formatting.add(
                    f"{letter}2:{letter}{last}", CellIsRule(operator="equal", formula=[f'"{opt}"'], fill=fill)
                )
    style_table(ws, 1, 1, last, len(cols))
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{L(len(cols))}{last}"

    left = len(cols) + 2  # leave one blank column between data and side tables
    top = 1
    summary = spec.get("summary", [])
    if summary:
        style_header(ws, top, left, ["Summary", "Value"])
        for k, s in enumerate(summary, 1):
            col = L(col_idx[s["column"]])
            ws.cell(top + k, left, s["label"])
            c = ws.cell(top + k, left + 1, f"={FUNCS[s['fn']]}({col}2:{col}{LAST_ROW})")
            c.number_format = FORMATS.get(cols[col_idx[s["column"]] - 1].get("type"), "General")
        style_table(ws, top, left, len(summary) + 1, 2)
        top += len(summary) + 3
        ws.column_dimensions[L(left)].width = max(MIN_W, max(len(s["label"]) for s in summary) + 2)
        ws.column_dimensions[L(left + 1)].width = 16

    chart = spec.get("chart")
    if chart:
        add_chart(ws, chart, cols, col_idx, last, left, top)


def add_chart(ws, chart, cols, col_idx, last, left, top):
    kind = chart["type"]
    if kind == "line":  # plots two data columns directly (e.g. date vs. weight)
        x, y = col_idx[chart["x"]], col_idx[chart["y"]]
        ch = LineChart()
        ch.add_data(Reference(ws, min_col=y, min_row=1, max_row=last), titles_from_data=True)
        ch.set_categories(Reference(ws, min_col=x, min_row=2, max_row=last))
    else:  # bar/pie: breakdown table of one dropdown column, summed over a value column (or counted)
        g = cols[col_idx[chart["group_by"]] - 1]
        gl = L(col_idx[chart["group_by"]])
        vl = L(col_idx[chart["value"]]) if chart.get("value") else None
        style_header(ws, top, left, [g["header"], chart.get("value", "Count")])
        for k, opt in enumerate(g["options"], 1):
            ws.cell(top + k, left, opt)
            rng = f"{gl}2:{gl}{LAST_ROW}"
            f = f"=SUMIF({rng},{L(left)}{top + k},{vl}2:{vl}{LAST_ROW})" if vl else f"=COUNTIF({rng},{L(left)}{top + k})"
            ws.cell(top + k, left + 1, f)
        n = len(g["options"])
        style_table(ws, top, left, n + 1, 2)
        ch = PieChart() if kind == "pie" else BarChart()
        ch.add_data(Reference(ws, min_col=left + 1, min_row=top, max_row=top + n), titles_from_data=True)
        ch.set_categories(Reference(ws, min_col=left, min_row=top + 1, max_row=top + n))
        top += n + 2
    ch.title = chart.get("title")
    ch.width, ch.height = 16, 8
    ws.add_chart(ch, f"{L(left)}{top}")


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    wb = Workbook()
    for i, sheet in enumerate(spec["sheets"]):
        build_sheet(wb, sheet, i == 0)
    wb.save(sys.argv[2])
    print(f"Saved {sys.argv[2]}")


if __name__ == "__main__":
    main()
