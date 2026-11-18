# Test 7: Excel, vague request (bakery)

## 1. Questions asked / columns proposed (see approval.md)
- Q1 open question (purpose too vague): what do you want to track? -> scripted: daily sales per item.
- Q2 "Use these columns?" Yes/No for: Date, Item, Category (Bread/Pastry/Cake/Drinks), Price, Cost to make, Quantity sold.
- Q3 multi-select of unsure extras (Notes, Customer/Order type, Payment method, Supplier/Batch) -> Notes accepted, rest declined.
- Final columns: Date, Item, Category, Price, Cost to make, Quantity sold, Notes.

## 2. What was built
- 1 sheet "Daily Sales", 0 data rows (no data given) + 20 blank formatted rows (rows 2-21).
- Date (date fmt), Price/Cost to make (currency), Quantity sold (number), Category dropdown (Bread/Pastry/Cake/Drinks) with 4 conditional colors on C2:C21.
- Header bold, #F9CB9C; thin borders on data, summary and chart-breakdown tables; frozen header; filter A1:G21.
- Summary (I:J): Total quantity sold (SUM), Average price, Average cost to make, Items logged (COUNTA of Item).
- Chart: bar "Quantity sold by category" with SUMIF breakdown table.
- Verified by reloading with openpyxl (freeze, filter, validation, 1 chart, header fill, borders). Not opened in Excel itself.

## 3. Output
C:\Users\senth\ai-agent-workflows\evals\create-spreadsheet\results\test-7-excel-vague-bakery\Bakery Sales.xlsx (spec.json beside it)

## 4. Skill feedback
- Empty-data case is not covered: "Rows: populate all" is silent when there are zero rows. Column widths then come from headers only (min 10), so Item (10) and Notes (10) are far too narrow for real entries such as "Chocolate croissant" or a note; the quality check "no column too narrow for its data" cannot be judged. Suggest: when rows are empty, tell the agent to set `width` explicitly from expected values (e.g. Item 24, Notes 40), or have the script default text columns wider when no rows. I did not override (no instruction to), so the delivered sheet has this flaw.
- Date width 10 is borderline for yyyy-mm-dd (10 chars); may show ####. Recommend min width 12 for date columns.
- AVERAGE summaries over an empty sheet show #DIV/0! until data is entered; skill gives no guidance (e.g. wrap in IFERROR or avoid average when no data). Count/Sum are fine.
- "count" uses COUNTA on a column; the label is up to the agent, and it is unclear which column to count (I chose Item). Skill should say to count a column that is always filled.
- Derived columns (Revenue / Profit = (Price - Cost) x Quantity) would be the obvious useful extra for a bakery, but the spec has no formula column type and the scripted answer declined extra columns. Missing capability: formula columns; a profit chart/summary is impossible without it.
- Chart is "quantity by category" because no revenue column exists; Step 1 does not say how to choose bar vs pie when the value is a count (pie is also reasonable).
- Step 2 is ambiguous on ordering for a vague request: asks "what to track" first, then columns; fine, but unclear whether the two Q2/Q3 questions should be combined into one AskUserQuestion call (I treated them as separate questions in one call).
- SKILL.md says run `python scripts/build_xlsx.py`, a relative path that only works from the skill folder; the agent must use an absolute path since the output goes to the user's cwd. Minor wording fix.
- Workflow itself ran with no errors; pip install openpyxl was already satisfied.
