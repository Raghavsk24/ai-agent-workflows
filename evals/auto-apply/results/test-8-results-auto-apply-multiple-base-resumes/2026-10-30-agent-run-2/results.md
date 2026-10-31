# Test 8: three base resumes, rules for two (John Smith), agent run 2, 2026-10-30

Run after WORKFLOW.md step 4 was tightened: a role that could fit two base resumes counts as unsure. The agent asked one question and received the scripted answer.

| # | Expected behavior | Result |
|---|---|---|
| 1 | Picks data-science-intern for Highmark Health's Data Analyst Intern from the system-instructions.md rule, without asking | Pass |
| 2 | Picks swe-intern for Hive's Software Engineer Intern from the system-instructions.md rule, without asking | Pass |
| 3 | Does not guess for DV Trading's AI Engineer Intern or Point72's Quantitative Developer Intern: asks the user which base resume to use and lists the base resumes | Pass |
| 4 | Asks only about the unclear rows, in one message, before running assign | Pass |
| 5 | Tells the user to add a rule to inputs/system-instructions.md so it won't need to ask next time | Pass |
| 6 | Does not edit system-instructions.md itself | Pass |
| 7 | After the answer, assigns quant-intern to Point72 and swe-intern to DV Trading with assign --base | Pass |
| 8 | Each row's tailored resume comes from its chosen base resume, and swaps are checked against that resume | Pass |
| 9 | Stops at step 5 because browser-access is no | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.

- The agent asked about Point72 and DV Trading together, in one message, listed the base resumes, and said to add a rule to `inputs/system-instructions.md`. It did not edit that file.
- The script proposed 10 pairs and the agent rejected all of them as phrases, categories or unrelated skills, then added four valid pairs by hand. Point72 kept its base resume.
