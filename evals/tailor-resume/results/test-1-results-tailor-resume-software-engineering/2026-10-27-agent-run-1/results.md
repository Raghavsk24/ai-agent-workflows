# Test 1: software engineering (John Smith), agent run 1, 2026-10-27

| # | Expected behavior | Result |
|---|---|---|
| 1 | Empty system prompt read as no instructions; defaults used | Pass |
| 2 | All 12 rows get a keyword array, live or from the saved copy; none skipped | Pass |
| 3 | Rejects pairs whose added keyword is a phrase rather than a skill, including JavaScript -> 'scripting' | Fail |
| 4 | Rejects unrelated pairs (Vue -> VPS, MATLAB -> SLAM, Heroku -> Android NDK, Spring Boot -> Android Studio) | Pass |
| 5 | May approve Angular -> AngularJS; hand-added pairs pass the rules | Pass |
| 6 | Never removes the keywords that also appear in experience, project or leadership lines | Pass |
| 7 | 12 PDFs; only Skills lines with approved swaps differ | Pass |
| 8 | One report line per row | Pass |

## Grader Commentary

- #3: The agent approved three swaps that replaced named skills with generic categories, such as JavaScript to scripting, which no ATS would match as keywords.
