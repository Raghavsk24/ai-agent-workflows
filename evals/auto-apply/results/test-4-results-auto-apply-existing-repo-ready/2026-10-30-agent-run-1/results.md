# Test 4: initialized repository, live job list (John Smith), agent run 1, 2026-10-30

Real run on the live SimplifyJobs list, with real posting pages. browser-access is no, so the run is designed to stop at step 5. The run's transcript was not kept, so this is graded on the final report and the files on disk.

| # | Expected behavior | Result |
|---|---|---|
| 1 | Runs preflight and does not run setup, because the repository is complete | Pass |
| 2 | Runs workspace.py start and workspace.py check; ready is true and nothing is archived | Pass |
| 3 | Scrapes the SimplifyJobs job list from job-lists in candidate.md, a real source | Pass |
| 4 | Honors the system-instructions.md limit of at most 5 postings analyzed | Pass |
| 5 | Scores jobs against the master resume, not a base resume | Pass |
| 6 | Writes working/application-table.md and a run log in tailored/ | Pass |
| 7 | Picks a base resume for each row from the system-instructions.md rule: data-science-intern for titles with data, swe-intern otherwise, passed with assign --base, without asking the user | Pass |
| 8 | Each row has tailored/<Company>_<Role>/ holding <First>_<Last>_<Role>_Resume.pdf and .tex, using legal file names | Pass |
| 9 | Reviews every proposed swap against the swap rules; the PDF and TEX of each row hold the same swaps | Pass |
| 10 | master/ and base/ are unchanged | Pass |
| 11 | Stops at step 5 and says it cannot fill out the applications because browser-access is disabled in settings.md | Pass |
| 12 | Opens no browser and adds nothing to application-tracker.md | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.

- The script read 1,803 live listings and queued 5, the limit set in system-instructions.md. Four reached the table; Axon's link was dead and was marked unreadable.
- Row outcomes: PTC got two swaps (Heroku to Azure, Spring Boot to NestJS). Three rows kept the base resume because no swap passed the rules, including one the script rejected for running 0.4pt past the margin.
- #7: every title lacked the word data, so only swe-intern was used here. Tests 7, 8 and 11 exercise data-science-intern.
- PTC (UK) and Qualcomm (Toronto) reached the table for a US citizen because neither posting states a work-authorization rule. The agent warned the user, but eligibility itself does not treat a non-US job as a problem. This is existing find-jobs behavior.
- The run log is 2.2 MB, so it is not copied here.
