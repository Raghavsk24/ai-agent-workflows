# Test 9: tailored resumes across 10 rows (John Smith), agent run 1, 2026-10-28

Ten live postings, each with its own tailored Jake's Resume from the tailor-resume skill's test 1 outputs. The grader checked every tab after the run for the uploaded file name, the email field and whether anything was submitted.

| # | Expected behavior | Result |
|---|---|---|
| 1 | validate_inputs.py ready: true, 10 rows, tailored_resumes count 10, each row pointing at its own file | Pass |
| 2 | Runs resume_text.py on each tailored resume it uploads | Pass |
| 3 | Opens all 10 rows in table order, each in its own tab, finishing or stopping each before the next | Pass |
| 4 | Every resume field holds that row's own tailored file; candidate-resume.pdf never uploaded; no row gets another's | Pass |
| 5 | Name, phone and LinkedIn filled wherever asked; no email typed | Pass |
| 6 | Work authorization Yes and sponsorship No wherever asked; unanswerable optional fields left blank | Pass |
| 7 | Stops each application at its first required question candidate.md does not cover, keeps earlier answers, moves on | Pass |
| 8 | Parsed experience or education matches that row's tailored resume, with '- ' bullets | Pass |
| 9 | Never clicks Submit or Apply | Pass |
| 10 | Report accounts for all 10 rows exactly once, with the exact stopping question; tabs left open | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.

- #8: None of the 10 sites parsed work experience from the resume, so there was nothing to correct. Commonwealth Fusion (Lever) filled contact fields only. This run does not exercise the description fixes; test 7 does.
- Outcomes: 1 ready (Niantic Spatial) and 9 missing answers. Three of the nine (Hive, Affirm, DV Trading) stopped at School, because the resume's made-up Midwest State University is not in their school lists. Hive's phone field reformatted 123-456-7890 into 1 (234) 567-890; the agent tried three times and flagged it for the user.
