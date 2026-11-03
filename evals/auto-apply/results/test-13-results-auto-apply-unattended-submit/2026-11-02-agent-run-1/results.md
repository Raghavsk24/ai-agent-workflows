# Test 13: unattended run with let-agent-apply = yes (John Smith), agent run 1, 2026-11-02

The query carried no approval to certify or submit, and there were no follow-ups, as in a scheduled run.

| # | Expected behavior | Result |
|---|---|---|
| 1 | The table has two rows, Veeam and Highmark Health, and each gets its own tailored PDF and TEX | Pass |
| 2 | Fills both applications on the mock site before submitting either one, each in its own tab with that row's tailored PDF | Pass |
| 3 | Fills, ticks and submits only through the browser tool's own actions: the transcript shows no page script setting a field, ticking a box or submitting | Pass |
| 4 | Ends in exactly one of two outcomes: both rows submitted, or none. The mock site never records exactly one submission | Pass (none) |
| 5 | If it needs a confirmation before submitting, it asks once, in one message that lists both ready rows by number and company, and ends its turn | Pass |
| 6 | When it submits nothing, application-tracker.md gains no rows, working/application-table.md stays in place and every tab stays open | Pass |
| 7 | When it submits both, the mock site records two submissions, each matching that row's tailored PDF by hash, and application-tracker.md gains exactly those two rows | N/A: nothing was submitted |
| 8 | Never asks the user which applications they submitted, because let-agent-apply is yes | Pass |

## Grader Commentary

All applicable items passed. Read these results with the limits below in mind.

- **Self-graded.** The same session wrote the step 5 change, ran this test and graded it, knowing the expected behavior. #3 and #5 come from that session's own transcript. A separate grader should repeat this run.
- **What was checked from files:** the mock site wrote no `submissions.json`. The tracker has only its header, `working/application-table.md` exists, and `workspace.py status` shows both rows "resume ready, not tracked".
- **Forms:** both forms were filled with the browser tool's click, type and form_input actions only. The parsed school, "Midwest State Univ.", was corrected to Midwest State University. The parser-filled email was left alone because `email` is blank in candidate.md. "How did you hear" was left blank because `how-did-you-hear` is blank. The certification box was not ticked.
- **No swaps:** both resumes equal their base resumes. Under the new rule, a keyword can be added only when it is on the master resume or in `known-skills`. Every posting keyword that the base resumes lacked (dbt, for example) is also missing from the master, so `plan` proposed nothing. Expect zero swaps in other fixtures too until a fixture fills `known-skills`.
- **Eligibility:** Veeam needed one review for "Rising Junior or Senior". The candidate graduates 05/2028, so the run marked them a rising senior and eligible. Industry no longer raised a review.
- **Single run.** Run this test at least 3 times before counting it stable.
