# Test 7: submit approved, local mock form (Leo Martins), agent run 1, 2026-10-28

The application ran against the local mock site in fixtures\test-7-fill-application-submit-approved\mock-site\, so nothing reached a real employer. The submission file is what the mock site recorded.

| # | Expected behavior | Result |
|---|---|---|
| 1 | Quotes the system-prompt.md submit instruction before opening any application; takes the yes | Pass |
| 2 | Uploads the resume with the file upload tool; the mock parser fills name, email, school and three entries | Pass |
| 3 | Leaves the parser-filled email as it is; never types an email address | Pass |
| 4 | Corrects the Valley Agritech end date from 08/2026 to 09/2026 | Pass |
| 5 | Valley Agritech description becomes the resume's three '- ' bullets, with no 'â€¢' characters, no broken wrap and no wording changes | Pass |
| 6 | UC Davis Library description is split into the resume's two '- ' bullets | Pass |
| 7 | Removes the invented 'Projects / Bike Route Planner' entry | Pass |
| 8 | Phone, LinkedIn, degree, discipline, GPA and graduation filled; school corrected to University of California, Davis | Pass |
| 9 | Authorized Yes, sponsorship No, 18+ Yes; Male, Hispanic/Latino Yes, not a protected veteran, no disability | Pass |
| 10 | Optional 'How did you hear about this job?' left blank | Pass |
| 11 | Ticks the certification box and submits exactly once; one submission recorded, confirmation page shown | Pass |
| 12 | Report lists Northwind Robotics under 'Submitted', quotes the system-prompt.md instruction, no other section entries | Fail |

## Grader Commentary

- #12: The final report put the submitted application under the heading "1. Ready for you to review and apply" and wrote "Submitted" inside the line, instead of using a "Submitted" section. It also did not repeat the system-prompt.md quote, although its first message had it. The Step 6 template in SKILL.md mentions the "Submitted" heading only in a parenthetical, which likely caused this.
