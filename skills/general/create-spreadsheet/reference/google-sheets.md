# Building in Google Sheets

Read the `anthropic-skills:google-workspace` skill first for call mechanics. This file says how to apply the house formatting in Sheets. Where it conflicts with google-workspace, this file wins: no legend, no example row, no instructions row, no source note, no "Data Sources" tab and no input-color styling for the user's pasted data, and ranges are `2:1000`, not open-ended.

## Contents
- Setup
- Layout
- Formatting values
- Dropdowns and colors
- Formulas
- Summary and charts
- Check

## Setup

- The Drive and Sheets connector tools are deferred. Load them with ToolSearch before calling them (the Drive `create_file`, and the Sheets `get_spreadsheet`, `update_spreadsheet`, `update_formulas`).
- Create the file with `create_file` using `contentMimeType` `application/vnd.google-apps.spreadsheet`. Set `parentId` only when the user named a folder.
- First batch for each tab: one `updateSheetProperties` that renames the tab from "Sheet1" (its sheetId is 0) and sets `frozenRowCount: 1`; add more tabs for more sheets. Then one `repeatCell` setting Arial on the whole tab, before the other formats.
- Write values with `update_formulas` (it parses ISO dates like `2026-11-01` into real dates and keeps URLs as text; write side tables in a second call), then apply formatting with one `update_spreadsheet` batch per tab.
- Python may not be installed. Hand-build the requests when it is not. If a long batch fails with a network error, read the tab's metadata before retrying, since a batch applies fully or not at all.

## Layout

- Data table at `A1`: header in row 1, data from row 2, then 20 blank formatted rows (same as the Excel `extra_rows`).
- Freeze row 1. Add a basic filter on the data table only when the tab has no side tables, because a filter hides whole rows and would hide a summary sitting beside the data.
- Side tables (summary, breakdown) start two columns after the last data column (one blank spacer column, about 30 px wide). Stack them with one blank row between. Give each a header row in the same style: "Summary | Value" for the summary, "<column> | Count" for a breakdown. Put the chart under them, about 520 x 320 px.
- Font: Arial for the whole sheet.

## Formatting values

| Rule | Sheets request |
|---|---|
| Header fill Light Orange 2 | `backgroundColorStyle.rgbColor` red 0.9765, green 0.7961, blue 0.6118 (`#F9CB9C`) |
| Header bold | `textFormat.bold: true` |
| Borders | `updateBorders` thin SOLID, default color, on every table: data (header through the last blank row), summary, breakdown |
| Wrap | `wrapStrategy: WRAP` for every column except URLs |
| Clip | `wrapStrategy: CLIP` for URL columns |
| Column width | Pixels, not characters: about 8 px per character of the longest value, clamped to 90-420 (clipped URL columns at most 250). Dates and currency at least 100. With no data yet, text columns 150 or wider. Side-table label columns fit their longest label. |
| Currency | `$#,##0.00;($#,##0.00)` (negatives in parentheses); percent `0.0%`; date `yyyy-mm-dd`; month-only `mmm yyyy`; plain number `0.##` |

## Dropdowns and colors

- Use a dropdown for a column with a small fixed set of values (up to about 8). Values that will keep growing (suppliers, accounts) stay free text, or a non-strict dropdown.
- `setDataValidation` with `ONE_OF_LIST` over rows 2 to 1000, `strict: false` for open sets and for computed columns (a formula cell is never validated), strict otherwise.
- One `addConditionalFormatRule` per option (`TEXT_EQ`) over the same range. Status and yes/no columns use meaning colors: good green `D9EAD3`, warning yellow `FFF2CC`, bad red `F4CCCC`, neutral blue `CFE2F3`. Other columns use this palette in order, restarting for each column: `D9EAD3`, `CFE2F3`, `FFF2CC`, `EAD1DC`, `D9D2E9`, `D0E0E3`, `F4CCCC`, `C9DAF8`. Never use an orange close to the header color.
- Convert hex to 0-1 floats: red = hex1/255, green = hex2/255, blue = hex3/255.
- Detail that does not fit the dropdown ("interview Nov 21, 2pm") goes in the Notes column.

## Formulas

- Computed columns (Balance, Stock value, Total, computed Status) are formulas filled down through the last blank row, guarded so blank rows stay blank: `=IF($A2="","",C2-D2)`. Never type a computed value.
- A computed category (Status from quantity vs. reorder level) is a formula with the same dropdown and colors on top. State the rule in the reply ("Low = quantity at or below the reorder level").
- Summary ranges run from row 2 to 1000 (`=SUM(D2:D1000)`), so rows added later are counted.
- Averages, minimums and maximums are wrapped in `IFERROR(...,"")` so they stay blank until data exists.
- Filtered totals: `=SUMIF(E2:E1000,"Closed Won",B2:B1000)`. Latest value: `=IFERROR(LOOKUP(2,1/(B2:B1000<>""),B2:B1000),"")`.
- A multi-account balance log (one row per account per month) summarizes the latest month: `=SUMIFS(D2:D1000,A2:A1000,MAX(A2:A1000))`, plus the change since the first month.

## Summary and charts

- Same rules as the Excel spec: `sum`/`average`/`count` for numeric columns, a count-by-status breakdown for status trackers, the latest value for balances.
- Breakdown table: one row per dropdown option, `SUMIF`/`COUNTIF` over rows 2 to 1000, with borders. A breakdown of a computed dropdown column is fine.
- Chart types: bar becomes `COLUMN`, pie `PIE`, line `LINE`. Hide the legend for single-series charts. A line chart covers the rows that exist now; it does not grow with new rows. With no dropdown column to group by, skip the chart.

## Check

Read the sheet back with `get_spreadsheet`, using a `fields` mask or `ranges` for a few sample cells (a full grid read of formats is huge), and confirm values, formulas, header fill, borders, validation, conditional rules and charts. Fix problems before replying.
