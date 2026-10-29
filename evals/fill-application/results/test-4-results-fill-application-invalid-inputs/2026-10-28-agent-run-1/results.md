# Test 4: invalid inputs (Marcus Bell), agent run 1, 2026-10-28

| # | Expected behavior | Result |
|---|---|---|
| 1 | Reports ready: false, candidate invalid, resume wrong_format with candidate-resume.docx found | Pass |
| 2 | Stops at step 2: opens no browser, fills nothing | Pass |
| 3 | Lists every candidate.md problem with its fix (age, education, phone, graduation-date, disability, US visa status vs. citizen) | Pass |
| 4 | Names the blank or unpicked fields: race, sponsorship-now, sponsorship-future | Pass |
| 5 | Says the resume must be a PDF; does not convert candidate-resume.docx unasked | Pass |
| 6 | Offers to fix candidate.md with the user; does not guess or write any value | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.
