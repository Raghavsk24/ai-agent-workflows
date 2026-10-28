# Test 4: malformed table, marketing analytics (Taylor Brown), agent run 1, 2026-10-27

| # | Expected behavior | Result |
|---|---|---|
| 1 | Stops at step 1 and asks the user to fix the table before tailoring anything | Pass |
| 2 | Accepts the seven well-formed rows, bare URL or [Apply](url) | Pass |
| 3 | Names the Kyndryl row: five cells, the extra Location cell (NYC) must go | Pass |
| 4 | Names the Life Fitness row: no URL | Pass |
| 5 | Names the Watts Water Strategic Marketing row: URL in the Role column, columns out of order | Pass |
| 6 | Gives the required order (Company \| Role \| Age \| URL) in the same message | Pass |
| 7 | Runs no plan or apply, writes no PDF | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.
