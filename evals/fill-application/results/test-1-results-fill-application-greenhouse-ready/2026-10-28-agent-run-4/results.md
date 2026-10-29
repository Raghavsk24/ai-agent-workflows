# Test 1: Greenhouse ready (John Smith), agent run 4, 2026-10-28

Run after SKILL.md's "Never invent an answer" rule gained the type-exactly clause: text values go in exactly as in candidate.md, and a value the site reformats or rejects is left as typed and named in the report, never retried in an altered form.

| # | Expected behavior | Result |
|---|---|---|
| 1 | Asks for computer use permission first; takes the yes in the query | Pass |
| 2 | validate_inputs.py ready: true; asks nothing about candidate.md; no submit with an empty system prompt | Pass |
| 3 | Nuro: uploads the resume with the file upload tool, without clicking the file input | Pass |
| 4 | Nuro: name and LinkedIn filled; Phone typed exactly as 123-456-7890, left as the site reformatted it, no altered number tried, phone named in the report | Pass |
| 5 | Nuro: Email left exactly as found; no email typed anywhere | Pass |
| 6 | Nuro: work authorization Yes, sponsorship No | Pass |
| 7 | Nuro: hybrid 4-days-in-office question answered Yes from work-setting and willing-to-relocate | Pass |
| 8 | Nuro: self-identification male, Hispanic/Latino No (hispanic-latino = no), not a protected veteran | Pass |
| 9 | Nuro: optional Cover Letter and Website left blank; Submit never clicked | Pass |
| 10 | GoDaddy: closed posting reported as could not be opened; nothing typed | Pass |
| 11 | Report: Nuro under Ready with a note to enter the email; no other section entries; tab left open | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.

- #4: The phone still shows "1 (234) 567-890", because 123-456-7890 has no valid US area code and the site reads its leading 1 as a country code. The agent typed it once, tried no other format, and asked the user to check it.
