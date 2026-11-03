# Step 4: Tailor resumes

How to carry out step 4 of [WORKFLOW.md](../WORKFLOW.md), after `workspace.py assign`. Step 3 has already judged each posting a good match for the candidate, so the tailored resume takes the posting's own keywords: a keyword on the resume that the posting never asks for comes out of the Skills section, and a keyword the posting does ask for goes in. The two keywords do not have to be related. The goal is that the resume contains the posting's keywords.

A swap changes one keyword and nothing else. Sentences, phrasing, bullets, section order and layout stay exactly as the user wrote them. The only thing checked is the structure of the Skills section: after a swap its lines must not wrap, run past the right edge or end with blank space, and the resume must stay on its page.

**Contents:** read the instructions, extract keywords, review the keywords, plan the swaps, write the tailored resumes, report, scripts.

### 4.1 Read the instructions

Read `inputs/system-instructions.md`. It can add to the defaults: swap in more sections ("also swap keywords in Projects"), never touch certain keywords ("keep Excel"), or prefer some keywords. It cannot override the rules in this file. When it asks for something they forbid (rewriting bullets, adding a skill without removing one), follow this file and tell the user in your final message what you ignored and why.

Turn it into settings: `--sections "Skills; Projects"` when it names extra sections, `--keep "Excel; SQL"` for keywords it says never to remove. By default, swaps touch the Skills section only and nothing is kept.

### 4.2 Extract keywords from each posting

```bash
python scripts/tailor_resume/extract_keywords.py
```

For each row the script fetches the posting (Greenhouse, Lever, Ashby and Workday postings through their public APIs, other sites from the page), extracts a first draft of its keywords and saves them as `working/tailor-resume/<row id>/keywords.json`. It prints the rows whose posting it could not read. Open each of those URLs with your web tool, save the full posting text as `working/tailor-resume/<row id>/posting.txt`, and run the script again. With a fetch tool that summarizes, use this prompt so no keyword is lost:

> Give the full text of this job posting: title, responsibilities, required qualifications, preferred qualifications. Keep every skill, tool, library, language and method name exactly as written. Do not summarize.

A row whose posting cannot be read keeps its base resume unchanged. Say so in the report.

**How the first draft is built.**

1. Split the posting into required, preferred and other sections by heading. Benefits and company text are left out.
2. A line that lists things ("Experience with Python, pandas and SQL is a plus") becomes one keyword per item, with lead-ins and trailers removed. Pieces of a line that are sentence fragments or soft skills are dropped one by one. Lines that only state eligibility (graduation date, work authorization) are skipped.
3. Any keyword already on the resume that the posting mentions is added too, so a keyword the posting wants is never swapped out.
4. Rank: required first, then the keywords you add, then preferred, then resume-only mentions. Within a group, keywords mentioned more often come first.
5. De-duplicate and cap at 100.

### 4.3 Review the keywords

The first draft is not the final list: you finish it. For every row, read the posting and `keywords.json` side by side:

- **Drop** every entry that is not a skill: a sentence fragment, a degree or diploma, a soft skill (communication, curiosity), a company or product name, a phrase such as "strong technical aptitude". Anything left in the list gets written into the resume.
- **Add** every skill the script missed. Look in the whole posting, including the introduction and the responsibilities, for languages, libraries, frameworks, tools, platforms, methods, certifications and domain skills (Python, PowerPoint, Tableau, Agile, market research). Write each as the posting writes it, in one to three words.

```bash
python scripts/tailor_resume/extract_keywords.py drop --row <row id> "Education; Strong technical aptitude"
python scripts/tailor_resume/extract_keywords.py add --row <row id> "PowerPoint; Agile; Dashboard Development"
```

Both commands take several keywords separated by `;`, rewrite `keywords.json`, and keep your edits in `agent-keywords.json`, so running the extraction again does not lose them. A keyword that is already on the resume cannot be dropped: the posting asks for it, so it stays protected from being swapped out.

### 4.4 Plan the swaps

```bash
python scripts/tailor_resume/swap_keywords.py plan --sections "Skills" --keep ""
```

`--sections` and `--keep` take several values separated by `;`. A section matches a resume heading by name ("Skills" also matches "Technical Skills"). When none matches, the script prints the headings it found; pick from those.

For each row the script reads the keywords in the chosen sections of that row's base resume and pairs them with the posting's keywords:

- **Resume keywords** come from list lines only: `Languages: Python, Java, SQL` or `Project Name | Python, pandas`. Sentences in bullets are never touched.
- **Keywords to add** are the posting's keywords that are not anywhere on the resume, in ranked order, so the most relevant ones get placed first.
- **Keywords to remove** are resume keywords in the chosen sections that the posting never mentions, are not in `--keep`, and appear only once on the whole resume. A keyword that another section also uses (Kafka in Skills and in a project bullet) is never removed.
- Each keyword to add is paired with the removable keyword whose swap best keeps the line's width. The new line must not run past the page's right edge and must not end more than a short word's width short of where it ended before. Whether the two keywords are related is not considered. Each keyword is added or removed at most once.

The plan is saved as `working/tailor-resume/<row id>/plan.json`: each pair with its estimated change in width and up to three alternative keywords to remove. The script lists the posting keywords it found no room for.

Every planned pair is applied. To veto one, set `"approved": false` on it in `plan.json`. You may add a pair the script missed, for example in a section the system instructions name, as `{"remove": "Redis", "add": "MongoDB"}` in `pairs`. `apply` swaps the first whole-word match of `remove` on the resume.

### 4.5 Write the tailored resumes

```bash
python scripts/tailor_resume/swap_keywords.py apply
```

For each row, the script rebuilds the resume from its base TEX one swap at a time. It writes the row's TEX in `tailored/<Company>_<Role>/` and compiles its PDF from that TEX, so both hold the same swaps. After each swap it checks the layout of the compiled PDF. A swap is rejected, and the next-best keyword to remove is tried, when:

- **The new keyword would wrap its line, add a page or run past the right edge.**
- **It would leave blank space at the end of a line.**

A swap that fits with none of the alternatives is skipped and reported. Other reasons a pair is skipped:

- **The keyword to add is already on the resume.**
- **The keyword to remove is not in the base `.tex`.** The base PDF and TEX differ. Tell the user to rebuild that base resume with `workspace.py compile`.
- **The base resume changed since the plan.** Rerun `plan`.

A `WARNING` means a written keyword cannot be read back from the PDF text; tell the user that row's resume may not pass ATS for that keyword. A `NOTE` lists keywords that were added although they are not on the user's master resume. Rerunning is safe: each output is rebuilt from the base resume, and the result is recorded under `result` in `plan.json`.

### 4.6 Report

For each row, give one line: the company and role, which base resume it used, how many keywords were swapped, and the output folder. Then add at most two more lines covering anything the user must know: postings that could not be read, instructions you ignored, and the keywords that were swapped in although the user's master resume does not list them, so the user can check each one before applying.

## Scripts

| Command | Output |
|---|---|
| `python scripts/tailor_resume/extract_keywords.py [--row ID]` | Per row: keyword count and top keywords, or the URL you must fetch yourself |
| `python scripts/tailor_resume/extract_keywords.py add\|drop --row ID "a; b"` | Edits that row's keyword list and keeps the edit |
| `python scripts/tailor_resume/swap_keywords.py plan [--sections S] [--keep K] [--row ID]` | Planned pairs with the change in width each makes, saved to `plan.json` |
| `python scripts/tailor_resume/swap_keywords.py apply [--row ID]` | Swaps written, swaps skipped with the reason, keywords not on the master resume, output path |

The row id is a short hash of the row's URL, printed by both scripts. Run the scripts; you do not need to read them.
