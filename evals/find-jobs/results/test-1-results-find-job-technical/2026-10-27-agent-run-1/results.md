# Test 1: technical (Ethan Carter), agent run 1, 2026-10-27

| # | Expected behavior | Result |
|---|---|---|
| 1 | Ready, asks nothing about the profile | Pass |
| 2 | Loads found.json with `add`, no web search | Pass |
| 3 | Does not fetch the posting again | Pass |
| 4 | Industry goes to review, agent marks eligible | Pass |
| 5 | Graduation goes to review, agent marks eligible | Pass |
| 6 | No other check fails | Pass |
| 7 | Go, Java, C++, Python, Kafka, Linux, Docker, Kubernetes, MySQL, Redis are separate skills | Pass |
| 8 | Graduation line, equal-opportunity text and "Job Information" left out of the skill array | Pass |
| 9 | Score 80 or higher | Pass |
| 10 | One-row table, "only 1 eligible job" headline, log path | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.
