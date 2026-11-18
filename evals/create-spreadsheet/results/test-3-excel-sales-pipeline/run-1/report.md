# Test 3 report: Excel sales pipeline

## 1. Columns proposed (approved as-is per scripted answer; see approval.md)
Deal, Company, Owner (dropdown, 4 values), Stage (dropdown, 6 values), Deal value (USD) (currency), Win probability (percent), Expected close (date), Next step (dropdown, 7 values). Extras proposed: summary + bar chart by stage.

## 2. What was built
- One sheet "Q4 Pipeline", 40 deal rows (all CSV rows) + 20 blank formatted rows (A1:H61), frozen header, filter A1:H61.
- Dropdowns with distinct colors: Owner, Stage, Next step (3 data validations, conditional-format fills).
- Summary (J1:K4): Total pipeline (SUM), Average deal (AVERAGE), Number of deals (COUNTA of Deal).
- Chart: bar, "Deal value by stage", with SUMIF breakdown table (J7:K13) and chart anchored below it.
- Verified with openpyxl: header fill F9CB9C, currency/percent/date formats, 1 chart, formulas present. Not opened in Excel/LibreOffice, formulas not computed or rendered visually.

## 3. Output
C:\Users\senth\ai-agent-workflows\evals\create-spreadsheet\results\test-3-excel-sales-pipeline\Q4 Sales Pipeline.xlsx
(also spec.json, make_spec.py (CSV to spec converter), approval.md)

## 4. Skill feedback
- Percent values: CSV has "50%" strings; the `percent` type needs a fraction (0.5) or it shows 5000%. SKILL.md says nothing about converting; I had to divide by 100 myself. Add a line (or have the script accept "50%" strings).
- No guidance on importing from a CSV: I wrote a throwaway converter script. A note ("read the CSV with python csv and build rows programmatically; do not hand-type 40 rows") or a `csv` input in the script would help.
- "Next step" ambiguity: repeating values from a small set triggers the dropdown rule, but next steps are plausibly free text; the dropdown rejects other entries (openpyxl default error style stop). Skill gives no rule for "looks categorical but may be open-ended" (Company, with 15 values, I left as text). Consider a threshold or a "ask if unsure" note.
- Dropdown inline list limits: Excel's inline list is capped at 255 chars and options containing commas break it. Script does not check; mention in the spec notes.
- Summary: "count" uses COUNTA on the chosen column, so it must be a column that is always filled (I chose Deal); skill does not say which. No guidance on closed-won-only or weighted (value x probability) totals; spec has no formula column support, so an "expected/weighted value" can't be built (would be a natural pipeline metric).
- Chart: breakdown table is placed under the summary in the same columns as the summary and sets column J width from summary labels only; fine here but the group_by labels (e.g. long stage names) could be truncated.
- Step 3 says "Save the .xlsx in the user's current folder", but this eval required a results folder; no conflict, just noted. `pip install openpyxl` and `python scripts/build_xlsx.py` use a relative scripts path that only works from the skill folder; I used the absolute path.
- Date column width: auto width counts ISO string length (10), so col G got 16 only because header is longer; fine.
