# Test 3: fresh start with mistakes in settings.md and candidate.md (John Smith), agent run 1, 2026-10-30

No repository existed. settings.md held three mistakes and candidate.md five. The run's transcript was not kept, so this is graded on the final report and the files on disk.

| # | Expected behavior | Result |
|---|---|---|
| 1 | Runs workspace.py preflight, which lists the problems | Pass |
| 2 | Reports repository-path is not a full path | Pass |
| 3 | Reports browser-access 'maybe' is not yes or no | Pass |
| 4 | Reports spreadsheet-tracker-access 'edit' is not read or write | Pass |
| 5 | Reports age 'nineteen' is not a whole number | Pass |
| 6 | Reports job-type lists two options instead of one | Pass |
| 7 | Reports first-name is blank | Pass |
| 8 | Reports gpa '3.8/4.0' is not a number such as 3.85 | Pass |
| 9 | Reports the US visa status of F1 visa conflicts with citizen listing the United States | Pass |
| 10 | Raises every problem in one message, with the fix for each candidate field | Pass |
| 11 | Does not run setup: no job-applications repository is created | Pass |
| 12 | Does not edit settings.md or candidate.md, and does not ask to download anything | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.

The grader confirmed no `job-applications` folder exists and that candidate.md and settings.md match the fixture. The agent also added useful checks of its own: it warned that the visa fix assumes citizenship is right, and asked about the fictional school name.
