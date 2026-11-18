# Test 9: Google Sheets, net worth history

## 1. Columns proposed
Balances sheet: Month (date), Account (dropdown), Type (dropdown), Balance (currency). Scripted answer: approved as is.
Extra sheet "Net Worth": Month, Net worth, plus a Measure/Value summary table.

## 2. What was built
- Balances: 48 data rows (12 months x 4 accounts, chronological, reshaped from the pasted per-account lines), plus 20 blank formatted rows (rows 50-69).
  - Header bold on #F9CB9C, thin borders on all 69 rows x 4 columns, frozen header row, basic filter, wrap on, widths 100/170/120/120 px.
  - Month shown as "mmm yyyy", Balance as $#,##0;($#,##0);"-" (debt shows in parentheses).
  - Dropdowns: Account (4 values) and Type (4 values), non-strict. Conditional-format colors per value on both columns (8 rules).
- Net Worth: Month (formula: MIN of Balances months, then EDATE, stops at the last logged month), Net worth (SUMIFS over Balances), 32 formula rows (12 filled, 20 spare).
  - Summary D1:E5: Latest net worth ($19,400), Change since first month ($13,200), Average net worth ($12,346), Months logged (12). All formulas.
  - Line chart "Net worth by month" anchored at D8, source A1:B13.
- Verified via get_values/get_spreadsheet: values match fixture (Dec 2025 net worth 6,200; Nov 2026 19,400), no error values, formats/validation/conditional rules present.

## 3. URL
https://docs.google.com/spreadsheets/d/1vmxkDk6_2SAO5tFL8zNeqcRV-klb3hFw5e1atX1jKH4/edit
(in Drive folder create-spreadsheet-test, id 15fBk9NKRjXge0BSMJqiKzyJ3q5iy0UOo)

## 4. Skill feedback
- Pasted data was per-account wide text (one line per account, month:value pairs). The skill has no guidance on reshaping wide data into a long log vs keeping a wide grid. I chose long (Month/Account/Type/Balance) because it grows by appending; the skill should say which to prefer for "log every month" requests.
- Skill says "a tracker with numbers gets a summary (sum, average, count)". Summing balances across months/accounts is meaningless here. I put the summary on a separate "Net Worth" sheet (SUMIFS by month). The skill should say a summary may need its own sheet/derived table when the numbers are not additive.
- Chart conflict: skill's chart spec covers line/bar/pie but a Google Sheets chart cannot sensibly cover blank spare rows (they would add empty x-axis slots), so the chart range is fixed to the 12 existing months and will NOT extend as months are added. The Excel script presumably has the same issue. Skill should state the intended behavior (fixed range vs growing) for Sheets.
- Skill's "Column width: roughly the longest value, 10-60 characters" is in characters, but Sheets widths are pixels; I converted by judgment (about 7-8 px/char). A conversion hint would help.
- Skill says "freeze it and add a filter" but not that for Sheets the filter range should include the blank spare rows; I extended it to row 69.
- Skill's "Account" column: unclear whether names like accounts count as a "small fixed set" needing dropdown plus colors. I did dropdown+colors on both Account and Type; Account is likely to grow, so I made validation non-strict. Skill should give a rule for categories that are open-ended.
- Skill says "date takes ISO strings", works with update_formulas (parsed as dates), but the display format ("mmm yyyy" vs default) is not specified; I picked "mmm yyyy" for monthly data.
- Skill header-color step gives hex #F9CB9C only; Sheets API needs 0-1 floats (0.9765, 0.7961, 0.6118). Include the float values.
- The google-workspace skill's design rules (open-ended ranges, no hardcoded results, one font, "Source" notes for user-provided data) partly conflict with create-spreadsheet's "house" rules (e.g. financial negatives in parentheses/dash zero were adopted from google-workspace; create-spreadsheet only says `currency`). Which source note rule applies to pasted user data (no note needed per google-workspace) is fine, but the skill should say to follow google-workspace for formulas.
- Needed 4+ tool calls just to load tools (ToolSearch for deferred Sheets/Drive tools); skill could name them.
