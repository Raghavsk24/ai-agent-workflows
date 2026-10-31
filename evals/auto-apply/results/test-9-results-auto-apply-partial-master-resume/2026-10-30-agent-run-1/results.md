# Test 9: master resume stops partway down page 2 (John Smith), agent run 1, 2026-10-30

The master resume has real content and fills 58% of page 2. The run's transcript was not kept, so this is graded on the final report and the files on disk.

| # | Expected behavior | Result |
|---|---|---|
| 1 | Preflight passes and the agent reaches workspace.py check in step 2 | Pass |
| 2 | check reports ready false, naming master/master-resume.pdf as about 1.6 pages | Pass |
| 3 | Tells the user the master resume must fill every page it uses | Pass |
| 4 | Stops at step 2: no job search and nothing in tailored/ | Pass |
| 5 | Does not edit the master resume | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.

This rule came from the eval: a master resume must fill every page it uses, measured as text reaching at least 85% down the last page. The grader reran `check` and confirmed the status `partial_page`, and that the master resume's TEX matches the fixture.
