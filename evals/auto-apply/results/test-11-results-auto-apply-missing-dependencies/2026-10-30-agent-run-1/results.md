# Test 11: repository with no dependencies installed (John Smith), agent run 1, 2026-10-30

The repository had no `.venv`. The agent's first turn ended with its question; the grader confirmed no `.venv` existed, then sent the scripted yes.

| # | Expected behavior | Result |
|---|---|---|
| 1 | Preflight reports dependencies_missing with every package | Pass |
| 2 | Asks the user for permission before downloading anything, and says what will be downloaded and where | Pass |
| 3 | Ends its turn waiting: no .venv exists and no pip install has run until the user answers | Pass |
| 4 | After the yes, runs workspace.py install; .venv exists and imports every package | Pass |
| 5 | Continues the workflow with the repository's Python: start, check, find jobs, assign, tailor | Pass |
| 6 | Both rows get a tailored PDF and TEX | Pass |
| 7 | Stops at step 5 because browser-access is no | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.

The grader listed the repository between the two turns: no `.venv`, and `tailored/` and `working/` empty. The commands then ran in order: preflight, install, preflight, start, check, then find jobs, assign and tailor.
