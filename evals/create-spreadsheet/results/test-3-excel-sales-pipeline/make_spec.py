import csv, json
src = r"C:\Users\senth\ai-agent-workflows\evals\create-spreadsheet\fixtures\test-3-pipeline.csv"
rows = []
for r in csv.DictReader(open(src, encoding="utf-8")):
    rows.append([r["Deal"], r["Company"], r["Owner"], r["Stage"], int(r["Deal value (USD)"]),
                 float(r["Win probability"].rstrip("%")) / 100, r["Expected close"], r["Next step"]])
spec = {"sheets": [{"name": "Q4 Pipeline",
  "columns": [{"header": "Deal"}, {"header": "Company"},
   {"header": "Owner", "options": ["Maya Chen", "Tom Becker", "Luis Ortega", "Priya Nair"]},
   {"header": "Stage", "options": ["Prospecting", "Qualified", "Proposal", "Negotiation", "Closed Won", "Closed Lost"]},
   {"header": "Deal value (USD)", "type": "currency"}, {"header": "Win probability", "type": "percent"},
   {"header": "Expected close", "type": "date"},
   {"header": "Next step", "options": ["Security questionnaire", "Schedule demo", "Send proposal", "Follow up Friday", "Legal review", "Awaiting signature", "Intro call with CFO"]}],
  "rows": rows,
  "summary": [{"label": "Total pipeline", "fn": "sum", "column": "Deal value (USD)"},
              {"label": "Average deal", "fn": "average", "column": "Deal value (USD)"},
              {"label": "Number of deals", "fn": "count", "column": "Deal"}],
  "chart": {"type": "bar", "title": "Deal value by stage", "group_by": "Stage", "value": "Deal value (USD)"}}]}
json.dump(spec, open(r"C:\Users\senth\ai-agent-workflows\evals\create-spreadsheet\results\test-3-excel-sales-pipeline\spec.json", "w"), indent=1)
print(len(rows))
