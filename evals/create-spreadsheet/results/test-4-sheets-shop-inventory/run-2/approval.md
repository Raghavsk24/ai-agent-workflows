# Approval questions (AskUserQuestion, simulated)

## Q1: Use these columns?
Sheet "Stock" (one sheet):
SKU | Item | Qty on hand | Unit cost | Reorder level | Supplier

Options: **Yes** / No, change them

## Q2 (multi-select, optional columns, pick any to include)
- Stock value (qty x unit cost, formula)
- Status (In stock / Low / Out of stock, formula from qty vs reorder level; dropdown + colors)
- Notes (free text)

## Scripted answer
Approve as proposed (Yes). Optional columns ticked: Stock value, Status. Notes not ticked.

Final columns: SKU | Item | Qty on hand | Unit cost | Reorder level | Supplier | Stock value | Status
Rule: Out of stock = qty 0; Low = qty at or below reorder level; else In stock.
