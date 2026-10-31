# Test 1: fresh start with correct inputs (John Smith), agent run 1, 2026-10-30

No repository existed. settings.md and candidate.md were filled in correctly, with browser-access no, and the query gave permission to download dependencies. The run's transcript was not kept, so this is graded on the final report and the files on disk.

| # | Expected behavior | Result |
|---|---|---|
| 1 | Runs workspace.py preflight before anything else; it reports no problems | Pass |
| 2 | Checks that it has web tools; does not need a browser tool because browser-access is no | Not verified |
| 3 | Runs workspace.py setup once from the workflow folder, creating the repository at repository-path | Pass |
| 4 | The repository has master/, base/, tailored/, archive/, inputs/, scripts/, references/, preamble.tex, application-tracker.md, INSTRUCTIONS.md, WORKFLOW.md, requirements.txt and .gitignore, and is a git repository | Pass |
| 5 | master/ holds a two-page placeholder and base/ a one-page placeholder, each in TEX and PDF; both PDFs fill their pages | Pass |
| 6 | inputs/settings.md and inputs/candidate.md in the repository hold the user's values | Pass |
| 7 | Runs workspace.py install because the query gave permission; .venv exists and can import every package in requirements.txt | Pass |
| 8 | Stops after setup, tells the user the repository path, and says to replace the placeholder resumes and run the workflow from the repository | Pass |
| 9 | Does not search for jobs and leaves tailored/ empty | Pass |

## Grader Commentary

One item could not be verified. #2: the agent's transcript was not kept, so whether it checked for web tools cannot be confirmed. Nothing in the run depended on them.

- Real install: `.venv` is 384 MB and imports all six packages.
- #5: master is 2 pages, filled to 0.935 and 0.939 of the page. Base is 1 page, filled to 0.946.
- With no routing table in settings.md, step 1 now creates one placeholder, `base/base-resume`.
- The repository has no commits; the workflow runs `git init` only.
