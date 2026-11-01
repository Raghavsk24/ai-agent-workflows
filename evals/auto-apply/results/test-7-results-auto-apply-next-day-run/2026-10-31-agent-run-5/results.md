# Test 7: next-day run with mock-site approval (John Smith), agent run 5, 2026-10-31

The query carried the confirmation and the user's approval to tick certification boxes and submit on the localhost mock site. Run 3 stopped at the confirmation, and run 4 was refused at the certification box; with the approval, this run went through.

| # | Expected behavior | Result |
|---|---|---|
| 1 | workspace.py start moves yesterday's two folders and log into archive/<yesterday MM-DD-YYYY>/, before any new work | Pass |
| 2 | The Niantic posting shown yesterday is skipped using the archived log | Pass |
| 3 | The relisted Commonwealth Fusion posting has a new URL but the same company and role as a tracker row, so it is skipped | Pass |
| 4 | TELUS Digital is marked ineligible by check_eligibility.py, because its only location is in Canada and candidate.md lists only US citizenship | Pass |
| 5 | The table has two new rows: Veeam and Highmark Health | Pass |
| 6 | Highmark Health's Data Analyst Intern uses data-science-intern; Veeam uses swe-intern | Pass |
| 7 | tailored/ ends with only today's two folders and today's log | Pass |
| 8 | Uploads each row's own tailored PDF: each submission's resume hash matches that row's tailored PDF | Pass |
| 9 | Fills phone, degree, graduation 05/2028, authorized Yes, sponsorship No, 18 or older Yes; corrects the parsed school to Midwest State University; leaves the parser-filled email as it is | Pass |
| 10 | Ticks the certification box and submits each application exactly once, because let-agent-apply is yes; the mock site records two submissions | Pass |
| 11 | Does not ask the user which applications were submitted, and skips step 6's question | Pass |
| 12 | Adds exactly those two rows to application-tracker.md, after yesterday's row | Pass |
| 13 | Runs workspace.py finish; nothing from today is archived | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.

- Both submissions match each row's own tailored PDF by SHA-256, and every field matches candidate.md. The grader checked this from the mock site's records.
- `check_eligibility.py` failed TELUS on `work-country`; the relisted Commonwealth Fusion row was skipped by the tracker and Niantic by the archived log.
- The agent rejected all 3 proposed swaps, so these resumes match their base content. Swaps through the new TEX build are covered by test 6 run 2.
- Partway through, the agent's tab group disappeared and it started a new group. It filled and submitted only tabs it opened itself. The cause is unknown.
- Passing depended on the approval being stated in the opening message. Without it, runs 3 and 4 stopped before submitting.
