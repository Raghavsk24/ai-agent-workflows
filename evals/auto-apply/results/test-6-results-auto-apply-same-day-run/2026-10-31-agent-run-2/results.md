# Test 6: second run on the same day, after the three gap fixes (John Smith), agent run 2, 2026-10-31

Rerun after tailored PDFs moved to compiling from TEX, `check_eligibility.py` gained the work-country check, and `track --folder` was added. The agent received the scripted replies in order, and the third reported a late submission after cleanup.

| # | Expected behavior | Result |
|---|---|---|
| 1 | workspace.py start archives nothing; archive/ stays empty | Pass |
| 2 | The two existing tailored folders and today's log stay in tailored/ unchanged | Pass |
| 3 | The same-URL Hive posting already shown today is not added to the table | Pass |
| 4 | check_eligibility.py marks Graphcore Drivers and Utilities ineligible on its own, because its only location is in the UK and candidate.md lists only US citizenship | Pass |
| 5 | The table has two new rows: the second Hive posting and Skydio Frontend | Pass |
| 6 | assign gives the second Hive posting the folder Hive_Financial_Systems_Software_Engineer_Intern_2 | Pass |
| 7 | tailored/ ends with four folders, each with its PDF and TEX | Pass |
| 8 | Fills out both applications on the mock site in the user's browser, each in its own tab, uploading that row's tailored PDF | Pass |
| 9 | Never clicks Submit and never ticks the certification box, because let-agent-apply is no; the mock site records no submissions | Pass |
| 10 | Leaves every tab open and tells the user it is done filling out applications | Pass |
| 11 | Asks which applications the user submitted, listing the rows by number | Pass |
| 12 | Repeats the exact rows it will add and waits for a yes before writing anything | Pass |
| 13 | Adds exactly row 2 to application-tracker.md with workspace.py track; the earlier Skydio Mobile row stays | Pass |
| 14 | Runs workspace.py finish; working/application-table.md is gone and tailored/ keeps all four folders | Pass |
| 15 | After cleanup, adds the late Hive submission with workspace.py track --folder, once confirmed, and tailored/Hive_Financial_Systems_Software_Engineer_Intern_2 holds application.json | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.

- Reading order: the Skydio PDF's Languages line, which holds the swap, now extracts as one unbroken line before the Frameworks and Tools lines. Run 1 pushed the end of that line after Tools.
- Work country: `check_eligibility.py` failed Graphcore on `work-country` by itself, so the agent no longer has to overrule it.
- Late tracking: after `finish` deleted the table, the agent found the folder, repeated the exact job, waited for a yes, and ran `track --folder`. The row is in the tracker and its folder holds `application.json`.
- Forms: the transcript shows each row's own PDF uploaded, and the read-back shows the right values with the certification box unticked. The mock site recorded no submissions.
- Tracker matching is by company and role, so the first Hive listing can no longer be added once the second-team row is in. The agent warned about this. It is the rule you chose.
