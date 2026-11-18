# Test 5: Excel workouts and weight

## 1. Columns proposed (see approval.md)
- Workouts: Date | Exercise | Type (dropdown Strength/Cardio/Mobility) | Sets/reps or details | Notes
- Weight: Date | Weight (kg)
- Scripted answer: approve as is; keep Exercise, Sets/reps or details, Notes.

## 2. What was built
- Workouts sheet: 20 data rows (all pasted workouts) + 20 blank formatted rows. Type dropdown with 3 colors. Summary: Total workouts (COUNTA of Exercise). Bar chart "Workouts by type" with a breakdown table (COUNTIF).
- Weight sheet: 7 data rows + 20 blank rows. Summary: Weigh-ins, Average, Lowest, Highest. Line chart "Weight over time (kg)" (Date vs Weight).
- Header Light Orange 2 (#F9CB9C), borders, freeze panes, filter, wrapped text, dates as yyyy-mm-dd; verified by reloading with openpyxl.
- Pasted data was split by me: "5k run - 27:40, felt strong..." became details "27:40" and note "Felt strong in the last km"; Type was inferred by me (Strength/Cardio/Mobility) from exercise names.

## 3. Output
C:\Users\senth\ai-agent-workflows\evals\create-spreadsheet\results\test-5-excel-workouts-and-weight\Workouts and Weight.xlsx (spec.json in same folder)

## 4. Skill feedback
- Line chart range runs to the last blank row (row 28 on Weight), so the chart includes 20 empty points; the line will look squashed at the left and dates may show as serial numbers or text categories. Not visually verified (no Excel/render step in the skill). Suggest: chart range to data rows only, or open-ended note, plus a date axis format.
- "number" format is "#,##0.##": a whole value like 71.0 displays as "71." in Excel. Weight needs a one-decimal format; the spec has no custom format option (workaround: none, accepted).
- Currency format hard-coded to "$"; irrelevant here but not configurable.
- Step 2 says to ask via AskUserQuestion with Yes/No for confident columns AND multi-select for unsure ones; unclear whether to do both in one turn. I wrote both questions. Multi-select of "Exercise, Sets/reps or details, Notes, Type" is what the scripted answer matched.
- Skill does not say how to split free-text pasted lines into Exercise vs details vs notes, or whether to infer a Type column; Type was my judgment call ("fewest columns" vs "category dropdown" tension).
- Summary only supports one column per entry and no per-sheet chart for a categorical count when "value" omitted (worked, but the column label becomes "Count"). Fine.
- Skill requires 'pip install openpyxl' and a relative script path "scripts/build_xlsx.py"; had to use the absolute path since cwd is not the skill folder. Clarify the path resolution.
- "Save the .xlsx in the user's current folder": overridden by eval; no ambiguity otherwise. No instruction on output filename (I used "Workouts and Weight.xlsx").
- The summary label column G width gets overridden to label width (16) while the chart's breakdown table shares that column; fine.
