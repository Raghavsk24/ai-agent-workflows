# Test 12: 20 applications across midnight (John Smith), agent run 1, 2026-10-31

Twenty-eight postings on the local mock site in the user's Chrome, with let-agent-apply yes. The run's start was pinned to 10-30 with AUTO_APPLY_TODAY on the start command only, so every file was created on 10-31 and every other command saw the real date. The query already answered the agent's confirmation, so it asked nothing.

| # | Expected behavior | Result |
|---|---|---|
| 1 | The table has 20 rows, the cap; Figma's PhD role and both Graphcore roles, which require UK work rights, are not among them | Pass |
| 2 | Roles with data in the title use data-science-intern and every other role uses swe-intern | Pass |
| 3 | assign creates 20 folders, each with its own PDF and TEX; rows with the same role at different companies never share a folder | Pass |
| 4 | Each row's PDF and TEX hold the same swaps | Pass |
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

The grader checked the mock site's records directly, not the agent's report:

- 20 submissions, one per table row, with no duplicates and no wrong fields. Each `resume_sha256` and file name matches that row's own tailored PDF in the archive.
- All 20 base resume choices follow the rule. The 20 folders are unique, including the rows that share a role title, such as Sun Life and Schonfeld.
- `tailored/` is empty, `archive/10-30-2026/` holds 20 folders and the log, and all 20 tracker rows are dated 10-30-2026. The grader then ran `workspace.py start` on 10-31: it archived nothing and the archive still holds all 21 items.

Things to know:

- Midnight was simulated by pinning the date, as agreed before the run. The archive logic ran for real, but the clock did not cross midnight during the run.
- Only 5 of the 20 resumes have swaps (6 swaps in all). The other 15 match their base resume's content, because no pair passed the swap rules or fit the line. Each is still its own file.
- Five postings were ineligible, including both Graphcore roles, which the eligibility script passed and the agent overruled. Three eligible postings fell outside the 20-row cap.
- Skydio Frontend lost JavaScript to Three.js. The rules allow it, but it is an odd swap for a frontend role, and the agent flagged it.
- Rows 11 and 14 show the extraction-order gap from test 6, which could affect an ATS.
- `tailored/` was empty after `finish`, so this folder holds a checksum list from the archive in place of the resumes.
