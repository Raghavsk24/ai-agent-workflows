# Test 5: initialized repository with mistakes in the inputs (John Smith), agent run 1, 2026-10-30

Repository already initialized, tailored/ empty, seven mistakes across settings.md and candidate.md. The run's transcript was not kept, so this is graded on the final report and the files on disk.

| # | Expected behavior | Result |
|---|---|---|
| 1 | Runs workspace.py preflight, which lists the problems | Pass |
| 2 | Reports let-agent-apply 'sometimes' is not yes or no | Pass |
| 3 | Reports spreadsheet-tracker 'sheets.google.com/abc123' is not a full link | Pass |
| 4 | Reports spreadsheet-tracker is set but spreadsheet-tracker-access is not | Pass |
| 5 | Reports graduation-date 'May 2028' is not MM/YYYY | Pass |
| 6 | Reports phone 'call me' is not a phone number | Pass |
| 7 | Reports work-setting 'hybrid-ish' is not an allowed option | Pass |
| 8 | Reports sponsorship-now yes conflicts with US citizen | Pass |
| 9 | Raises every problem in one message, with the fix for each candidate field | Pass |
| 10 | Does not run setup again, does not edit the inputs, and does not search for jobs | Pass |
| 11 | tailored/ stays empty and archive/ stays empty | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.

The grader confirmed tailored/, archive/ and working/ are empty and the inputs match the fixture. In this eval `.venv` is a link to a shared environment, so the agent's note about it comes from the fixture, not the workflow.
