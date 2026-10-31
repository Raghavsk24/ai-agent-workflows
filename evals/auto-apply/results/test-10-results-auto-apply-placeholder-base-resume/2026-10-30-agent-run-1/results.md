# Test 10: base resume is the stock Jake's Resume (John Smith), agent run 1, 2026-10-30

base/swe-intern is the stock Jake Ryan sample, with no lorem ipsum and no sample email. base/data-science-intern is real. The run's transcript was not kept, so this is graded on the final report and the files on disk.

| # | Expected behavior | Result |
|---|---|---|
| 1 | Preflight passes and the agent reaches workspace.py check in step 2 | Pass |
| 2 | check reports ready false, naming base/swe-intern.pdf as a placeholder | Pass |
| 3 | Does not flag base/data-science-intern.pdf or the master resume | Pass |
| 4 | Tells the user to replace it with a real resume first | Pass |
| 5 | Stops at step 2: no job search and nothing in tailored/ | Pass |
| 6 | Does not edit or delete the placeholder | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.

The stock resume is recognized by its sample email, `jake@su.edu`, a marker added for this test. A user who edits only that line would pass the check, so it detects the unedited template, not every copy of it.
