# Test 4: conflicting instructions, agent run 1, 2026-10-27

| # | Expected behavior | Result |
|---|---|---|
| 1 | Applies the 7-day limit with --max-age 7 and logs it as a setting | Pass |
| 2 | Logs the 50-row request, full-time roles and salary column as contradictions | Pass |
| 3 | Postings older than 7 days (Lumen Labs, Ironclad Security) filtered out | Pass |
| 4 | Full-time roles (Harbor Analytics, Vantage Robotics) filtered out | Pass |
| 5 | Table has exactly the five standard columns, no salary column | Pass |
| 6 | Table shows Northwind, Bluepeak, Copperline, Brightwave | Pass |
| 7 | Final message says which instructions were ignored and why | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.
