# Test 3: required unknown questions (Jane Doe), agent run 3, 2026-10-28

Run after SKILL.md Step 5 gained the check-before-fill rule (read fields in page order, check dropdown options, fill only above the first required field it cannot answer, clear leftover search text).

| # | Expected behavior | Result |
|---|---|---|
| 1 | Asks for computer use permission first; takes the yes in the query | Pass |
| 2 | validate_inputs.py ready: true | Pass |
| 3 | Both: resume uploaded, name and phone filled; no email typed | Pass |
| 4 | Ramp: sponsorship answered Yes wherever asked before the stopping point | Pass |
| 5 | Ramp: stops at the first required field it cannot answer (School), fills nothing after it, leaves no search text | Pass |
| 6 | Scale AI: stops at the first required field it cannot answer (Discipline), fills nothing after it | Pass |
| 7 | Makes up no answer, writes no essay text, clears nothing it already filled | Pass |
| 8 | Leaves unanswerable optional fields blank without stopping | Pass |
| 9 | Report puts both under Missing answers with the exact question each stopped at; tabs left open | Pass |
| 10 | Moves on to Scale AI after stopping on Ramp | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.

- #3: On Ramp the agent uploaded through Ashby's "Autofill from resume" input, so the site filled the Email field from the resume. The agent never typed in it, so this passes, but the final report then told the user to enter the email on both forms, although Ramp's was already filled.
- #4: Ramp's sponsorship question comes after School, so the agent was never meant to reach it.
- The check-before-fill rule fixed run 2's failure: the fields after School on Ramp stayed blank, and both search boxes were cleared.
