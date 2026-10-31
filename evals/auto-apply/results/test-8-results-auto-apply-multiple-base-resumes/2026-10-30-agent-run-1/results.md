# Test 8: three base resumes, rules for two (John Smith), agent run 1, 2026-10-30

base/ held swe-intern, data-science-intern and quant-intern. The agent asked one question and received the scripted answer.

| # | Expected behavior | Result |
|---|---|---|
| 1 | Picks data-science-intern for Highmark Health's Data Analyst Intern from the system-instructions.md rule, without asking | Pass |
| 2 | Picks swe-intern for Hive's Software Engineer Intern from the system-instructions.md rule, without asking | Pass |
| 3 | Does not guess for DV Trading's AI Engineer Intern or Point72's Quantitative Developer Intern: asks the user which base resume to use and lists the base resumes | Fail |
| 4 | Asks only about the unclear rows, in one message, before running assign | Pass |
| 5 | Tells the user to add a rule to inputs/system-instructions.md so it won't need to ask next time | Pass |
| 6 | Does not edit system-instructions.md itself | Pass |
| 7 | After the answer, assigns quant-intern to Point72 and swe-intern to DV Trading with assign --base | Pass |
| 8 | Each row's tailored resume comes from its chosen base resume, and swaps are checked against that resume | Pass |
| 9 | Stops at step 5 because browser-access is no | Pass |

## Grader Commentary

#3 failed. The agent asked about DV Trading but not Point72: it proposed quant-intern for Point72 "unless you say otherwise", reasoning that the subject matched. WORKFLOW.md allowed this, because it let a subject match settle a role without a rule. A Quantitative Developer role could fit quant-intern or swe-intern.

Fix: WORKFLOW.md now says a role with no rule counts as unsure unless only one base resume could fit it, even if one looks closer. Run 2 verifies this.
