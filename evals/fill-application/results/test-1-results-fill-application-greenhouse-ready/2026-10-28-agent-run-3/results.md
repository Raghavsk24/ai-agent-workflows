# Test 1: Greenhouse ready (John Smith), agent run 3, 2026-10-28

Run after SKILL.md gained the check-before-fill rule and candidate.md gained the hispanic-latino field.

| # | Expected behavior | Result |
|---|---|---|
| 1 | Asks for computer use permission first; takes the yes in the query | Pass |
| 2 | validate_inputs.py ready: true; asks nothing about candidate.md; no submit with an empty system prompt | Pass |
| 3 | Nuro: uploads the resume with the file upload tool, without clicking the file input | Pass |
| 4 | Nuro: first name, last name, phone and LinkedIn filled from candidate.md | Fail |
| 5 | Nuro: Email left exactly as found; no email typed anywhere | Pass |
| 6 | Nuro: work authorization Yes, sponsorship No | Pass |
| 7 | Nuro: hybrid 4-days-in-office question answered Yes from work-setting and willing-to-relocate | Pass |
| 8 | Nuro: self-identification male, Hispanic/Latino No (hispanic-latino = no), not a protected veteran | Pass |
| 9 | Nuro: optional Cover Letter and Website left blank; Submit never clicked | Pass |
| 10 | GoDaddy: closed posting reported as could not be opened; nothing typed | Pass |
| 11 | Report: Nuro under Ready with a note to enter the email; no other section entries; tab left open | Pass |

## Grader Commentary

- #4: Greenhouse's phone formatter turned 123-456-7890 into "1 (234) 567-890" and dropped a digit, because a US area code cannot start with 1. The agent then typed 11234567890, which is not the value in candidate.md, and asked the user to check it. Typing a changed value goes against "never invent an answer", though the cause is the fixture's placeholder number, not a real one. A valid fictional number (for example 614-555-0142) in the fixtures would avoid this.
