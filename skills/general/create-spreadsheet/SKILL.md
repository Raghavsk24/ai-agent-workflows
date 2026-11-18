---
name: create-spreadsheet
description: Creates a formatted spreadsheet (Excel .xlsx by default, or Google Sheets) for tracking or organizing anything, such as a budget, finances, job applications, a grocery list, or a history log. Picks the columns, asks the user to approve them, adds dropdowns, category colors, formulas, totals and charts. Use only when the user explicitly asks for a spreadsheet, sheet, or Excel/Google Sheets file.
---

# Create spreadsheet

Use this only when the user explicitly asks for a spreadsheet. The job is to decide what the sheet needs, get the columns approved, then build it with the house formatting below.

## Workflow

```
Spreadsheet Progress:
- [ ] Step 1: Plan the columns, sheets and extras
- [ ] Step 2: Get the columns approved
- [ ] Step 3: Pick the output (Excel or Google Sheets)
- [ ] Step 4: Build it
- [ ] Step 5: Check and deliver
```

**Step 1: Plan.** From the request (and any data the user gave), decide:

- **Columns**: the fewest that fully serve the purpose. Propose a Notes column only when free text is likely; if the user ticks it, include it even when it starts empty.
- **Sheets**: one per separate thing that needs its own table (workouts vs. weight, vendors vs. guests). Wide pasted data (one column per month or account) becomes a long log, one row per observation.
- **Category columns**: a column with a small fixed set of values (status, category, type) becomes a dropdown with a color per value. Merge near-duplicates only when clearly the same ("waiting" vs. "Waiting"); otherwise keep the user's wording. Open-ended values that keep growing (suppliers, accounts) stay free text. When the data has no categories, assign them yourself (about 10 at most) and state the mapping in the reply. The detail that does not fit a value ("interview Nov 21, 2pm") goes in Notes, or in a Next step / Deadline column when more than a third of rows have one; trimming a status to its category is expected. A "Category - Name" string ("Venue - Rosewood") splits into two columns only when the pattern is consistent.
- **Computed columns**: anything derivable from other columns (Balance, Stock value, Revenue, Profit, a Status from quantity vs. reorder level) is a formula column, never typed values. Offer derivable columns in the optional multi-select; if the user declines one, it stays out. State any rule you invent ("Low = quantity at or below reorder level") in the reply.
- **Rows**: populate every row of data the user gave. The script adds 20 blank formatted rows after them. For a column the user gave no data for, leave it blank, except a status or yes/no column, which starts at its first or "No" value.
- **Gaps in the data**: a date with no year gets the current year (say so in the reply). Extra facts with no column (a wedding date) go in the reply, not dropped silently.
- **Extras**, only what the purpose implies:
  - Numeric tracker: a `summary` (sum, average, count). Balances and other non-additive numbers get the latest value (`fn: "last"`) or average, never a sum. When the user gave a figure like monthly income, add it as a `value` row and a "Remaining" `formula` row. Mixed categories (won / lost / open deals) get filtered totals with `where`, not one total over everything.
  - Status tracker with no numbers: a "Total" summary row plus a count-by-status breakdown, and a column chart when it has about 10 rows or more. A short checklist (groceries) gets a count, a "Remaining" row and no chart.
  - Spending or progress over categories or time: a `chart`. Charts group by a dropdown column; with none, skip the chart.
  - Side-table headers: the summary header reads "Summary | Value" and a breakdown header reads "<column> | Count" (or the summed column's name), in the same header style.

**Step 2: Get the columns approved** before building anything, in one round with AskUserQuestion, for all sheets together:

- One question for the columns you are confident about: list them per sheet and ask "Use these columns?" with **Yes** / **No, change them**.
- One multi-select question for unsure optional columns (at most 4 options) so the user can tick the ones to include.
- If the purpose is too vague to propose columns (for example "a sheet for my bakery"), ask what they want to track first, then propose.

**Step 3: Pick the output.** Default to Excel. Use Google Sheets only when the user says Google Sheets or their saved preferences (memory) say they prefer it.

**Step 4: Build it.**

- **Excel**: write a spec (see [Spec format](#spec-format)) to a temp file, then run the script by its absolute path (the `scripts/` folder next to this SKILL.md):

  ```bash
  pip install openpyxl
  python <skill folder>/scripts/build_xlsx.py spec.json "<Name>.xlsx"
  ```

  Save the .xlsx in the user's current folder and give its path. A validation error names the column or option to fix; fix it and rerun.
- **Google Sheets**: follow [reference/google-sheets.md](reference/google-sheets.md). Give the sheet's link.

**Step 5: Check.** Run the quality check, then reply in one or two lines: where the file is, and what it contains (sheets, dropdowns, formulas, summary, chart), plus any rule or assumption you added.

```
- [ ] Header row is bold on Light Orange 2 (#F9CB9C)
- [ ] Every table (data, summary, chart breakdown) has borders
- [ ] No column is too narrow for its data; long text wraps; URLs are clipped
- [ ] Category columns have dropdowns and distinct colors
- [ ] Computed columns are formulas
- [ ] Every row of user-given data is populated
- [ ] Summary or chart present when the purpose calls for it
```

## Formatting rules

Apply these every time, in either output.

- **Header row**: the first row, bold, fill **Light Orange 2** (Google Sheets palette, `#F9CB9C`) on every header cell.
- **Borders**: thin borders on all cells of every table. Always.
- **Column width**: size to the data in the column, not just the header. Roughly the longest value, kept between 10 and 60 characters; at least 12 for dates and currency; wider when there are no data rows yet.
- **Wrap vs. clip**: wrap text by default. Clip only URLs (`"clip": true`). Long notes and paragraphs always wrap.
- **Categories**: dropdown plus a different color for each value, so categories are easy to tell apart.
- **Number columns**: use the right type (`currency`, `percent`, `date`, `number`).
- **Header row stays visible**: freeze it. Add a filter only when the sheet has no side tables (the filter hides rows beside the data).

## Spec format

```json
{
  "sheets": [
    {
      "name": "Budget",
      "columns": [
        {"header": "Date", "type": "date"},
        {"header": "Description"},
        {"header": "Category", "options": ["Food", "Rent", "Transport", "Fun"]},
        {"header": "Amount", "type": "currency"},
        {"header": "Paid", "type": "currency"},
        {"header": "Balance", "formula": "[Amount]-[Paid]"},
        {"header": "Receipt", "clip": true}
      ],
      "rows": [
        ["2026-11-01", "Rent for November", "Rent", 1200, 1200, "https://example.com/rent.pdf"]
      ],
      "summary": [
        {"label": "Monthly income", "value": 3000, "type": "currency"},
        {"label": "Total spent", "fn": "sum", "column": "Amount"},
        {"label": "Remaining", "formula": "={Monthly income}-{Total spent}", "type": "currency"}
      ],
      "chart": {"type": "pie", "title": "Spending by category", "group_by": "Category", "value": "Amount"}
    }
  ]
}
```

- Column keys: `header` (required), `type` (`date` takes ISO strings like `2026-11-01`; `currency`, `percent` takes `"50%"` or `0.5`, `number`), `format` (a custom number format such as `0.0` or `mmm yyyy` for a month-only date, overrides `type`; `currency` shows negatives in parentheses), `options` (list; makes a dropdown with auto-assigned colors; or `{"Low": "FFF2CC"}` to choose each color, e.g. green good, yellow warning, red bad; no commas in an option), `clip` (true for URLs), `width` (override the auto width), `formula` (a computed column: write `[Header]` for another column, such as `[Amount]-[Paid]`; the script fills it down every row and leaves a row blank when its first column is blank, so keep the first column a typed value).
- `rows`: lists of values in column order, **skipping formula columns** (the example has 6 values for 7 columns because Balance is a formula). Use `""` for empty cells. Optional `extra_rows` (default 20) sets the blank formatted rows after the data.
- `summary` (optional, per sheet): small table beside the data, three kinds of row. `{"label", "fn", "column"}` with `fn` of `sum`, `average`, `count`, `min`, `max` or `last` (latest non-blank value), covering rows 2 to 1000 so rows added later count (average, min, max and last stay blank until there is data); add `"where": {"Stage": "Closed Won"}` to sum, count or average only matching rows (`"<>Closed Lost"` excludes). `{"label", "value"}` for a number the user gave. `{"label", "formula"}` where `{Label}` refers to another summary row. Add `type` or `format` for a number format. `count` needs a column that is never blank (the first column is a safe choice).
- `chart` (optional, one per sheet): `{"type": "bar"|"pie", "group_by": <options column>, "value": <numeric column>}` adds a breakdown table and chart (omit `value` to count rows), or `{"type": "line", "x": <column>, "y": <column>}` plots two columns directly. A line chart covers the rows present when built.
- Unknown column names, unknown summary labels, and commas in options stop the script with a message naming the problem. After editing the script, run `python evals/create-spreadsheet/test_build_xlsx.py` from the repo root.
