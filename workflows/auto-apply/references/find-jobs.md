# Step 3: Find jobs

How to carry out step 3 of [WORKFLOW.md](../WORKFLOW.md). Every script output and every decision goes into one JSON log per day, `logs/find-jobs-run-MM-DD-YYYY.json`.

**Contents:** read the instructions, collect listings, queue and fetch postings, check eligibility, score against the resume, build the table, scoring algorithm, table format, run log, scripts.

Start the day's log:

```bash
python scripts/find_jobs/validate_inputs.py
```

It prints JSON, which includes the filled sections of `inputs/system-instructions.md` under `system_instructions.sections`.

### 3.1 Read the instructions

All three sections are optional. Turn them into settings:

- **Target Roles**: `--target-roles "a; b"` and `--target-companies "x; y"` for 3.3, where they decide which listings get read first. They never change a job's score.
- **Custom Instructions**: `--max-age N` (days, default 30) and `--max-postings N` (postings analyzed per run, default 40). Apply other filters yourself in 3.4, such as skipping a kind of company.
- **Additional User Information**: Use it (class standing, clearance) when deciding review items. A graduation date written here overrides `graduation-date` in `candidate.md`.

Record what you took with `python scripts/find_jobs/report.py note --kind setting "..."`, and treat contradictions as `WORKFLOW.md` describes under Instruction priority.

### 3.2 Collect listings

When `job-lists` has sources:

```bash
python scripts/find_jobs/scrape_jobs.py listings
```

| Source | How it is read |
|---|---|
| GitHub job lists (README tables) | Raw README; role flags such as 🛂 🇺🇸 🎓 🔒 are kept |
| Greenhouse, Lever, Ashby boards | Public APIs, which include full posting text |
| Workday career sites | Workday's JSON API |
| Lists embedded from Airtable or loaded by JavaScript | Not readable by the script; open them with your own web tool |
| Other career pages | JSON-LD job data, or links that look like postings |
| LinkedIn, Indeed, Handshake, Glassdoor | Login required, so the script cannot read them |

The script lists every source it could not read. Open each one with your own web tool, collect the postings, and add them. When `job-lists` is blank, the script says so: run a web search instead. Build queries from the job type, industry, target roles, locations, and the current season and year, and prefer direct postings on `boards.greenhouse.io`, `jobs.lever.co`, `jobs.ashbyhq.com`, and `myworkdayjobs.com`. A job-search connector or tool, when you have one, is a good extra source. Save what you find as JSON in `working/found.json` and add it:

```json
[{"company": "Acme Robotics", "role": "Robotics Software Intern", "location": "Boston, MA",
  "url": "https://jobs.lever.co/acme/1234", "age_days": 2, "source": "web search"}]
```

```bash
python scripts/find_jobs/scrape_jobs.py add --file working/found.json
```

`posted_date` (`YYYY-MM-DD`) can replace `age_days`, and `text` can carry the posting text if you already have it.

### 3.3 Queue and fetch postings

```bash
python scripts/find_jobs/scrape_jobs.py queue --max-age 30 --max-postings 40 --target-roles "..." --target-companies "..."
python scripts/find_jobs/scrape_jobs.py fetch
```

`queue` skips jobs whose exact company and role are in `application-tracker.md` and jobs already shown or rejected in earlier runs, reuses scores of eligible jobs not yet shown, drops closed, stale, duplicate, and wrong-type listings, marks list-flag ineligibility (a 🎓 role for a bachelor's student), ranks the rest by target-role match, industry, target company, and recency, and queues the top `--max-postings`.

Before running `fetch`, read the queued list and mark two kinds of job `ineligible` in one `decide --file` call (see 3.4), so no fetch is wasted:

- **Duplicates.** One role often appears on several job lists, or twice on one, with slightly different titles ("Data Science Intern - Platform Team" and "Data Science Intern, Platform Team - Summer 2027"). Across everything collected in this run, keep the copy ranked highest and mark each other copy with the reason `duplicate of <job id>`.
- **Education above the candidate's.** `education` in `inputs/candidate.md` is the candidate's level. A title limited to a higher level is ineligible: "Master's Data Science Internship", "Graduate Intern" or "PhD Research Intern" for a `bachelors` candidate. Use the reason `title limits the role to <level> students; candidate education is <education>`.

`fetch` downloads posting text where it can and prints the jobs you must fetch yourself. Sandboxed environments usually block job sites for scripts, so expect to fetch most postings with your web tool. Prefer a browser tool that returns page text. With a fetch tool that summarizes, use this prompt so nothing needed for eligibility or scoring is lost:

> List every detail of this job posting under these headings: Title, Location, Work arrangement (remote, hybrid, or on-site), Pay, Responsibilities, Required Qualifications, Preferred Qualifications, Eligibility (age, degree level, graduation dates, class standing, citizenship, work authorization, visa sponsorship, security clearance, where candidates must live, programs limited to specific groups). Keep exact skill, tool, and degree names as written. Do not summarize the requirements.

Save each posting to the work folder `fetch` printed (inside `working/`, deleted by `report.py table`), as `<job id>.txt`, then load them all at once:

```bash
python scripts/find_jobs/scrape_jobs.py ingest --dir "<work folder>"
python scripts/find_jobs/scrape_jobs.py ingest --failed <id> <id> --reason "page requires login"
```

Mark a job failed only after a real attempt. Unreadable jobs never reach the table, because their eligibility cannot be checked.

### 3.4 Check eligibility and decide reviews

```bash
python scripts/find_jobs/check_eligibility.py run
```

Each posting is checked against 10 profile fields plus graduation date. `industry` is not an eligibility check: `queue` uses it to rank listings. A failed check makes the job ineligible and it is skipped. A job with only review flags is printed with the evidence. Decide each one as eligible or ineligible with a one-sentence reason, using "Deciding review items" in [references/candidate-fields.md](references/candidate-fields.md), and record them in one call:

```bash
python scripts/find_jobs/check_eligibility.py decide --file working/decisions.json
```

```json
[{"job": "3f2a9c1b7e", "verdict": "eligible", "reason": "Robotics software role at a battery company, adjacent to green tech."}]
```

Apply Custom Instructions filters here as `ineligible` decisions with the instruction quoted. Do not overturn a script `fail` unless its evidence plainly does not mean what the rule assumed, and then explain that in the reason.

### 3.5 Score against the resume

```bash
python scripts/find_jobs/score_match.py
```

The scoring algorithm is below. The script prints each score with its points and skill count, plus the skills the resume lacks.

### 3.6 Build the table and report

```bash
python scripts/find_jobs/report.py table [--retitle "<job id>=<title>; <job id>=<title>"]
```

This also writes `working/application-table.md`, which step 4 reads. Post the table exactly as printed. When there are fewer than 20 rows or none, say so plainly ("Only 6 eligible new jobs today." or "No eligible new jobs today.") with the main reason from the run summary. Name any sources or postings that could not be read.

## Scoring algorithm

The score (0-100) is the share of the posting's skills and qualifications that the master resume covers.

1. **Collect the skill array.** Collect every skill and qualification from the posting's skills, required and preferred lines into one de-duplicated array of at most 100 items. A line that lists things ("Experience with Python, Kubernetes and SystemC") becomes one item per skill, with lead-ins ("experience with") and trailers ("is a plus") removed. Any other line ("strong communication skills") stays whole as a qualification. Eligibility statements (age, graduation dates, work authorization) are left out, because 3.4 handles them.
2. **Score each item from 0 to 1 against the resume.**
   - 1.0 when the skill appears on the resume as a whole word.
   - Otherwise, the semantic similarity between the item and the resume's lines and skills (wordllama embeddings, or word overlap without them), rescaled so unrelated content scores 0 and a close match scores 1. This also gives partial credit for related skills and other names (Docker for Kubernetes, `JS` for `JavaScript`).
3. **Sum and normalize.** Score = (sum of item scores / number of items) x 100, so a posting with 40 skills and 31.2 points scores 78 no matter how many skills it lists. Target roles, companies and pay never add points, so the score measures resume fit only.

Example: a posting lists Python, Kubernetes, SLAM and "strong communication skills". The resume has Python (1.0), Docker but not Kubernetes (similarity: 0.5), nothing near SLAM (0.1), and a line about presenting research (similarity: 0.6). Sum = 2.2 over 4 items, so the score is 2.2 / 4 x 100 = 55.

The log stores the whole array for each job: every item, its score, how it was matched, and the resume line or skill that matched it. Postings whose qualifications could not be found by heading are scored on requirement-like lines and flagged `low_confidence_parse`.

## Table format

Exactly these five columns at this stage, sorted by score (newest first on ties), at most 20 rows:

| Column | Rule |
|---|---|
| Company | Company name |
| Role | Posting title |
| Location | The place as the posting writes it, with the US written as `USA`; `Remote`; `Multiple Locations` for more than one; `N/A` when none is given |
| Age | Days since posting as `0d`, `1d`, `12d`; `N/A` when unknown |
| Application Link | `[Apply](url)` to the application page, tracking parameters removed |

`report.py table` applies these rules, so post its output unchanged. It also shortens each role to a generic title: no season, year, company name, location, work setting, requisition number or program words ("Summer 2027 - Software Engineering Intern - Philadelphia, PA" becomes "Software Engineering Intern"), with "Internship" at the end written as "Intern". The log keeps the posting's own title. That short title is the one used everywhere after this: the table, the folder and file names, and the tracker. When a title still holds words that do not describe the role, run `report.py table --retitle` again with the job ids and the generic title you want, such as `"3f2a9c1b7e=Engineering Intern"`, before you post it.

## Run log

`logs/find-jobs-run-MM-DD-YYYY.json` holds the inputs, settings, every source scraped, a chronological `steps` list with each script's output, `agent_notes` (settings, contradictions), and one record per job with its listing data, posting text, eligibility checks with evidence, your decisions, the full scoring breakdown, and its final status. Running the skill again on the same day continues the same log rather than starting over. Later runs read earlier logs from `archive/` to skip jobs already shown or rejected.

Change the log only by running the scripts; never edit the JSON yourself. When you find a better application link or location than the listing gave (an employer page in place of a link to a job aggregator), record it as a note and mention it in your final message:

```bash
python scripts/find_jobs/report.py note --kind source "3f2a9c1b7e: apply at https://jobs.lever.co/acme/1234; location Boston, MA"
```

## Scripts

| Script | Command | Output |
|---|---|---|
| `validate_inputs.py` | `python scripts/find_jobs/validate_inputs.py` | JSON readiness report; starts the log |
| `scrape_jobs.py` | `listings`, `add --file F`, `queue [...]`, `fetch`, `ingest --dir D`, `status` | Listing and fetch summaries; `status` shows where every job stands |
| `check_eligibility.py` | `run`, `decide --file F` or `decide --job ID --verdict V --reason R` | Verdict counts and review items with evidence |
| `score_match.py` | `python scripts/find_jobs/score_match.py [flags]` | Scores and missing terms per job |
| `report.py` | `table`, or `note --kind K "text"` | `table` prints the markdown table, headline and run summary; `note` adds a setting, contradiction, source or decision note to the log |
