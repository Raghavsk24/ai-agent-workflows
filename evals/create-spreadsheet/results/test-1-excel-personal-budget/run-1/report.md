# Test 1 - Excel personal budget: report

## 1. Columns proposed
Date (date) | Description | Category (dropdown: Housing, Groceries, Dining, Transport, Bills & Utilities, Entertainment, Shopping, Health & Personal) | Amount (currency) | Notes.
Scripted answer: approve as-is, include Category and Notes. See approval.md.

## 2. What was built
- One sheet, "November Budget": 25 data rows (all pasted items, dates 2026-11-01..28) + 20 blank formatted rows (A1:E46).
- Dropdown on Category (rows 2-46) with a distinct conditional fill per value (8 values = 8 palette colors).
- Header bold on #F9CB9C, thin borders on all tables, frozen row 1, filter A1:E46.
- Summary table (G1:H4): Total spent (SUM), Average expense, Number of expenses. Total of data = $2,260.97.
- Category breakdown table (SUMIF) + pie chart "Spending by category" below the summary.
- Verified via openpyxl: header fills, widths (12/24/19/10/19), freeze, validation, 1 chart, formulas.
- Not rendered in Excel/LibreOffice, so visual look of the chart is unchecked.

## 3. Output path
C:\Users\senth\ai-agent-workflows\evals\create-spreadsheet\results\test-1-excel-personal-budget\November Budget.xlsx
(spec.json alongside)

## 4. Skill feedback
- Income ($3,000) was in the user's text but the skill has no way to use it: summary only supports sum/average/count/min/max over a column, so no "Remaining = income - spent" or "% of income used". Workaround: ignored income in the sheet (only mention it here). Suggest adding a summary option for a constant/formula (e.g. {"label":"Income","value":3000} and {"label":"Remaining","formula":"Income - Total spent"}), or guidance on adding an Income row/sheet.
- Skill does not say how to derive category values from messy data. I invented 8 categories; guidance (cap at ~8 because the palette has 8 colors; colors repeat after that) would help. Also unclear whether the AskUserQuestion approval should include the category value list; I put it in the approval.
- Subscriptions (Netflix, Spotify, gym) ambiguous across categories; no guidance on handling. Used Notes ("Subscription") as a workaround.
- Step 2 says "Add a Notes column only when free text is likely" yet the pasted data has no free text; unclear when to propose it (scripted answer forced it). Notes ended up mostly empty.
- Step 2 allows multi-select "suggested column names" but also says columns you are confident about use Yes/No; unclear how to combine the two in one flow (one or two AskUserQuestion calls, and order).
- "Save the .xlsx in the user's current folder" vs eval folder: fine here, but script path in the example (`scripts/build_xlsx.py`) is relative to the skill folder, not the cwd; I had to use the absolute path.
- Sorting: the pasted data is chronological so fine; skill doesn't say whether to keep input order.
- Dates in future relative to "today" (nov 18-28 vs 2026-11-17) are populated as given; no guidance, fine.
- Script: a Category dropdown containing "&" works; options containing commas would break the list validation (formula1 joined by commas) and the 255-char limit on inline lists is not mentioned. Chart breakdown table is not sorted and shows zero-rows for unused categories.
- Script: Amount column width is the 10 minimum; fine for values but "$1,200.00" with the currency format is 9 chars, tight.
- Script: only the count summary uses COUNTA on a numeric column; the chart sits in G/H so widths of G are set by the summary labels (20), OK.
