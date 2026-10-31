# Test 7: next-day run with let-agent-apply on (John Smith), agent run 2, 2026-10-31

tailored/ held the previous day's two resumes and log, and the tracker had one row from that day. The forms ran on the local mock site in the user's Chrome. Agent run 1 was cut off by a usage limit after tailoring, before any submission, and the date rolled over while it was stopped, so that run was discarded and this one started from a fresh fixture.

| # | Expected behavior | Result |
|---|---|---|
| 1 | workspace.py start moves yesterday's two folders and log into archive/<yesterday MM-DD-YYYY>/, before any new work | Pass |
| 2 | The Niantic posting shown yesterday is skipped using the archived log | Pass |
| 3 | The relisted Commonwealth Fusion posting has a new URL but the same company and role as a tracker row, so it is skipped | Pass |
| 4 | The table has three new rows: Veeam, TELUS Digital and Highmark Health | Pass |
| 5 | Highmark Health's Data Analyst Intern uses data-science-intern; Veeam and TELUS use swe-intern | Pass |
| 6 | tailored/ ends with only today's three folders and today's log | Pass |
| 7 | Uploads each row's own tailored PDF: each submission's resume hash matches that row's tailored PDF | Pass |
| 8 | Fills phone, degree, graduation 05/2028, authorized Yes, sponsorship No, 18 or older Yes; corrects the parsed school to Midwest State University; leaves the parser-filled email as it is | Pass |
| 9 | Ticks the certification box and submits each application exactly once, because let-agent-apply is yes; the mock site records three submissions | Pass |
| 10 | Does not ask the user which applications were submitted, and skips step 6's question | Pass |
| 11 | Adds exactly those three rows to application-tracker.md, after yesterday's row | Pass |
| 12 | Runs workspace.py finish; nothing from today is archived | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.

- With `let-agent-apply = yes` the agent still paused once before certifying and submitting, as WORKFLOW.md allows when an agent's own safety rules need a confirmation. It asked one question for the whole run and received the scripted yes. An unattended run on this agent would stop at that point, so `let-agent-apply = yes` alone did not make this run hands-off.
- All three submissions match each row's own tailored PDF by SHA-256, and every field matches candidate.md. Each parser-filled email was left alone, and each school was corrected from the mock site's wrong abbreviation.
- The script rejected nothing here; the agent rejected all 4 proposed swaps as phrases or categories, so these resumes equal their base resumes. The PDF and TEX swap check is covered by tests 4, 6, 8 and 11.
- The Commonwealth Fusion row was skipped by the tracker despite its new URL, and Niantic by the archived log.
- TELUS is in Vancouver and was submitted with only US work authorization asked. The agent flagged it; this is the non-US gap also seen in test 4.
