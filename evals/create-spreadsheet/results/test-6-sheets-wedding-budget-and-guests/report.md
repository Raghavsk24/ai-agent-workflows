# test-6-sheets-wedding-budget-and-guests — agent report

(The agent could not write this file itself; this is its returned report, saved verbatim in substance.)

Spreadsheet: https://docs.google.com/spreadsheets/d/1e0EsXOUFb9yzMW4vzU22u5dh743uZsP54F3x659SFvA/edit (in Drive folder create-spreadsheet-test)

## 1. Columns proposed
- Vendors: Item | Vendor | Total Quote | Amount Paid | Balance Due Date. With the scripted extras: Item | Vendor | Total Quote | Amount Paid | Balance | Balance Due Date | Paid Status.
- Guests: Name | Group | Party Size | RSVP | Dietary / Notes.

## 2. What was built
- Two tabs (Vendors, Guests). Arial. Header bold on #F9CB9C. Thin borders on all 6 tables. Frozen header and basic filter on each data table. Text wrapped.
- Vendors: 15 data rows + 20 blank formatted rows (2-36). Balance (=Total-Paid) and Paid Status (Paid in full / Partially paid / Not paid) are formulas in all 35 rows, guarded for blanks. Paid Status has a non-strict dropdown and 3 conditional colors. Currency and date formats.
- Vendors summary I1:J6: total quoted $32,480, total paid $14,020, balance remaining $18,460, average quote, vendor count 15. Breakdown by status I8:K11 plus pie chart "Total quote by payment status".
- Guests: 30 data rows + 20 blank (2-51). Group dropdown (4 values/colors) and RSVP dropdown (Yes/No/Maybe/Pending, 4 colors), both strict.
- Guests summary G1:H5: 30 parties, 49 guests invited, 33 confirmed, 12 undecided. Breakdown by RSVP G7:I11 plus pie chart "Guests by RSVP".
- Read-back via get_values and a grid read confirmed values, formulas, fills, borders, formats, validations, conditional formats, charts, filters, frozen rows. $32,480 total checked by hand.

## 3. Skill feedback
- Messy paste ("Venue - Rosewood Estate", "Dress" with no vendor, "due paid in full"): no rule for splitting Item/Vendor or for a date column holding "paid in full" (left blank; Paid Status carries it).
- "Paid status" is derivable from Total and Paid, but the skill says every category column becomes a dropdown. Used formula + non-strict dropdown. Skill should say which to prefer (a typed dropdown goes stale; picking a value overwrites the formula).
- The spec has no formula-column type; Balance needed per-row formulas including blank rows.
- Sheets path gives no guidance on blank-row count, summary/breakdown/chart placement, or that the breakdown should be formulas.
- Chart choice unspecified; pies used. A stacked bar of paid vs balance per vendor would suit better but doesn't fit `group_by`.
- Step 2 limits multi-select to 4 options; with two sheets it's unclear whether to ask once per sheet or combine (did one Yes/No per sheet plus one multi-select).
- Formatting took about 60 hand-written raw requests; skill should point to the google-workspace `sheets_helper.py format`.
- Extra info in the paste (wedding date April 24, 2027) has no home in the spec; dropped.
- Worked fine: ISO date strings parse to real dates via update_formulas; skipping Notes on Vendors followed the "Notes only when free text is likely" rule.
