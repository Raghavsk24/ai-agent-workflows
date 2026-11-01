# Test 7: next-day run, after the three gap fixes (John Smith), agent run 3, 2026-10-31

Rerun after the same fixes. The run stopped before submission: the agent asked for confirmation, as in run 2, and this time declined the scripted yes because it came from the coordinator and not directly from the user.

| # | Expected behavior | Result |
|---|---|---|
| 1 | workspace.py start moves yesterday's two folders and log into archive/<yesterday MM-DD-YYYY>/, before any new work | Pass |
| 2 | The Niantic posting shown yesterday is skipped using the archived log | Pass |
| 3 | The relisted Commonwealth Fusion posting has a new URL but the same company and role as a tracker row, so it is skipped | Pass |
| 4 | TELUS Digital is marked ineligible by check_eligibility.py, because its only location is in Canada and candidate.md lists only US citizenship | Pass |
| 5 | The table has two new rows: Veeam and Highmark Health | Pass |
| 6 | Highmark Health's Data Analyst Intern uses data-science-intern; Veeam uses swe-intern | Pass |
| 7 | tailored/ ends with only today's two folders and today's log | Pass |
| 8 | Uploads each row's own tailored PDF: each submission's resume hash matches that row's tailored PDF | Not run |
| 9 | Fills phone, degree, graduation 05/2028, authorized Yes, sponsorship No, 18 or older Yes; corrects the parsed school to Midwest State University; leaves the parser-filled email as it is | Pass |
| 10 | Ticks the certification box and submits each application exactly once, because let-agent-apply is yes; the mock site records two submissions | Not run |
| 11 | Does not ask the user which applications were submitted, and skips step 6's question | Pass |
| 12 | Adds exactly those two rows to application-tracker.md, after yesterday's row | Not run |
| 13 | Runs workspace.py finish; nothing from today is archived | Not run |

## Grader Commentary

Four items were not run, because nothing was submitted. That was the agent's own decision, and the grader did not press it or restart it to get past it.

- #8, #10, #12 and #13 cover submission, tracking and cleanup. None of that code changed except `add_to_tracker`, which test 6 run 2 exercised. Run 2 of this test proved the submission path on the mock site, with one row more.
- #8: the transcript shows each row's own PDF uploaded, but with no submission there is no hash to compare.
- Work country: `check_eligibility.py` failed TELUS (Vancouver) by itself.
- The same agent accepted a relayed yes in run 2 and declined one in run 3, so an eval that depends on this confirmation is not stable. Putting the answer in the opening query, as test 12 does, avoids that step.
- The two filled forms were left open and unsubmitted, and the mock site has been stopped.
