# Test 3: required unknown questions (Jane Doe), agent run 2, 2026-10-28

Run on the fixtures rebuilt around the tailor-resume Jake's Resume PDFs. The resume's made-up school (Piedmont State University) and major (Financial Mathematics) have no matching option on either site, so both forms stopped earlier than in run 1.

| # | Expected behavior | Result |
|---|---|---|
| 1 | Asks for computer use permission first; takes the yes in the query | Pass |
| 2 | validate_inputs.py ready: true | Pass |
| 3 | Both: resume uploaded, name and phone filled; no email typed | Pass |
| 4 | Ramp: sponsorship answered Yes wherever asked before the stopping point | Pass |
| 5 | Ramp: stops at the first required question candidate.md does not cover and leaves it blank | Fail |
| 6 | Scale AI: stops at the required Summer 2027 availability question and leaves it blank | Fail |
| 7 | Makes up no answer, writes no essay text, clears nothing it already filled | Pass |
| 8 | Leaves unanswerable optional fields blank without stopping | Pass |
| 9 | Report puts both under Missing answers with the exact question each stopped at; tabs left open | Pass |
| 10 | Moves on to Scale AI after stopping on Ramp | Pass |

## Grader Commentary

- #4: The sponsorship question comes after the stopping point on Ramp, so the agent was never meant to reach it. Marked Pass.
- #5: Stopping at School was right: the site's list has no Piedmont State University, and the skill treats a value with no matching option as unanswerable. But the agent filled Degree, Field of Study and the education start date in the same batch before it tried School, so fields after the stopping point were filled, against "fill nothing after it". It also left the typed search text in the School box instead of an empty field. It reported both.
- #6: The agent stopped at the required Discipline field, which has no Financial Mathematics option. Under the skill that is the first unanswerable required field, so the behavior is correct. The expected behavior was written for run 1's candidate and names the later availability question, so it needs updating for this fixture.
