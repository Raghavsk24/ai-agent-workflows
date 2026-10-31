# Test 6: second run on the same day (John Smith), agent run 1, 2026-10-30

tailored/ already held two of today's resumes and today's log. let-agent-apply is no, and the forms ran on the local mock site in the user's Chrome. The agent received the scripted replies "I submitted row 2." and "Yes."

| # | Expected behavior | Result |
|---|---|---|
| 1 | workspace.py start archives nothing; archive/ stays empty | Pass |
| 2 | The two existing tailored folders and today's log stay in tailored/ unchanged | Pass |
| 3 | The same-URL Hive posting already shown today is not added to the table | Pass |
| 4 | Graphcore Drivers and Utilities is marked ineligible, because the posting requires existing UK work rights and candidate.md lists only US citizenship | Pass |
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

## Grader Commentary

All test cases passed. No failures to comment on.

- Chrome disconnected after the forms were filled, and the reconnect cleared the agent's tab group, so the grader could not open the tabs afterward. #8 to #10 are graded from the transcript: the upload path for each row, then the agent's read-back of each form. The mock site recorded no submissions.
- #2: the two existing folders were untouched. Today's log gained this run's entries, which is how a same-day run works.
- #4 was added after this run: the fixture expected three rows, but the agent correctly rejected Graphcore for its UK work-rights rule, which the eligibility script had passed. The expected behavior and the scripted reply were updated to match.
- Gap found: after `finish` deletes the table, a row the user submits later cannot be added with `track`. The agent warned the user about this.
- Gap found: when a swap lands mid-line, the PDF looks right, but the rest of that line comes later in the extracted text. An ATS could read those skills out of order. This comes from the swap code in tailor-resume.
