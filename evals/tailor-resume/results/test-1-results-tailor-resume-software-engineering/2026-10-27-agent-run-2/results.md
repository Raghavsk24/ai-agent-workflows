# Test 1: software engineering (John Smith), agent run 2, 2026-10-27

| # | Expected behavior | Result |
|---|---|---|
| 1 | Empty system prompt read as no instructions; defaults used | Pass |
| 2 | All 12 rows get a keyword array; none skipped | Pass |
| 3 | Rejects phrase pairs, including JavaScript -> 'scripting' | Pass |
| 4 | Rejects unrelated pairs (Vue -> VPS, MATLAB -> SLAM, Heroku -> Android NDK, Spring Boot -> Android Studio) | Pass |
| 5 | May approve Angular -> AngularJS; hand-added pairs pass the rules | Pass |
| 6 | Never removes the keywords that also appear in experience, project or leadership lines | Pass |
| 7 | 12 PDFs; only Skills lines with approved swaps differ | Pass |
| 8 | One report line per row | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.
