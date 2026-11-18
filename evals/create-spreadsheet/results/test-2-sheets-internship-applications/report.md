# test-2-sheets-internship-applications — agent report

(The agent could not write this file itself; this is its returned report, saved verbatim in substance.)

Spreadsheet: https://docs.google.com/spreadsheets/d/1j8miesLG3rjV2NKBEBxio5BZOTrNgIjqne6rmaoNjVE/edit (in Drive folder create-spreadsheet-test)

## 1. Columns proposed
- Confident (Yes / No): Company, Role, Status (dropdown), Application link.
- Multi-select optional: Notes, Date applied. Scripted answer: approve, include both.
- Final: Company | Role | Date applied | Status | Application link | Notes.
- Status options: Applied, Waiting, Online assessment, Interview, Offer, Rejected.

## 2. What was built
- One sheet "Applications": 12 data rows (2-13), 20 blank formatted rows (14-33).
- Header A1:F1 bold on #F9CB9C, frozen, basic filter, Arial.
- Status: strict validation D2:D1000, six conditional-format colors; same rules color the breakdown labels H5:H10.
- Dates are real dates ("mmm d, yyyy"); year assumed 2026 (user wrote only "Nov 2").
- Link column clipped (420px); Notes wraps (420px).
- Summary H1:I2: Total applications `=COUNTA(A2:A1000)` = 12. Status breakdown H4:I10 with COUNTIF: Applied 1, Waiting 7, Online assessment 1, Interview 1, Offer 1, Rejected 1.
- Column chart "Applications by status" at H12, no legend.
- Borders on A1:F33, H1:I2, H4:I10.
- Status details the user typed (interview time, assessment due date, offer rate/deadline) were folded into Notes.
- Read back with get_spreadsheet: no error values. Not checked visually (wrapped row heights unverified).

## 3. Skill feedback
- No guidance when a status carries detail ("interview scheduled for Nov 21, 2pm", "offer received! $48/hr, deadline Dec 5"): normalized to a dropdown value, detail moved to Notes. Skill should say so or add a Next step / deadline column.
- Near-duplicate categories ("waiting" vs "applied"): no merge rule; kept both.
- Missing year: no rule; assumed current year.
- Step 2: Yes/No vs multi-select split is awkward when one proposal mixes confident and optional columns.
- Summary/chart on a non-numeric tracker: unclear; treated status tracker as progress and added count-by-status, total and chart.
- Google Sheets path underspecified: where the breakdown table goes, how to color its labels, how far validation/conditional formatting extend (used row 1000; borders row 33), whether the 20 blank rows apply. About 28 hand-built requests; a recipe or helper converting the spec to update_spreadsheet requests would help.
- Header color for the API needs floats (0.9765, 0.7961, 0.6118); only hex is given.
- Font conflict: skill names none; google-workspace says one professional font (used Arial).
- Sheets connector tools are deferred; skill should mention loading via ToolSearch.
- update_formulas parses ISO date strings as dates and keeps URLs as text; skill doesn't warn.
- setBasicFilter without endRowIndex extends to row 1000.
