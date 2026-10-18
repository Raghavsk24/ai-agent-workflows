---
name: create-readme
description: Writes a GitHub README.md for a code repository using a fixed outline - (1) Project Intro, (2) Tech Stack, (3) optional System Overview and Repository Layout, (4) How it Works in a steps or sections format, (5) Getting Started, (6) License. Use when the user asks to write, create, redo, or update a README for a project or repo. Not for GitHub profile READMEs.
---

# Creating READMEs

This skill turns a repository into a README with a fixed structure. Every section below has deliberate rules, and `scripts/check_readme.py` enforces the countable ones, so the work is reading the code well and writing clearly inside the format.

Section order, always:

1. `# Project Name` with the intro, link bullets, and images
2. `## Tech Stack`
3. `## System Overview` (optional)
4. `## Repository Layout` (optional, 10+ directories only)
5. `## How it Works`
6. `## Getting Started`
7. `## License`

## Workflow

Copy this checklist and track progress:

```
README Progress:
- [ ] Step 1: Scan the repository
- [ ] Step 2: Read the codebase
- [ ] Step 3: Read it again and verify
- [ ] Step 4: Ask the user
- [ ] Step 5: Build the Tech Stack and diagrams
- [ ] Step 6: Draft the README
- [ ] Step 7: Check, and fix until it passes
- [ ] Step 8: Deliver
```

**Step 1: Scan the repository.**

```bash
python scripts/scan_repo.py path/to/repo
```

It prints its work directory, `WORK_DIR` below (in the system temp folder, never inside the repo), which holds `scan.md` and `layout.txt`. Read all of `scan.md`: the repo name the H1 must match, the directory count that decides Repository Layout, files to read first, badge candidates, dependencies, run commands, environment variable names, images, and the license.

**Step 2: Read the codebase.** Start with the agent docs (`CLAUDE.md`, `AGENTS.md`, `AGENT.md`), any existing README, the manifests, the entry points, and the largest source files `scan.md` lists. Then open every top-level directory. Write what you learn to `WORK_DIR/facts.md`:

- What the project is and who it helps, in plain words
- Its parts and how data moves between them
- The core algorithm or workflow, with real names, numbers, and limits
- How to install, configure, run locally, and deploy, including outside services and accounts

**Step 3: Read it again and verify.** Do this pass even when `CLAUDE.md` or an old README seems complete, because those docs and code change. Check every line of `facts.md` against the code (model names, weights, thresholds, ports, commands, env vars) and correct it. Then look for what the first pass missed: secondary directories, scripts, notebooks, tests, hardware code, deploy configs, `.env.example` files. Keep a list of the stale claims you found; the user wants to know.

**Step 4: Ask the user.** Ask only about details that neither the repository nor the user's request already answers. When something is missing, send one message with every question that applies, so the user answers once:

- Awards or achievements to mention, and links to include (live app, demo video, paper, article, notebook)
- Images: do they have screenshots or GIFs to add (URLs or files in the repo), and may you take screenshots yourself? Include no image and take no screenshot without an explicit yes. Images in the intro must number 1 or an even count. If you can't open an image they gave you, ask what it shows so the alt text is accurate.
- Any badges they want in the Tech Stack, and which editor or AI coding tools they used, if the stack needs padding to reach 16 badges
- The license, if it isn't MIT
- If a README exists: it will be replaced, so is there anything in it they want kept

If the user can't answer (an unattended run), use no images, include only awards and links that the repo or its old README states, use MIT, and list those choices in the report.

**Step 5: Build the Tech Stack and diagrams.** Render the badge rows with `badges.py` (see the Tech Stack rules below). For Repository Layout, fill every line of `layout.txt` and render it:

```bash
python scripts/scan_repo.py path/to/repo --render WORK_DIR/layout.txt
```

Draw the System Overview by hand (see the System Overview rules below).

**Step 6: Draft the README** as `WORK_DIR/README.md`, following the Writing rules and Section rules below. Read [references/example_readme.md](references/example_readme.md) first: it has a complete README, both How it Works formats, and the image and diagram patterns.

**Step 7: Check, and fix until it passes.**

```bash
python scripts/check_readme.py WORK_DIR/README.md --repo path/to/repo
```

`ERROR` lines break the format; fix each one and run it again. Act on `WARNING` lines too, unless the user asked for the thing being flagged. For length warnings, add what the step or section is missing (what happens and why) rather than filler, or cut detail into the code snippet. `NOTE` lines go in your report. Finish only on `PASS`.

**Step 8: Deliver.** Copy the README to the repo root as `README.md`, replacing any old one (git history keeps it). Then report to the user:

- Anything the checker's notes raised, such as a missing LICENSE file (offer to add it)
- Technologies left out because neither badge repository has them, and any requested badge you couldn't add
- Images you left out or still need, and any choices you made without their answer
- Stale facts you found in the old README or agent docs, so they can fix those too
- A mismatch between the folder name and the GitHub repo name, if `scan.md` notes one

## Writing rules

These apply to every sentence of prose in the README. The format rules in the next section decide where bullets, headings, and code go; these decide how the sentences read.

- **Never invent.** Every fact, number, name, and claim comes from the code or from the user. If a detail is missing, ask for it rather than filling the gap with something generic or impressive-sounding.
- **Make the reasoning explicit.** Say why with "because", "so", and "so that" instead of stating two facts and leaving the reader to connect them: "Requests are spaced 1.1 seconds apart because the API rate-limits bursts."
- **Write in medium-length sentences** that chain clauses with commas, "and", "but", and "so", the way someone explains a project out loud. Avoid both clipped fragments and long academic sentences.
- **Use plain transitions** such as "However,", "Yet,", "So", and "Finally,". Avoid stiff ones like "Furthermore," "Additionally," "Moreover," and "In conclusion."
- **No em dashes and no semicolons.** Restructure with a comma, a colon, or a new sentence.
- **No exclamation points**, anywhere.
- **Concrete beats evocative.** Use the real detail, such as a model name, an accuracy figure, a component, or a port, instead of adjectives like "amazing", "powerful", "seamless", or "cutting-edge".
- **No buzzwords or hype**: never "leverage", "synergy", "spearheaded", "revolutionary", "game-changing", or "passionate".
- **Open with the fact itself**, never a generic hook. Start with "Trail Map plans hiking routes from a photo of a trailhead sign", not "In today's fast-paced world" or "Have you ever wondered".
- **State limitations plainly.** If something isn't supported or a step is manual, say so flatly without apologizing or dramatizing it.
- **Be confident without boasting.** State outcomes and achievements as facts and let the numbers persuade.
- **Use technical vocabulary naturally.** Name frameworks, models, and components without over-explaining them, and keep the intro in plain words for a reader who hasn't seen the code.
- **Never pad to hit a length target.** If a step or section is short of its target, add the missing what or why from the code, or ask the user for more.

Before Step 7, reread the prose and ask whether it reads like a person who built the project wrote it or like a generated summary. Look for AI tells: perfectly parallel sentences, hedging, a summarizing tone, adjectives doing the work a specific detail should, and transitions that sound edited rather than spoken. Revise and reread, for at most 5 passes.

## Section rules

### Project name and intro

- The H1 is the repo name. Spacing and capitals may be prettified (`trail-map` becomes `# Trail Map`); the checker ignores both.
- One brief paragraph of 4-5 sentences, about 400-650 characters, on what the project is, what it does for its user, and why it matters. Leave out the stack, the mechanics, and fine-grained numbers; those live in later sections. "Trail Map plans a hiking route from a photo of a trailhead sign" belongs here; "routes are ranked by elevation gain and distance" belongs in How it Works. Name a technology only when it is the product itself.
- Achievements go at the end of the paragraph as their own sentence, with the achievement in bold: `Trail Map won **1st Place at HackState 2025**.` Bold is reserved for achievements, so the checker counts bold sentences separately from the 4-5.
- Links are bullets under the paragraph, a bold label with a colon and then the full URL, which GitHub makes clickable: `- **Live App:** https://example.com`.
- Images come last, after a `<br>` line. One image is an `<img>` with `width="100%"` and no height, so it keeps its full height. Two or more go in a `<table>` with two `<td>` per row and `count / 2` rows, each `<img width="100%">`; GitHub draws the cell borders. Give every image alt text describing what it shows.
- Refuse an odd number of images above one: tell the user an odd count leaves a hole in the table, and ask for one more image or which one to drop.

### Tech Stack

- No words, headings, or labels: only badges, centered, in exactly 4 rows of at least 4 badges.
- Each row holds one broad category (for example frontend, backend and data, AI/ML, hardware and dev tools); this is a guide, not a hard rule. Put the shorter rows first and last and the longer rows in the middle, like 4, 6, 5, 4.
- Every badge comes from [Badges4-README.md-Profile](https://github.com/alexandresanlim/Badges4-README.md-Profile), or from [Ileriayo/markdown-badges](https://github.com/Ileriayo/markdown-badges) when Badges4 lacks it. Never write or edit a badge URL yourself, including adding a version to its label. Render the block with:

  ```bash
  python scripts/badges.py render --row "React, TypeScript, Vite, Tailwind CSS" --row "shadcn/ui, React Router, Sentry, Node.js" --row "Python, Firebase, Google Cloud, PyTest" --row "npm, ESLint, Git, GitHub"
  ```

  It looks each name up (Badges4 first), checks the row rules, and prints the `<div align="center">` block to paste. `python scripts/badges.py find NAME ...` looks names up without rendering.
- Badges represent technology the project uses: languages, frameworks, libraries, databases, platforms, AI/ML tools, hardware, and dev tools. Confirm each one in the code, since a dependency can be listed but unused.
- When the real stack has fewer than 16 badges, fill the rows with dev tools the project genuinely used: Git, GitHub, its package manager, linter, formatter, and test runner (`scan.md` lists the ones it detected), then the editor and AI coding tools the user confirms. Never add a tool the project didn't use.
- When the user asks for a badge that neither repository has, tell them it can't be added, name the closest badges `badges.py find` suggests, and ask them to pick one from Badges4. Don't substitute a different technology's badge on your own.

### System Overview (optional)

- Include it when three or more components talk to each other (a frontend, an API, a database, an ML model, hardware, outside services). Skip it for a single script, library, or notebook.
- The section is one text diagram in a code block and nothing else. Show the system end to end: sources at the top, labeled arrows for how data moves (`POST /api/predict`, `httpsCallable`, `serial`), a box per major service listing what each part produces, and the user-facing output at the bottom. Keep lines under 100 characters.

### Repository Layout (optional)

- Include it only when `scan.md` reports 10 or more directories, and then usually do, since a reader navigating that many folders benefits from the map.
- List every directory, plus the key files a reader looks for (entry points, main config). Each entry gets a 4-7 word description after `<-`. The section is the rendered code block and nothing else.

### How it Works

- Choose the format from the project's shape:
  - **Steps (5-8)** for one workflow, algorithm, or pipeline that runs in order. Titles: `### Step 1: Read the trailhead sign`.
  - **Sections (3-5)** for a project made of distinct parts. Titles are the name only, no number: `### Route Ranking`.
- One optional line may sit under `## How it Works` before the first step or section, naming where the logic lives.
- Stay surface level and clear: what happens, in what order, and why it is designed that way. Put technical depth in a code snippet or an image rather than in long prose. Keep a number in the prose only when it defines the behavior (the 2-hour limit that filters out long routes); hyperparameters and tuning details go in the snippet. For example, "The sign reader is trained in two phases: first only the new output layer learns, then the rest of the model is fine-tuned at a low learning rate" rather than "Phase 2 unfreezes the top half of the backbone for up to 25 epochs, with a learning rate that warms up to 1e-4 and then decays along a cosine curve."
- Length: about 400 prose characters per step and about 900 per section. Keep paragraphs to two or three sentences, and turn parallel facts into bullets or bold lead-ins (`**Elevation score:** ...`). The checker measures both.
- Per step or section: at most 2 images (two go in the two-column table) and 1 code snippet of at most 12 lines. Across the whole section: at most 5 images and 5 snippets. A snippet is real code from the repo or a faithful simplification of it.
- An image per section helps readers most in the sections format; ask the user for screenshots that match each section.

### Getting Started

- Steps are bold numbered lines, never headings: `**1. Clone the repository**`, then a one-line explanation or a code block.
- Usual order: tools and outside services, clone, enter the directory, install dependencies, add environment variables, run.
- Name every outside platform beyond GitHub and an editor (a Firebase project, API keys, a Supabase bucket, Arduino IDE, the hardware) in the step where it is needed.
- Wherever commands differ by OS (venv activation, `cp` and `copy`, `python3` and `python`), give a macOS/Linux snippet and a Windows snippet under the same step, labeled `*macOS / Linux:*` and `*Windows:*`. Use one snippet when the commands are identical.
- When the project has a production path (`scan.md` lists its targets), the run step gets a `*Local:*` snippet and a `*Production:*` snippet. Skip production for projects that only run locally.
- Environment variable blocks list names with empty values. Never copy a value from a `.env` file.

### License

- `## License`, then the license name alone, such as `MIT`. Use MIT unless the user names another or the repo's LICENSE file says otherwise; the checker compares them.

## Scripts

All three use only the Python standard library.

| Script | Run | Purpose |
|---|---|---|
| `scripts/scan_repo.py` | `python scripts/scan_repo.py REPO` | Writes `scan.md` and `layout.txt` to a temp work directory |
| `scripts/scan_repo.py` | `... REPO --render layout.txt` | Prints the Repository Layout block with aligned `<-` descriptions |
| `scripts/badges.py` | `python scripts/badges.py find NAME ...` / `render --row ...` | Looks up and renders badges from the two allowed repositories |
| `scripts/check_readme.py` | `python scripts/check_readme.py README.md --repo REPO` | Reports every format rule the draft breaks |

The badge catalog, [references/badges.json](references/badges.json), is a snapshot of both badge repositories. Query it through `badges.py` rather than reading it. If a badge seems missing and the network allows, refresh the snapshot with `python scripts/badges.py update`.
