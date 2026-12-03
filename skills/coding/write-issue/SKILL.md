---
name: write-issue
description: Opens a well-formed GitHub issue (bug report, feature request, or task) with a specific title, reproducible evidence, labels, and assignee, then works with it through triage, linking, commenting, and closing. Use when the user says "open an issue", "file a bug", "log this as an issue", "create a ticket", "triage this issue", or asks to comment on, link, or close a GitHub issue.
---

# Writing a GitHub issue

File one issue per problem: a title a maintainer can scan in a list, a body that lets a stranger act without the conversation, and evidence you actually observed. This skill creates and edits issues on GitHub, so every "ask" below means stop until the user answers.

**Authorization.** A request to open or file an issue covers searching for duplicates and creating that issue. Commenting on, editing, closing, or reopening an existing issue needs the user to ask for that action. If the user only asked for a draft, print the title and body and stop before creating.

**Security reports.** If the finding is an exploitable vulnerability or leaks a secret, do not open a public issue. Point the user to the repo's `SECURITY.md` or the private advisory form (`https://github.com/<owner>/<repo>/security/advisories/new`) and stop.

## Workflow

Copy this checklist and track progress:

```
Issue Progress:
- [ ] Step 1: Preflight
- [ ] Step 2: Search for duplicates
- [ ] Step 3: Read repo conventions and templates
- [ ] Step 4: Gather evidence
- [ ] Step 5: Write the title and body
- [ ] Step 6: Self-check, then create
- [ ] Step 7: Report the issue URL
```

**Step 1: Preflight.**

```bash
gh auth status                                        # missing or logged out: see "When gh is unavailable"
gh repo view --json nameWithOwner,hasIssuesEnabled    # confirm the target repo; issues must be enabled
```

If the working directory has several remotes (fork plus upstream), ask which repo receives the issue. Pass `--repo <owner>/<repo>` to every `gh` call when it differs from the current checkout.

**Step 2: Search for duplicates.** Search open and closed issues with two or three keyword sets (the error message, the component, the symptom):

```bash
gh issue list --state all --search "<keywords>" --limit 15 --json number,title,state,url
```

If a match covers the same problem, do not file a new issue. Report the match and offer to add a comment with the new evidence (see [reference/working-with-issues.md](reference/working-with-issues.md)). A closed match that was fixed in an older release but now reproduces is a regression: file new and link it (`Regression of #123`).

**Step 3: Read repo conventions and templates.** A repo's own rules outrank this skill's defaults.

1. Read `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, and `SECURITY.md` if present.
2. List `.github/ISSUE_TEMPLATE/`. A Markdown template (`*.md`) is filled in section by section. A YAML issue form (`*.yml`) lists fields under `body:`; write one answer per field, in field order, using each field's `label` as the heading. If `config.yml` sets `blank_issues_enabled: false`, you must use a template. If more than one template fits, pick the closest and say which in your report.
3. Match the title style actually in use: `gh issue list --state all --limit 20 --json title,labels`.
4. Note the repo's labels: `gh label list --limit 100`.

With no template, use [assets/bug-report.template.md](assets/bug-report.template.md), [assets/feature-request.template.md](assets/feature-request.template.md), or [assets/task.template.md](assets/task.template.md).

**Step 4: Gather evidence.** Collect only what you observed, never what you assume.

- **Bugs:** reproduce it yourself first. Record the exact commands or clicks, the exact error text, and the environment (see [Environment](#environment)). Cut the reproduction to the fewest steps that still fail; if it needs a project, make the smallest one that shows it. If you could not reproduce it, say so in the body and describe how often and under what conditions it was seen.
- **Features:** state the user problem before the solution. Find the code or doc that shows today's behavior.
- **Code references:** link to a permalink (a commit SHA, not a branch name) so the lines stay correct after the code changes: `https://github.com/<owner>/<repo>/blob/<sha>/path/file.py#L10-L20`. Get the SHA with `git rev-parse HEAD` and confirm it is pushed. A bare URL on its own line renders the snippet inline.
- **Redact** tokens, API keys, passwords, cookies, internal hostnames, and personal data from every log, URL, and screenshot before they enter the body.

**Step 5: Write the title and body.** Follow [Title](#title) and [Body](#body).

**Step 6: Self-check, then create.** Run the [self-check](#self-check), write the body to a temp file, then:

```bash
gh issue create --title "<title>" --body-file <file> --label <l1>,<l2> [--assignee @me] [--milestone "<name>"]
```

Always use `--body-file`, never `--body "...\n..."`. Use only flags listed by `gh issue create --help`; some manuals mention `--type`, `--parent`, and `--blocked-by`, which older `gh` builds lack.

**Step 7: Report.** Give the issue URL, labels applied, and anything left for the user (a missing screenshot, an unreproduced step, a label that does not exist).

## Title

- One specific sentence naming the symptom and its trigger: `Login button crashes the app when both fields are empty`, never `Login bug` or `Error with app`. Maintainers read titles in list views and skip vague ones.
- Under about 70 characters, imperative or descriptive, no trailing period, no ticket-style filler (`URGENT`, `Help`, `Question`).
- Match the style of recent titles from Step 3. With no history to match, prefix the kind: `Bug: ...`, `Feature: ...`, `Docs: ...`. If the repo uses labels or issue types for the kind, leave the prefix off.
- Put the kind in a label, not in capital letters.

## Body

Fill every section of the chosen template with real content. A section that does not apply keeps its heading and says `_N/A, <reason>_`; never delete it silently.

**Exception: screenshots.** With no screenshot to include, leave the screenshots section out of the body entirely: no heading, no `_N/A_`, no "none" note, no placeholder image link. This also applies when a repo template or issue form has a screenshots section. Include the section only when you have a real image file or URL to put in it.

**Formatting rules.**

- Each prose paragraph is one line in the source. GitHub wraps it; never hand-wrap. Newlines are for headings, list items, tables, code fences, and blank lines.
- Number reproduction steps. Be literal: `Type "abc" in the Email field`, not `enter some text`.
- Put logs, stack traces, and commands in fenced code blocks with a language tag. Trim to the relevant lines; if more than about 30 lines add value, wrap them in `<details><summary>Full log</summary>` ... `</details>`.
- Attach screenshots only when they show something text cannot (layout, rendering). Never use a screenshot of text; paste the text.
- Write for a reader with no access to this conversation. Never write "as discussed", "as requested", or "Claude found".
- Separate fact from guess. Observed behavior goes in the main sections; a suspected cause goes under `### Possible cause` and is worded as a hypothesis.
- Keep to one problem. If you found two, file two issues and link them (`Related to #N`).
- Do not `@mention` people or teams unless the user named them. Mentions send notifications.

### Environment

Capture real values, not placeholders. Run what applies:

```bash
git rev-parse --short HEAD        # commit under test
git describe --tags --always      # version or nearest tag
node --version; python --version  # runtimes actually used
```

Add OS and version, browser and version for web bugs, and the exact package or app version from the lockfile or `--version`. List only what could affect the bug.

### Feature requests and tasks

State the problem and who has it (`As a <role>, I need <capability> so that <outcome>`), then the proposed change, then acceptance criteria: a checklist of observable, testable conditions that decide when the issue is done (`- [ ] Running \`cli export --format csv\` writes a header row`). List alternatives considered and what is out of scope. For a beginner-friendly issue, make the scope self-contained, name the files to touch, and do not make it depend on another issue.

## Labels, priority, and assignee

- Pick labels only from `gh label list`. An empty label set beats an invented or weak match. Typical set: one kind label (`bug`, `enhancement`, `documentation`, `question`) plus a priority label if the repo uses `priority:*` labels.
- Set a priority only when the repo already has priority labels, and only from evidence: user-facing breakage, data loss, or a security impact is `priority:high`; a workaround exists or few users are affected is `priority:medium`; cosmetic or nice-to-have is `priority:low`. When unsure, leave priority off for the maintainers to set. See [reference/working-with-issues.md](reference/working-with-issues.md) for the impact/effort matrix.
- Assign `--assignee @me` only when the user said they will do the work. Never assign other people unprompted.
- Add a milestone only if the user names one or the repo's `CONTRIBUTING.md` requires it; list them with `gh api repos/{owner}/{repo}/milestones --jq '.[].title'`.

## Self-check

Before creating, confirm:

- The title names a symptom and trigger, with no filler, and matches the repo's style.
- Duplicate search from Step 2 was done and its result is stated in your report.
- Reproduction steps are numbered, literal, and were run by you, or the body says they were not.
- Expected and actual behavior are both stated, and they differ.
- Every log, version, and path in the body was copied from real output; none is invented.
- No secrets, tokens, or personal data appear anywhere, including screenshots and URLs.
- Every label exists in `gh label list`.
- A screenshots section appears only if it contains a real screenshot.
- No two consecutive prose lines exist in the body (a hand-wrap); join them.

If any item fails, fix it and check again.

## Working with an existing issue

Read, comment, edit, link to a PR, split, and close issues by following [reference/working-with-issues.md](reference/working-with-issues.md). Read the whole thread with `gh issue view <number> --comments` before acting on or replying to any issue.

## When gh is unavailable

If `gh` is missing or unauthenticated, do not fail. Print the resolved title, labels, and body in full, give the browser URL `https://github.com/<owner>/<repo>/issues/new` (add `?template=<file>` for a named template), tell the user to run `gh auth login`, and offer to run `gh issue create` once authenticated.

## Avoid

- Filing a duplicate, or filing without searching first.
- Opening a public issue for a security vulnerability.
- Vague titles (`Bug`, `It doesn't work`), or a body that only says "it broke".
- Bundling several problems into one issue.
- Inventing a label, version, log line, reproduction step, or screenshot URL.
- Pasting secrets, or raw multi-hundred-line logs without `<details>`.
- Commenting on, closing, reassigning, or relabeling issues the user did not ask you to touch.
