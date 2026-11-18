# Approval question (AskUserQuestion substitute)

Q1 (Yes / No): "Use these columns? SKU, Item, Qty on hand, Unit cost, Reorder level, Supplier"
  Options: Yes | No, change them

Q2 (multi-select, unsure columns; at most 4 options): "Add any of these computed columns?"
  [ ] Stock value (qty x unit cost)
  [ ] Status (In stock / Low / Out of stock)
  [ ] Notes
  [ ] Last restocked (date)

SCRIPTED ANSWER applied: Q1 = Yes. Q2 = Stock value + Status ticked.
Final columns: SKU, Item, Qty on hand, Unit cost, Reorder level, Supplier, Stock value, Status
