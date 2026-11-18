# test-4-sheets-shop-inventory — agent report

(The agent could not write this file itself; this is its returned report, saved verbatim in substance.)

Spreadsheet: https://docs.google.com/spreadsheets/d/1CI6fEHA2R7McVm2FRy9PVIuWRluhiZddUgn02F_u8Ns/edit (in Drive folder create-spreadsheet-test)

## 1. Columns proposed
- Confident (Yes / No, change them): SKU, Item, Qty on hand, Unit cost, Reorder level, Supplier.
- Unsure (multi-select): Stock value, Status, Notes, Last restocked.
- Scripted answer: Yes, plus Stock value and Status. Final: SKU, Item, Qty on hand, Unit cost, Reorder level, Supplier, Stock value, Status.

## 2. What was built
- One sheet "Inventory", frozen header, basic filter A1:H36.
- Rows 2-16 hold all 15 items (fields parsed from the right so "Ceramic mug, white" stays whole); rows 17-36 blank formatted.
- Stock value `=IF(C2="","",C2*D2)` and Status `=IF(C2="","",IF(C2=0,"Out of stock",IF(C2<=E2,"Low","In stock")))`, filled rows 2-36.
- Dropdowns: Supplier (7 values, F2:F35) and Status (3 values, H2:H36), non-strict; conditional colors for each Status value and each Supplier.
- Header bold on #F9CB9C; thin borders on all three tables; wrap on; widths per column; `$#,##0.00` and `#,##0` formats.
- Summary J1:K7: total stock value, total units, items tracked, low-stock count, out-of-stock count, average unit cost (formulas over rows 2-1000).
- Breakdown J9:K16 (SUMIF stock value by supplier) with a column chart "Stock value by supplier" at M1.
- Read-back: no errors. Total stock value $1,088.25; 554 units; 15 items; six Low, one Out of stock (Chamomile 50g).

## 3. Skill feedback
- No layout for summary/chart in Sheets (chose J:K and M1).
- Filter conflicts with side tables: a basic filter hides whole rows, so summary rows J:K vanish when data is filtered. Put summary above the table or on its own sheet.
- Computed columns not covered: rows hold values only; skill should say to write formulas, guard blank rows, and whether a computed Status gets a dropdown.
- Status thresholds had to be invented (Low = qty <= reorder level); no guidance on stating assumptions.
- Conflicting range advice: skill says rows 2-1000; google-workspace prefers open-ended ranges (G2:G).
- No cap on dropdown size (Supplier became 7 colors and will grow); strict vs non-strict unspecified.
- `currency` type doesn't say whether cents show (unit costs needed two decimals).
- Widths are in characters; Sheets uses pixels (about 8-10 px per char).
- Chart details unspecified for Sheets (type mapping, legend, borders on the breakdown table).
- Font not mentioned.
- sheets_helper.py was unusable (Python not installed in the agent environment); skill should say it is optional.
- Tab rename from "Sheet1" not stated.
