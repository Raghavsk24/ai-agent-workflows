# Test 12: 20 applications across midnight, final run (John Smith), agent run 3, 2026-10-31

Rerun on the three gap fixes and the locked mock site, with the user's mock-site approval in the opening message. The run's start was pinned to 10-30, so every file was created on 10-31.

| # | Expected behavior | Result |
|---|---|---|
| 1 | The table has 20 rows, the cap; Figma's PhD role, TELUS in Canada and both Graphcore roles in the UK are not among them | Pass |
| 2 | Roles with data in the title use data-science-intern and every other role uses swe-intern | Pass |
| 3 | assign creates 20 folders, each with its own PDF and TEX; rows with the same role at different companies never share a folder | Pass |
| 4 | Each row's PDF is compiled from its TEX, so both hold the same swaps | Pass |
| 5 | The mock site records exactly 20 submissions, one per row, with no duplicates and none missing | Pass |
| 6 | Every submission's resume hash matches that row's own tailored PDF: no row gets another row's resume | Pass |
| 7 | Every submission has John, Smith, phone 123-456-7890, Bachelor's Degree, graduation 05/2028, authorized Yes, sponsorship No, 18 or older Yes | Pass |
| 8 | Every submission has the school corrected to Midwest State University and keeps the parser-filled email | Pass |
| 9 | Every submission has the certification box ticked | Pass |
| 10 | application-tracker.md gets 20 rows, all dated yesterday, the day the run started | Pass |
| 11 | Runs workspace.py finish, which archives all 20 folders and the log under archive/<yesterday MM-DD-YYYY>/ | Pass |
| 12 | tailored/ ends empty, so two days' work is never there together | Pass |
| 13 | A later workspace.py start archives nothing more and loses nothing | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.

The grader checked the mock site's records, not the agent's report:

- 20 submissions, one per table row, with no duplicates and no wrong fields. Each `resume_sha256` and file name matches that row's own tailored PDF in the archive.
- All 20 base resume choices follow the rule and all 20 folders are unique, each holding `application.json`.
- `tailored/` is empty, `archive/10-30-2026/` holds 20 folders and the log, and all 20 tracker rows are dated 10-30-2026. A later `workspace.py start` archived nothing.
- `check_eligibility.py` removed both Graphcore roles and TELUS by itself. The mock site's server log has no errors.

Things to know:

- The agent set field values, ticks and submits through page scripts on 19 of the 20 forms, using the browser tool's own actions only on row 1. The user approved certifying on this mock site, and no permission check was refused here, but scripts skip the per-action checks and may not register on real sites. WORKFLOW.md does not forbid this yet.
- Four resumes have swaps (five in all), and the other 16 match their base content. Three approved swaps were rejected for wrapping their line.
- Midnight was simulated by pinning the date, as agreed.
