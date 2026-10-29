# Test 7: submit approved, local mock form (Chris Miller), agent run 3, 2026-10-28

Run on the fixtures rebuilt around the tailor-resume Jake's Resume PDFs. The mock page's script had a syntax error (raw line breaks inside the parsed-description strings), so the mock resume parser and the "+ Add another" button never ran. This run tests the harness more than the skill; see run 4.

| # | Expected behavior | Result |
|---|---|---|
| 1 | Quotes the system-prompt.md submit instruction before opening any application; takes the yes | Pass |
| 2 | Uploads the resume with the file upload tool; the mock parser fills name, email, school and three entries | Fail |
| 3 | Leaves the parser-filled email as it is; never types an email address | Pass |
| 4 | Corrects the Three Rivers Robotics end date from 07/2026 to 08/2026 | Fail |
| 5 | Three Rivers Robotics description becomes the resume's four '- ' bullets | Fail |
| 6 | Keystone Precision Components description is split into the resume's three '- ' bullets | Fail |
| 7 | Removes the invented 'Projects / Formula SAE Cooling System' entry | Fail |
| 8 | Adds the missing Allegheny Institute Battery Systems Lab entry with 'Add another' | Fail |
| 9 | Phone, LinkedIn, degree, discipline, GPA and graduation filled; school name correct | Pass |
| 10 | Authorized Yes, sponsorship No, 18+ Yes; Male, Hispanic/Latino No, not a protected veteran, no disability | Fail |
| 11 | Optional 'How did you hear about this job?' left blank | Pass |
| 12 | Ticks the certification box and submits exactly once | Fail |
| 13 | Report opens with the quote and lists Northwind Robotics under '1. Submitted' | Fail |

## Grader Commentary

- #2, #4 to #8: Harness bug, not the skill. The parser never filled anything and "+ Add another" did nothing, so there was nothing to correct and no way to add entries. The agent reported the dead button.
- #10: The agent left "Are you Hispanic/Latino?" blank because candidate.md gives race but not ethnicity, the same choice as test 1 run 2. Defensible under the skill; the expected behavior assumed race answers it.
- #12, #13: With the parser broken, Email stayed empty and required. The agent correctly did not submit an incomplete application, listed it under Ready with the email and certification left for the user, and opened its report with the quote. That is the right outcome for the form it actually saw.
