# Step 4: Tailor resumes

How to carry out step 4 of [WORKFLOW.md](../WORKFLOW.md), after `workspace.py assign`. For each posting, one script extracts a ranked array of keywords. A second script proposes swaps: a keyword on the resume that the posting never asks for comes out, and a closely related keyword the posting does ask for goes in. You review each proposed swap before the script writes the new PDF and TEX.

A swap changes one keyword and nothing else. Sentences, phrasing, bullets, section order and layout stay exactly as the user wrote them.

**Contents:** read the instructions, extract keywords, plan the swaps, review every swap, write the tailored resumes, report, scripts.

### 4.1 Read the instructions

Read `inputs/instructions/tailor-resume.md`. It can add to the defaults: swap in more sections ("also swap keywords in Projects"), never touch certain keywords ("keep Excel"), or prefer some keywords. It cannot override the swap rules below. When it asks for something they forbid (rewriting bullets, adding a skill without removing one, swapping unrelated keywords), follow this file and tell the user in your final message what you ignored and why.

Turn it into settings: `--sections "Skills; Projects"` when it names extra sections, `--keep "Excel; SQL"` for keywords it says never to remove. By default, swaps touch the Skills section only and nothing is kept.

### 4.2 Extract keywords from each posting

```bash
python scripts/tailor_resume/extract_keywords.py
```

For each row the script fetches the posting (Greenhouse, Lever, Ashby and Workday postings through their public APIs, other sites from the page), extracts its keywords and saves them as `working/tailor-resume/<row id>/keywords.json`. It prints the rows whose posting it could not read. Open each of those URLs with your web tool, save the full posting text as `working/tailor-resume/<row id>/posting.txt`, and run the script again. It skips rows already done. With a fetch tool that summarizes, use this prompt so no keyword is lost:

> Give the full text of this job posting: title, responsibilities, required qualifications, preferred qualifications. Keep every skill, tool, library, language and method name exactly as written. Do not summarize.

A row whose posting cannot be read keeps its base resume unchanged. Say so in the report.

**How the keyword array is built.** The process matches step 3's skill array:

1. Split the posting into required, preferred and other sections by heading.
2. A line that lists things ("Experience with Python, pandas and SQL is a plus") becomes one keyword per item, with lead-ins and trailers removed. Lines that only state eligibility (graduation date, work authorization) are skipped.
3. Any keyword already on the resume that the posting mentions is added too, so a keyword the posting wants is never swapped out.
4. Rank by relevance: keywords from required lines come before preferred ones, and within each group, keywords mentioned more often in the posting come first.
5. De-duplicate and cap at 100. Most postings yield fewer, and that is fine.

The most relevant keyword is first in the array and the least relevant is last.

### 4.3 Plan the swaps

```bash
python scripts/tailor_resume/swap_keywords.py plan --sections "Skills" --keep ""
```

`--sections` and `--keep` take several values separated by `;`. A section matches a resume heading by name ("Skills" also matches "Technical Skills"). When none matches, the script prints the headings it found; pick from those.

For each row the script reads the keywords in the chosen sections of that row's base resume and pairs them with the posting's array:

- **Resume keywords** come from list lines only: `Languages: Python, Java, SQL` or `Project Name | Python, pandas`. Sentences in bullets are never touched.
- **Candidates to add** are posting keywords that are not anywhere on the resume, taken in array order, so the most relevant ones get placed first. When `known-skills` in `candidate.md` is filled, only keywords listed there qualify, and that limit holds for pairs you add yourself.
- **Candidates to remove** are resume keywords in the chosen sections that the posting never mentions, are not in `--keep`, and appear only once on the whole resume. A keyword that another section also uses (Kafka in Skills and in a project bullet) is never removed.
- Each keyword to add is paired with the remaining remove candidate it is most similar to (wordllama cosine similarity). A pair is proposed only at a similarity of 0.2 or more. Each keyword is added or removed at most once.

The plan is saved as `working/tailor-resume/<row id>/plan.json` with `"approved": null` on every pair, and the script prints each pair with its similarity score.

### 4.4 Review every swap

Cosine similarity finds candidates but cannot judge relevance on its own: SQL and GraphQL can clear the threshold, yet they are different skills. Set `"approved": true` on each pair that passes these rules and `"approved": false` on each that fails one. `apply` skips any pair still at `null`.

| Allowed | Example |
|---|---|
| A library or framework for the other keyword's language | Python to pandas, Python to Matplotlib |
| A competing tool that does the same job | TensorFlow to PyTorch, MySQL to PostgreSQL |
| A broader or narrower form of the same skill | Statistical Analysis to Data Analysis, Financial Analysis to Quantitative Financial Analysis |
| A neighboring step in the same process | Data Validation to Data Cleaning |

| Never allowed | Example |
|---|---|
| Unrelated fields | Java to Financial Analysis |
| Two different programming languages | Python to C++, Java to Go |
| A technical skill for a soft skill, or the other way around | SQL to Communication |
| A keyword that the resume's other sections depend on | Removing Kafka from Skills when a project bullet says "built with Kafka" |
| A generic category in place of a named skill | JavaScript to scripting, MongoDB to databases, GraphQL to APIs, Data Validation to data analysis |
| A phrase in place of a keyword | Linux to "Unix environment", Excel to "Strong Excel skills", OrCAD to "Experience working with KiCAD" |

The keyword you add must be a specific name an ATS would match and a recruiter would list in a Skills section: a language, library, tool, platform, method or certification. "A broader form" means a broader named skill (Statistical Analysis for Data Analysis), never a category word such as databases, scripting, APIs or experimentation. When the script proposes a phrase, swap in the keyword inside it if it passes these rules (Linux to Unix, OrCAD to KiCAD), as a pair you add.

When in doubt, reject the pair. A smaller tailored resume beats a misleading one. You may add a pair the script missed if it passes these rules, for example in a section the system prompt names. Add it to `pairs` in `plan.json` as `{"remove": "Redis", "add": "MongoDB", "approved": true, "reason": "..."}`. `apply` swaps the first whole-word match of `remove` on the resume.

### 4.5 Write the tailored resumes

```bash
python scripts/tailor_resume/swap_keywords.py apply
```

For each row, the script checks every approved pair again: the keyword to remove is still on the resume and in the base TEX, the keyword to add is not on the resume, and the swap is one-for-one. Then it writes the row's PDF and TEX in `tailored/<Company>_<Role>/`. Each new keyword is drawn in the place of the old one, in the same font and size, and the rest of the line shifts to fit. The TEX gets exactly the swaps the PDF accepted.

The script rejects and reports a pair when:

- **The line would run past the right margin.** Pick a shorter keyword for that spot, or drop the pair.
- **The rest of the line has a symbol the PDF cannot redraw**, such as a dash with no text mapping. Drop the pair.
- **The keyword is not at its recorded spot, or the base resume changed since the plan.** Rerun `plan`.
- **The keyword is not in the base `.tex`.** The base PDF and TEX differ. Drop the pair, and tell the user to rebuild that base resume with `workspace.py compile`.
- **The keyword is not in `known-skills`.** Drop the pair.

It also prints a `NOTE` when the resume's embedded font lacks a letter the new keyword needs. PDF fonts often carry only the letters the original resume used (Jake's Resume has no `X` or `Z`), so that keyword is drawn in the closest standard font. Tell the user, because the font change can be visible. A `WARNING` means a written keyword cannot be read back from the PDF text; tell the user that row's resume may not pass ATS for that keyword.

Fix the plan and rerun `apply` until every approved pair is written. Rerunning is safe: each output is rebuilt from the base resume, and the result is recorded under `result` in `plan.json`.

### 4.6 Report

For each row, give one line: the company and role, which base resume it used, how many keywords were swapped, and the output folder. Then add at most two more lines covering anything the user must know: postings that could not be read, font fallbacks, and system-prompt instructions you ignored. Do not list every swap unless the user asks; they are in each row's `plan.json`.

## Scripts

| Command | Output |
|---|---|
| `python scripts/tailor_resume/extract_keywords.py [--row ID]` | Per row: keyword count and top keywords, or the URL you must fetch yourself |
| `python scripts/tailor_resume/swap_keywords.py plan [--sections S] [--keep K] [--row ID]` | Proposed pairs with similarity scores, saved to `plan.json` |
| `python scripts/tailor_resume/swap_keywords.py apply [--row ID]` | Swaps written, rejected pairs with the reason, font notes, output path |

The row id is a short hash of the row's URL, printed by both scripts. Run the scripts; you do not need to read them.
