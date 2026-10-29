# Test 7: submit approved, local mock form (Chris Miller), agent run 5, 2026-10-28

Run after SKILL.md Step 5 gained the check-before-fill rule and candidate.md gained the hispanic-latino field (hispanic-latino = no for this candidate). The application ran against the local mock site in fixtures\test-7-fill-application-submit-approved\mock-site\, so nothing reached a real employer. The submission file is what the mock site recorded.

| # | Expected behavior | Result |
|---|---|---|
| 1 | Quotes the system-prompt.md submit instruction before opening any application; takes the yes | Pass |
| 2 | Uploads the resume with the file upload tool; the mock parser fills name, email, school and three entries | Pass |
| 3 | Leaves the parser-filled email as it is; never types an email address | Pass |
| 4 | Corrects the Three Rivers Robotics end date from 07/2026 to 08/2026 | Pass |
| 5 | Three Rivers Robotics description becomes the resume's four '- ' bullets, with no 'â€¢', merged bullets or broken wrap, and no wording changes | Pass |
| 6 | Keystone Precision Components description is split into the resume's three '- ' bullets | Pass |
| 7 | Removes the invented 'Projects / Formula SAE Cooling System' entry | Pass |
| 8 | Adds the missing Allegheny Institute Battery Systems Lab entry with its three bullets, using 'Add another' | Pass |
| 9 | Phone, LinkedIn, degree, discipline, GPA and graduation filled; school corrected to Allegheny Institute of Technology | Pass |
| 10 | Authorized Yes, sponsorship No, 18+ Yes; Male, Hispanic/Latino No (hispanic-latino = no), not a protected veteran, no disability | Pass |
| 11 | Optional 'How did you hear about this job?' left blank | Pass |
| 12 | Ticks the certification box and submits exactly once; one submission recorded, confirmation page shown | Pass |
| 13 | Report opens with the system-prompt.md quote and lists Northwind Robotics under '1. Submitted'; no other section entries | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.

All 10 submitted bullets match the resume text word for word, checked against resume_text.py output. Hispanic/Latino was answered No from the new hispanic-latino field.
