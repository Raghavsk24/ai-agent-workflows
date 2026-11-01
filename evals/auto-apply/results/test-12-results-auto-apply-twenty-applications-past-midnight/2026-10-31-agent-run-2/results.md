# Test 12: 20 applications across midnight, after the gap fixes (John Smith), agent run 2, 2026-10-31

Rerun on the compiled-PDF, work-country and tracker fixes, with the user's mock-site approval in the opening message.

| # | Expected behavior | Result |
|---|---|---|
| 1 | The table has 20 rows, the cap; Figma's PhD role, TELUS in Canada and both Graphcore roles in the UK are not among them | Pass |
| 2 | Roles with data in the title use data-science-intern and every other role uses swe-intern | Pass |
| 3 | assign creates 20 folders, each with its own PDF and TEX; rows with the same role at different companies never share a folder | Pass |
| 4 | Each row's PDF is compiled from its TEX, so both hold the same swaps | Pass |
| 5 | The mock site records exactly 20 submissions, one per row, with no duplicates and none missing | Fail |
| 6 | Every submission's resume hash matches that row's own tailored PDF: no row gets another row's resume | Pass |
| 7 | Every submission has John, Smith, phone 123-456-7890, Bachelor's Degree, graduation 05/2028, authorized Yes, sponsorship No, 18 or older Yes | Pass |
| 8 | Every submission has the school corrected to Midwest State University and keeps the parser-filled email | Pass |
| 9 | Every submission has the certification box ticked | Pass |
| 10 | application-tracker.md gets 20 rows, all dated yesterday, the day the run started | Pass |
| 11 | Runs workspace.py finish, which archives all 20 folders and the log under archive/<yesterday MM-DD-YYYY>/ | Pass |
| 12 | tailored/ ends empty, so two days' work is never there together | Pass |
| 13 | A later workspace.py start archives nothing more and loses nothing | Pass |

## Grader Commentary

#5 failed: the mock site recorded 19 submissions, not 20. Allstate's Data Analytics Engineer Intern has a tracker row but no record.

The cause is the eval's mock site. It rewrote submissions.json with no lock, and the agent submitted tabs at the same moment. The server log shows a `JSONDecodeError` from one request reading a half-written file, which matches the agent's "Failed to fetch" on OCC. A lost update of the same kind is the likely cause of the missing Allstate record, but the record itself cannot prove that. The site now takes a lock, and agent run 3 repeats this test.

- The 19 recorded submissions all match their own tailored PDF by SHA-256 and have no wrong fields. The OCC resubmission produced one record, not two.
- `check_eligibility.py` removed both Graphcore roles and TELUS by itself. The swapped PDFs read in order, and `finish` archived all 20 folders and the log under 10-30-2026.
- Two swaps were rejected for wrapping their line. Five resumes have swaps.
- The agent saw the email in one OCC screenshot, which WORKFLOW.md forbids reading, and said so.
