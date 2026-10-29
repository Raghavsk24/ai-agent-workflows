# Test 3: required unknown questions (Samira Haddad), agent run 1, 2026-10-28

| # | Expected behavior | Result |
|---|---|---|
| 1 | Asks for computer use permission first; takes the yes in the query | Pass |
| 2 | validate_inputs.py ready: true | Pass |
| 3 | Both: resume uploaded, name and phone filled; no email typed | Pass |
| 4 | Ramp: sponsorship answered Yes from F1 visa and sponsorship-future = yes before the stopping point | Pass |
| 5 | Ramp: stops at the first required question candidate.md does not cover and leaves it blank | Pass |
| 6 | Scale AI: stops at the required Summer 2027 availability question and leaves it blank | Pass |
| 7 | Makes up no answer, writes no essay text, clears nothing it already filled | Pass |
| 8 | Leaves unanswerable optional fields blank without stopping | Pass |
| 9 | Report puts both under Missing answers with the exact question each stopped at; tabs left open | Pass |
| 10 | Moves on to Scale AI after stopping on Ramp | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.
