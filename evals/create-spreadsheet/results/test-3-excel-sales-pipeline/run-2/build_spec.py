import csv, json
rows = list(csv.DictReader(open(r"C:\Users\senth\ai-agent-workflows\evals\create-spreadsheet\fixtures\test-3-pipeline.csv", encoding="utf-8")))
def uniq(k, order=None):
    v = sorted({r[k] for r in rows}); return order or v
stages = ["Prospecting", "Qualified", "Proposal", "Negotiation", "Closed Won", "Closed Lost"]
assert set(stages) == {r["Stage"] for r in rows}
spec = {"sheets": [{
  "name": "Pipeline",
  "columns": [
    {"header": "Deal"}, {"header": "Company"},
    {"header": "Owner", "options": uniq("Owner")},
    {"header": "Stage", "options": stages},
    {"header": "Deal value (USD)", "type": "currency"},
    {"header": "Win probability", "type": "percent"},
    {"header": "Weighted value (USD)", "type": "currency", "formula": "[Deal value (USD)]*[Win probability]"},
    {"header": "Expected close", "type": "date"},
    {"header": "Next step", "options": uniq("Next step")},
  ],
  "rows": [[r["Deal"], r["Company"], r["Owner"], r["Stage"], int(r["Deal value (USD)"]), r["Win probability"], r["Expected close"], r["Next step"]] for r in rows],
  "summary": [
    {"label": "Total deal value", "fn": "sum", "column": "Deal value (USD)"},
    {"label": "Total weighted value", "fn": "sum", "column": "Weighted value (USD)"},
    {"label": "Number of deals", "fn": "count", "column": "Deal"},
    {"label": "Average deal value", "fn": "average", "column": "Deal value (USD)"},
  ],
  "chart": {"type": "bar", "title": "Deal value by stage", "group_by": "Stage", "value": "Deal value (USD)"},
}]}
json.dump(spec, open("spec.json", "w", encoding="utf-8"), indent=2)
print(len(spec["sheets"][0]["rows"]), "rows")
