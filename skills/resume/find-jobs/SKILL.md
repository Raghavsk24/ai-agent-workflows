---
name: find-jobs
description: Builds a daily briefing of new job and internship postings as a table of up to 20 rows (company, role, location, age, application link). Scrapes the user's job lists or searches the web, skips roles the candidate is ineligible for using candidate.md, and ranks the rest by a 0-100 match against the master resume. Use when the user asks to find jobs or internships, run or schedule a daily job search or briefing, or see new postings they qualify for.
---

# Find jobs

This skill turns job lists into a short daily table of postings the candidate can apply to. Scripts collect listings, read each posting, drop the ones the candidate is ineligible for, score the rest against the master resume, and print the top 20. Every script output and every decision you make goes into one JSON log per day.

The skill works best as a scheduled task that runs every day at a fixed time (for example 8:00 AM), so a fresh table is waiting each morning and earlier jobs never repeat. Tell the user this once, at the end of their first interactive run.

## Files

| File | Purpose |
|---|---|
| `inputs/candidate.md` | The candidate's profile, read by every script. Ships as a template of field names and `=` that the user fills in |
| `inputs/candidate-resume.pdf` | The candidate's master resume. Ships as a Jake's Resume placeholder that must be replaced |
| `inputs/system-instructions.md` | Optional: Target Roles, Additional User Information, Custom Instructions |
| `logs/find-jobs-skill-run-MM-DD-YYYY.json` | The day's run log. Gitignored |
| `references/candidate-fields.md` | Field spec, eligibility rules, and how to decide review items |

## Instruction priority

1. This SKILL.md.
2. `system-instructions.md`, wherever it does not contradict this file.

When `system-instructions.md` contradicts this file (more than 20 rows, extra table columns, keeping ineligible jobs, no log), follow this file, record it with `python scripts/report.py note --kind contradiction "..."`, and tell the user in your final message what you ignored and why. `candidate.md` decides eligibility. If `system-instructions.md` disagrees with it (asks for full-time roles while `job-type = internship`), use `candidate.md` and tell the user the same way.

## Setup

Run every command from the skill folder. Use `python3` where `python` is not Python 3.

```bash
pip install -r requirements.txt
```

`wordllama` powers semantic matching and ships its model inside the package, so it works offline. Without it, scoring falls back to word-overlap matching and the log says so.

**Web access.** The agent needs web tools to browse and scrape jobs: web search (step 3, when `job-lists` is blank) and a browser or web fetch tool (steps 3 and 4, for sources and postings the scripts cannot read). Grant them before running. In Claude Code, allow `WebSearch` and `WebFetch`; for a scheduled run, allow them in advance, because nobody is there to approve a prompt. Without web tools, only what the scripts read on their own reaches the table, and the final message must say so.

## Workflow

Copy this checklist and track progress:

```
Find-jobs progress:
- [ ] Step 1: Preflight (candidate profile, resume)
- [ ] Step 2: Read system-instructions.md
- [ ] Step 3: Collect listings
- [ ] Step 4: Queue and fetch postings
- [ ] Step 5: Check eligibility and decide reviews
- [ ] Step 6: Score against the resume
- [ ] Step 7: Build the table and report
```

### Step 1: Preflight

```bash
python scripts/validate_inputs.py
```

It prints JSON and starts today's log. Act on `candidate.status`:

- `ok`: the script checks format only. Check yourself that `industry`, the `citizen` countries and each `location` city, state and country are real, and ask the user about any that are not. Otherwise continue without asking anything about the profile. If `warnings` is not empty (for example `remote` read as `online`), mention them once and offer to correct the file.
- `unfilled`: the user has not filled in the profile. Ask them to, and recommend doing it together: "Your candidate profile isn't filled out yet. I can fill it in with you now by asking a few quick questions (recommended), or you can edit `inputs/candidate.md` yourself and run me again." To fill it together, follow "Filling the file in with the user" in [references/candidate-fields.md](references/candidate-fields.md).
- `incomplete` or `invalid`: list each entry in `errors` as the field, what is wrong, and the `fix`, in plain words. Offer to make the fixes with them. Rerun the script after any change.

Then act on `resume.status`: `placeholder` means `candidate-resume.pdf` is still the Jake's Resume template, so ask the user to replace `inputs/candidate-resume.pdf` with their master resume under the same file name. `missing` or `unreadable` gets the same request plus the script's `error`.

Raise profile and resume problems together in one message, and continue only when `ready` is true, because eligibility and scoring both depend on them. In a scheduled or unattended run there is nobody to answer, so stop here and end with a message listing exactly what to fill in or replace.

### Step 2: Read system-instructions.md

`validate_inputs.py` returns the filled sections under `system_instructions.sections`. All three are optional. Turn them into settings:

- **Target Roles**: `--target-roles "a; b"` and `--target-companies "x; y"` for step 4, where they decide which listings get read first. They never change a job's score.
- **Custom Instructions**: `--max-age N` (days, default 30) and `--max-postings N` (postings analyzed per run, default 40). Apply other filters yourself in step 5, such as skipping a kind of company.
- **Additional User Information**: `check_eligibility.py` reads the graduation date from it. Use the rest (university, class standing, GPA, clearance) when deciding review items.

Record what you took with `python scripts/report.py note --kind setting "..."`, and check for contradictions as described under Instruction priority.

### Step 3: Collect listings

When `job-lists` has sources:

```bash
python scripts/scrape_jobs.py listings
```

| Source | How it is read |
|---|---|
| GitHub job lists (SimplifyJobs-style tables) | Raw README; role flags such as 🛂 🇺🇸 🎓 🔒 are kept |
| Greenhouse, Lever, Ashby boards | Public APIs, which include full posting text |
| Workday career sites | Workday's JSON API |
| Other career pages | JSON-LD job data, or links that look like postings |
| LinkedIn, Indeed, Handshake, Glassdoor | Login required, so the script cannot read them |

The script lists every source it could not read. Open each one with your own web tool, collect the postings, and add them. When `job-lists` is blank, the script says so: run a web search instead. Build queries from the job type, industry, target roles, locations, and the current season and year, and prefer direct postings on `boards.greenhouse.io`, `jobs.lever.co`, `jobs.ashbyhq.com`, and `myworkdayjobs.com`. A job-search connector (for example `Indeed:search_jobs`) is a good extra source when one is available. Save what you find as JSON and add it:

```json
[{"company": "Acme Robotics", "role": "Robotics Software Intern", "location": "Boston, MA",
  "url": "https://jobs.lever.co/acme/1234", "age_days": 2, "source": "web search"}]
```

```bash
python scripts/scrape_jobs.py add --file found.json
```

`posted_date` (`YYYY-MM-DD`) can replace `age_days`, and `text` can carry the posting text if you already have it.

### Step 4: Queue and fetch postings

```bash
python scripts/scrape_jobs.py queue --max-age 30 --max-postings 40 --target-roles "..." --target-companies "..."
python scripts/scrape_jobs.py fetch
```

`queue` skips jobs already shown or rejected in earlier runs, reuses scores of eligible jobs not yet shown, drops closed, stale, duplicate, and wrong-type listings, marks list-flag ineligibility (a 🎓 role for a bachelor's student), ranks the rest by target-role match, industry, target company, and recency, and queues the top `--max-postings`.

Before running `fetch`, read the queued list and mark two kinds of job `ineligible` in one `decide --file` call (see step 5), so no fetch is wasted:

- **Duplicates.** One role often appears on several job lists, or twice on one, with slightly different titles (Visa's "Data Science Intern - Data and AI Team" and "Data Science Intern, Data and AI Team – Summer 2027"). Across everything collected in this run, keep the copy ranked highest and mark each other copy with the reason `duplicate of <job id>`.
- **Education above the candidate's.** `education` in `inputs/candidate.md` is the candidate's level. A title limited to a higher level is ineligible: "Master's Data Science Internship", "Graduate Intern" or "PhD Research Intern" for a `bachelors` candidate. Use the reason `title limits the role to <level> students; candidate education is <education>`.

`fetch` downloads posting text where it can and prints the jobs you must fetch yourself. Sandboxed environments usually block job sites for scripts, so expect to fetch most postings with your web tool. Prefer a browser tool that returns page text. With a fetch tool that summarizes, use this prompt so nothing needed for eligibility or scoring is lost:

> List every detail of this job posting under these headings: Title, Location, Work arrangement (remote, hybrid, or on-site), Pay, Responsibilities, Required Qualifications, Preferred Qualifications, Eligibility (age, degree level, graduation dates, class standing, citizenship, work authorization, visa sponsorship, security clearance, where candidates must live, programs limited to specific groups). Keep exact skill, tool, and degree names as written. Do not summarize the requirements.

Save each posting to the work folder `fetch` printed (`.work/` inside the skill folder, gitignored and deleted by `report.py table`), as `<job id>.txt`, then load them all at once:

```bash
python scripts/scrape_jobs.py ingest --dir "<work folder>"
python scripts/scrape_jobs.py ingest --failed <id> <id> --reason "page requires login"
```

Mark a job failed only after a real attempt. Unreadable jobs never reach the table, because their eligibility cannot be checked.

### Step 5: Check eligibility and decide reviews

```bash
python scripts/check_eligibility.py run
```

Each posting is checked against all 11 profile fields plus graduation date. A failed check makes the job ineligible and it is skipped. A job with only review flags is printed with the evidence. Decide each one as eligible or ineligible with a one-sentence reason, using "Deciding review items" in [references/candidate-fields.md](references/candidate-fields.md), and record them in one call:

```bash
python scripts/check_eligibility.py decide --file decisions.json
```

```json
[{"job": "3f2a9c1b7e", "verdict": "eligible", "reason": "Robotics software role at a battery company, adjacent to green tech."}]
```

Apply Custom Instructions filters here as `ineligible` decisions with the instruction quoted. Do not overturn a script `fail` unless its evidence plainly does not mean what the rule assumed, and then explain that in the reason.

### Step 6: Score against the resume

```bash
python scripts/score_match.py
```

The scoring algorithm is below. The script prints each score with its points and skill count, plus the skills the resume lacks.

### Step 7: Build the table and report

```bash
python scripts/report.py table
```

Post the table exactly as printed, then at most three short lines:

1. The headline. When there are fewer than 20 rows or none, say so plainly ("Only 6 eligible new jobs today." or "No eligible new jobs today.") with the main reason from the run summary.
2. Anything the user must know: contradictions you ignored, sources that could not be read, postings that could not be opened.
3. The log file path.

On the first interactive run, add one sentence recommending a daily scheduled task.

## Scoring algorithm

The score (0-100) is the share of the posting's skills and qualifications that the master resume covers.

1. **Collect the skill array.** Collect every skill and qualification from the posting's skills, required and preferred lines into one de-duplicated array of at most 100 items. A line that lists things ("Experience with Python, Kubernetes and SystemC") becomes one item per skill, with lead-ins ("experience with") and trailers ("is a plus") removed. Any other line ("strong communication skills") stays whole as a qualification. Eligibility statements (age, graduation dates, work authorization) are left out, because step 5 handles them.
2. **Score each item from 0 to 1 against the resume.**
   - 1.0 when the skill appears on the resume as a whole word.
   - Otherwise, the semantic similarity between the item and the resume's lines and skills (wordllama embeddings, or word overlap without them), rescaled so unrelated content scores 0 and a close match scores 1. This also gives partial credit for related skills and other names (Docker for Kubernetes, `JS` for `JavaScript`).
3. **Sum and normalize.** Score = (sum of item scores / number of items) x 100, so a posting with 40 skills and 31.2 points scores 78 no matter how many skills it lists. Target roles, companies and pay never add points, so the score measures resume fit only.

Example: a posting lists Python, Kubernetes, SLAM and "strong communication skills". The resume has Python (1.0), Docker but not Kubernetes (similarity: 0.5), nothing near SLAM (0.1), and a line about presenting research (similarity: 0.6). Sum = 2.2 over 4 items, so the score is 2.2 / 4 x 100 = 55.

The log stores the whole array for each job: every item, its score, how it was matched, and the resume line or skill that matched it. Postings whose qualifications could not be found by heading are scored on requirement-like lines and flagged `low_confidence_parse`.

## Table format

Exactly these five columns, sorted by score (newest first on ties), at most 20 rows:

| Column | Rule |
|---|---|
| Company | Company name |
| Role | Posting title |
| Location | The place as the posting writes it, with the US written as `USA`; `Remote`; `Multiple Locations` for more than one; `N/A` when none is given |
| Age | Days since posting as `0d`, `1d`, `12d`; `N/A` when unknown |
| Application Link | `[Apply](url)` to the application page, tracking parameters removed |

`report.py table` applies these rules, so post its output unchanged.

## Run log

`logs/find-jobs-skill-run-MM-DD-YYYY.json` is the only file a run writes in `logs/`. It holds the inputs, settings, every source scraped, a chronological `steps` list with each script's output, `agent_notes` (settings, contradictions), and one record per job with its listing data, posting text, eligibility checks with evidence, your decisions, the full scoring breakdown, and its final status. Running the skill again on the same day continues the same log rather than starting over. Later runs read earlier logs to skip jobs already shown or rejected.

Change the log only by running the scripts; never edit the JSON yourself. When you find a better application link or location than the listing gave (an employer page in place of a jobright.ai link), record it as a note and mention it in your final message:

```bash
python scripts/report.py note --kind source "3f2a9c1b7e: apply at https://job-boards.greenhouse.io/figma/jobs/6178857004; location San Francisco, CA"
```

## Scheduling

To set it up, create a recurring scheduled task with the agent's scheduling tool, daily at the user's chosen time, with a prompt such as: "Run the find-jobs skill in `skills/resume/find-jobs` and post today's table." Scheduled runs have nobody to answer questions, so the profile and resume must be ready first. Run the skill once interactively before scheduling it.

## Scripts

| Script | Command | Output |
|---|---|---|
| `validate_inputs.py` | `python scripts/validate_inputs.py` | JSON readiness report; starts the log. Also holds the candidate.md field spec and validator |
| `scrape_jobs.py` | `listings`, `add --file F`, `queue [...]`, `fetch`, `ingest --dir D`, `status` | Listing and fetch summaries; `status` shows where every job stands |
| `check_eligibility.py` | `run`, `decide --file F` or `decide --job ID --verdict V --reason R` | Verdict counts and review items with evidence |
| `score_match.py` | `python scripts/score_match.py [flags]` | Scores and missing terms per job |
| `report.py` | `table`, or `note --kind K "text"` | `table` prints the markdown table, headline and run summary; `note` adds a setting, contradiction, source or decision note to the log |
Shared code (log, web requests, locations, posting sections, resume text) lives in `common.py`.
