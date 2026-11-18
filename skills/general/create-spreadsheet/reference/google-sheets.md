# Building in Google Sheets

Read the `anthropic-skills:google-workspace` skill first for call mechanics. This file says how to apply the house formatting in Sheets. Where it conflicts with google-workspace (open-ended ranges, example rows, legends, font), this file wins.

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
- Rename the first tab from "Sheet1" to a meaningful name (`updateSheetProperties`). Add one tab per sheet in the plan.
- Write values with `update_formulas` (it parses ISO dates like `2026-11-01` into real dates and keeps URLs as text), then apply formatting with one `update_spreadsheet` batch per tab.
- A python helper may not be available. Hand-build the requests when it is not.

## Layout

- Data table at `A1`: header in row 1, data from row 2, then 20 blank formatted rows (same as the Excel `extra_rows`).
- Freeze row 1. Add a basic filter on the data table only when the tab has no side tables, because a filter hides whole rows and would hide a summary sitting beside the data.
- Side tables (summary, breakdown) start two columns after the last data column (one blank spacer column, about 30 px wide). Stack them with one blank row between. Put the chart under them.
- No legend, example row or instructions row. Only the user's data.
- Font: Arial for the whole sheet.

## Formatting values

| Rule | Sheets request |
|---|---|
| Header fill Light Orange 2 | `backgroundColorStyle.rgbColor` red 0.9765, green 0.7961, blue 0.6118 (`#F9CB9C`) |
| Header bold | `textFormat.bold: true` |
| Borders | `updateBorders` thin SOLID on every table: data (header through last blank row), summary, breakdown |
| Wrap | `wrapStrategy: WRAP` for every column except URLs |
| Clip | `wrapStrategy: CLIP` for URL columns |
| Column width | Pixels, not characters: about 8 px per character of the longest value, clamped to 90-420. Dates and currency at least 100. With no data rows yet, text columns 150 or wider. |
| Currency | `$#,##0.00`; percent `0.0%`; date `yyyy-mm-dd` |

## Dropdowns and colors

- Use a dropdown for a column with a small fixed set of values (up to about 8). Values that will keep growing (suppliers, accounts) stay free text, or a non-strict dropdown.
- `setDataValidation` with `ONE_OF_LIST` over rows 2 to 1000, `strict: false` unless the set can never grow.
- One `addConditionalFormatRule` per option (`TEXT_EQ`) over the same range, filling the cell with the next color from this palette (hex): `D9EAD3`, `CFE2F3`, `FFF2CC`, `EAD1DC`, `D9D2E9`, `D0E0E3`, `F4CCCC`, `C9DAF8`. Convert hex to 0-1 floats. Never use an orange close to the header color.
- Detail that does not fit the dropdown ("interview Nov 21, 2pm") goes in the Notes column.

## Formulas

- Computed columns (Balance, Stock value, Total, computed Status) are formulas filled down through the last blank row, guarded so blank rows stay blank: `=IF($A2="","",C2-D2)`. Never type a computed value.
- A computed category (Status from quantity vs. reorder level) is a formula with the same dropdown and colors on top. State the rule in the reply ("Low = quantity at or below the reorder level").
- Summary ranges run from row 2 to 1000 (`=SUM(D2:D1000)`), so rows added later are counted.
- Averages, minimums and maximums are wrapped in `IFERROR(...,"")` so they stay blank until data exists.

## Summary and charts

- Same rules as the Excel spec: `sum`/`average`/`count` for numeric columns, count-by-option for status columns, no sum for balances.
- Breakdown table: one row per dropdown option, `SUMIF`/`COUNTIF` over rows 2 to 1000, with borders.
- Chart types: bar becomes `COLUMN`, pie `PIE`, line `LINE`. Hide the legend for single-series charts. A line chart covers the rows that exist now; it does not grow with new rows.

## Check

Read the sheet back with `get_spreadsheet` (grid data) and confirm values, formulas, header fill, borders, validation, conditional rules and charts. Fix problems before replying.
