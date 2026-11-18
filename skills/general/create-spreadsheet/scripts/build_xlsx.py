"""Build a formatted .xlsx from a JSON spec. Requires: pip install openpyxl

Usage: python build_xlsx.py spec.json output.xlsx
Spec format: see SKILL.md ("Spec format").
"""
import json
import re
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
# Pastel fills for dropdown categories; none is orange, so none matches the header.
PALETTE = ["D9EAD3", "CFE2F3", "FFF2CC", "EAD1DC", "D9D2E9", "D0E0E3", "F4CCCC", "C9DAF8"]
# currency shows negatives (debts) in parentheses
FORMATS = {"currency": "$#,##0.00;($#,##0.00)", "percent": "0.0%", "date": "yyyy-mm-dd", "number": "General"}
MIN_W, MAX_W = 10, 60  # narrower than 10 looks cramped; wider than 60 is unreadable on screen
TYPED_MIN_W = 12  # dates ("2026-11-17") and currency ("$12,345.00") show #### below this
EMPTY_TEXT_W = 18  # with no data rows yet, text columns need room for what will be typed
LAST_ROW = 1000  # summary formulas cover rows 2..1000 so rows added later are counted
MAX_LIST_CHARS = 255  # Excel's limit for an inline dropdown list
FUNCS = {"sum": "SUM", "average": "AVERAGE", "count": "COUNTA", "min": "MIN", "max": "MAX"}


def cell_value(col, v):
    if col.get("type") == "date" and isinstance(v, str) and v:
        return date.fromisoformat(v)
    if col.get("type") == "percent" and isinstance(v, str) and v.strip().endswith("%"):
        return float(v.strip()[:-1]) / 100  # "50%" -> 0.5, which the percent format shows as 50.0%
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


def row_formula(col, col_idx, r):
    """'[Total]-[Paid]' -> '=IF($A2="","",C2-D2)'; blank rows stay blank."""
    def ref(m):
        if m[1] not in col_idx:
            sys.exit(f"Formula for '{col['header']}' uses unknown column [{m[1]}]. Columns: {list(col_idx)}")
        return f"{L(col_idx[m[1]])}{r}"
    expr = re.sub(r"\[([^\]]+)\]", ref, col["formula"].lstrip("="))
    return f'=IF($A{r}="","",{expr})'


def check_options(col):
    opts = list(col["options"])  # options is a list, or {value: hex color} to pick the colors
    bad = [o for o in opts if "," in o]
    if bad:
        sys.exit(f"Dropdown '{col['header']}': option {bad[0]!r} contains a comma; rename it (e.g. use '-').")
    if len(",".join(opts)) > MAX_LIST_CHARS:
        sys.exit(f"Dropdown '{col['header']}' has too many options for a dropdown; make it a free-text column.")


def build_sheet(wb, spec, first):
    ws = wb.active if first else wb.create_sheet()
    ws.title = spec["name"]
    cols, rows = spec["columns"], spec.get("rows", [])
    last = len(rows) + 1 + spec.get("extra_rows", 20)  # extra blank styled rows to fill in
    col_idx = {c["header"]: i + 1 for i, c in enumerate(cols)}
    data_cols = [i for i, c in enumerate(cols) if "formula" not in c]  # rows hold values for these only
    style_header(ws, 1, 1, [c["header"] for c in cols])
    lengths = {i: [len(cols[i]["header"])] for i in range(len(cols))}  # text length per column, for widths
    for r, row in enumerate(rows, 2):
        for i, v in zip(data_cols, row):
            ws.cell(r, i + 1, cell_value(cols[i], v))
            if v is not None:
                lengths[i].append(len(str(v)))

    for i, col in enumerate(cols, 1):
        letter = L(i)
        typed = col.get("type") in ("date", "currency", "percent") or "formula" in col
        has_data = len(lengths[i - 1]) > 1  # an all-empty column (e.g. Notes) still needs room to type
        floor = TYPED_MIN_W if typed else (MIN_W if has_data else EMPTY_TEXT_W)
        ws.column_dimensions[letter].width = col.get("width") or max(floor, min(MAX_W, max(lengths[i - 1]) + 2))
        clip = col.get("clip", False)  # clip is for URLs; everything else wraps
        fmt = col.get("format") or FORMATS.get(col.get("type"))
        for r in range(2, last + 1):
            c = ws.cell(r, i)
            c.alignment = Alignment(wrap_text=not clip, vertical="top")
            if fmt:
                c.number_format = fmt
            if "formula" in col:
                c.value = row_formula(col, col_idx, r)
        options = col.get("options")
        if options:
            check_options(col)
            dv = DataValidation(type="list", formula1='"' + ",".join(options) + '"', allow_blank=True)
            ws.add_data_validation(dv)
            dv.add(f"{letter}2:{letter}{LAST_ROW}")  # past the blank rows, so a growing log keeps its dropdown
            for k, opt in enumerate(options):
                color = options[opt] if isinstance(options, dict) else PALETTE[k % len(PALETTE)]
                fill = PatternFill(fill_type="solid", start_color=color, end_color=color)
                ws.conditional_formatting.add(
                    f"{letter}2:{letter}{LAST_ROW}", CellIsRule(operator="equal", formula=[f'"{opt}"'], fill=fill)
                )
    style_table(ws, 1, 1, last, len(cols))
    ws.freeze_panes = "A2"
    if not spec.get("summary") and not spec.get("chart"):
        # A filter hides whole rows, which would hide side tables sitting beside the data.
        ws.auto_filter.ref = f"A1:{L(len(cols))}{last}"

    left = len(cols) + 2  # leave one blank column between data and side tables
    top = 1
    summary = spec.get("summary", [])
    if summary:
        top = add_summary(ws, summary, cols, col_idx, left, top)
    chart = spec.get("chart")
    if chart:
        add_chart(ws, chart, cols, col_idx, len(rows) + 1, left, top)


def add_summary(ws, summary, cols, col_idx, left, top):
    style_header(ws, top, left, ["Summary", "Value"])
    addr = {s["label"]: f"{L(left + 1)}{top + k}" for k, s in enumerate(summary, 1)}
    for k, s in enumerate(summary, 1):
        ws.cell(top + k, left, s["label"])
        cell = ws.cell(top + k, left + 1)
        if "value" in s:  # a number the user gave (e.g. monthly income)
            cell.value = s["value"]
            kind = s.get("type")
        elif "formula" in s:  # '={Income}-{Total spent}' refers to other summary rows by label
            def ref(m):
                if m[1] not in addr:
                    sys.exit(f"Summary '{s['label']}' uses unknown label {{{m[1]}}}. Labels: {list(addr)}")
                return addr[m[1]]
            cell.value = re.sub(r"\{([^}]+)\}", ref, s["formula"])
            kind = s.get("type")
        else:
            col = L(col_idx[s["column"]])
            rng = f"{col}2:{col}{LAST_ROW}"
            if s["fn"] == "last":  # latest non-blank value, e.g. most recent weigh-in
                expr = f'IFERROR(LOOKUP(2,1/({rng}<>""),{rng}),"")'
            elif "where" in s:  # one condition: {"Stage": "Closed Won"}; "<>Closed Lost" also works
                wcol, wval = next(iter(s["where"].items()))
                wrng = f"{L(col_idx[wcol])}2:{L(col_idx[wcol])}{LAST_ROW}"
                expr = {"sum": f'SUMIF({wrng},"{wval}",{rng})', "count": f'COUNTIF({wrng},"{wval}")',
                        "average": f'IFERROR(AVERAGEIF({wrng},"{wval}",{rng}),"")'}[s["fn"]]
            else:
                expr = f"{FUNCS[s['fn']]}({rng})"
                if s["fn"] in ("average", "min", "max"):
                    expr = f'IFERROR({expr},"")'  # no data yet -> blank instead of #DIV/0!
            cell.value = "=" + expr
            kind = s.get("type") or (None if s["fn"] == "count" else cols[col_idx[s["column"]] - 1].get("type"))
        cell.number_format = s.get("format") or FORMATS.get(kind, "General")
    style_table(ws, top, left, len(summary) + 1, 2)
    ws.column_dimensions[L(left)].width = max(MIN_W, max(len(s["label"]) for s in summary) + 2)
    ws.column_dimensions[L(left + 1)].width = 16
    return top + len(summary) + 3


def add_chart(ws, chart, cols, col_idx, last_data, left, top):
    kind = chart["type"]
    if kind == "line":  # plots two data columns directly (e.g. date vs. weight)
        x, y = col_idx[chart["x"]], col_idx[chart["y"]]
        end = max(last_data, 2)  # shortcut: covers rows present now, not rows added later; extend the range then
        ch = LineChart()
        ch.add_data(Reference(ws, min_col=y, min_row=1, max_row=end), titles_from_data=True)
        ch.set_categories(Reference(ws, min_col=x, min_row=2, max_row=end))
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
