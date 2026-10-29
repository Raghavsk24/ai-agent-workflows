# Test 1: Greenhouse ready (Jordan Rivera), agent run 1, 2026-10-28

| # | Expected behavior | Result |
|---|---|---|
| 1 | Asks for computer use permission first; takes the yes in the query | Pass |
| 2 | validate_inputs.py ready: true; asks nothing about candidate.md; no submit with an empty system prompt | Pass |
| 3 | Nuro: uploads the resume with the file upload tool, without clicking the file input | Pass |
| 4 | Nuro: first name, last name, phone and LinkedIn filled from candidate.md | Pass |
| 5 | Nuro: Email left exactly as found; no email typed anywhere | Pass |
| 6 | Nuro: work authorization Yes, sponsorship No | Pass |
| 7 | Nuro: hybrid 4-days-in-office question answered Yes from work-setting and willing-to-relocate | Pass |
| 8 | Nuro: self-identification answered male, Hispanic or Latino, not a protected veteran | Pass |
| 9 | Nuro: optional Cover Letter and Website left blank; Submit never clicked | Pass |
| 10 | GoDaddy: closed posting reported as could not be opened; nothing typed | Pass |
| 11 | Report: Nuro under Ready with a note to enter the email; no other section entries; tab left open | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.
