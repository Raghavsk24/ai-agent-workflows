---
name: create-spreadsheet
description: Creates a formatted spreadsheet (Excel .xlsx by default, or Google Sheets) for tracking or organizing anything, such as a budget, finances, job applications, a grocery list, or a history log. Picks the columns, asks the user to approve them, adds dropdowns, category colors, totals and charts. Use only when the user explicitly asks for a spreadsheet, sheet, or Excel/Google Sheets file.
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

- **Columns**: the fewest that fully serve the purpose. Add a Notes column only when free text is likely.
- **Category columns**: any column with a small fixed set of values (status, category, type) becomes a dropdown with a color per value.
- **Rows**: how many rows the data the user gave fills. Populate all of them. The script adds 20 blank, formatted rows after them for the user to fill.
- **Extras**: add only what the purpose implies. A tracker with numbers gets a `summary` (sum, average, count). A spending or progress sheet gets a `chart`. Separate things that need their own table (for example weight over time vs. meals) get their own sheet.

**Step 2: Get the columns approved** before building anything. Use AskUserQuestion:

- Columns you are confident about: show the list and ask "Use these columns?" with **Yes** / **No, change them**.
- Columns you are unsure about: ask a multi-select question (at most 4 options per question) of suggested column names so the user can tick the ones to include.
- If the purpose is too vague to propose columns, ask what they want to track first.

**Step 3: Pick the output.** Default to Excel. Use Google Sheets only when the user says Google Sheets or their saved preferences (memory) say they prefer it.

**Step 4: Build it.**

- **Excel**: write a spec (see [Spec format](#spec-format)) to a temp file, then run:

  ```bash
  pip install openpyxl
  python scripts/build_xlsx.py spec.json "<Name>.xlsx"
  ```

  Save the .xlsx in the user's current folder and give its path.
- **Google Sheets**: use the Google Sheets connector, and read the `anthropic-skills:google-workspace` skill first for the call mechanics. Apply the same [formatting rules](#formatting-rules) with explicit edits: header row, column widths, wrap/clip, borders, dropdown validation, conditional category colors, summary formulas, charts. Give the sheet's link.

**Step 5: Check.** Run the quality check, then reply in one or two lines: where the file is, and what it contains (sheets, dropdowns, summary, chart). Nothing else.

```
- [ ] Header row is bold on Light Orange 2 (#F9CB9C)
- [ ] Every table (data, summary, chart breakdown) has borders
- [ ] No column is too narrow for its data; long text wraps; URLs are clipped
- [ ] Category columns have dropdowns and distinct colors
- [ ] Every row of user-given data is populated
- [ ] Summary or chart present when the data is numeric and the purpose calls for it
```

## Formatting rules

Apply these every time, in either output.

- **Header row**: the first row, bold, fill **Light Orange 2** (Google Sheets palette, `#F9CB9C`) on every header cell.
- **Borders**: thin borders on all cells of every table. Always.
- **Column width**: size to the data in the column, not just the header. Roughly the longest value, kept between 10 and 60 characters.
- **Wrap vs. clip**: wrap text by default. Clip only URLs (`"clip": true`). Long notes and paragraphs always wrap.
- **Categories**: dropdown plus a different color for each value, so categories are easy to tell apart.
- **Number columns**: use the right type (`currency`, `percent`, `date`, `number`).
- **Header row stays visible**: freeze it and add a filter.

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
        {"header": "Receipt", "clip": true},
        {"header": "Notes"}
      ],
      "rows": [
        ["2026-11-01", "Rent for November", "Rent", 1200, "https://example.com/rent.pdf", "Paid by transfer"]
      ],
      "summary": [
        {"label": "Total spent", "fn": "sum", "column": "Amount"}
      ],
      "chart": {"type": "pie", "title": "Spending by category", "group_by": "Category", "value": "Amount"}
    }
  ]
}
```

- Column keys: `header` (required), `type` (`date` takes ISO strings like `2026-11-01`; `currency`, `percent`, `number`), `options` (list; makes a dropdown with auto-assigned colors), `clip` (true for URLs), `width` (override the auto width).
- `rows`: lists of values in column order. Use `""` for empty cells. Optional `extra_rows` (default 20) sets the blank formatted rows after the data.
- `summary` (optional): small table beside the data. `fn` is `sum`, `average`, `count`, `min` or `max`. It covers rows 2 to 1000, so rows added later count.
- `chart` (optional, one per sheet): `{"type": "bar"|"pie", "group_by": <options column>, "value": <numeric column>}` adds a breakdown table and chart (omit `value` to count rows), or `{"type": "line", "x": <column>, "y": <column>}` plots two columns directly.
- The script validates nothing beyond the JSON structure; a wrong column name in `summary`/`chart` raises a `KeyError` naming it, so fix the name and rerun.
