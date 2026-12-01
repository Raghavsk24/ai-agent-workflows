---
name: open-pr
description: Opens (or updates) a GitHub pull request with a Conventional Commits title, an evidence-backed description, and a verification checklist, after a coding agent finishes a feature, task, or fix. Use when work is done and ready for review, or when the user says "open a PR", "create a pull request", "ship this branch", or asks to fix a PR's title or description.
---

# Opening a pull request

Open one PR per finished unit of work: a title that reads like a changelog entry, a description a reviewer can act on without reading the conversation, and a checklist that only claims what was actually run. This skill commits, pushes, and creates or edits a PR on GitHub, so every rule below that says "ask" means stop until the user answers.

**Authorization.** A request to open a PR, or finishing work under this skill, covers committing pending changes, pushing the feature branch, and creating or editing its PR. If the user only asked to draft or preview a PR, print the title and body and stop before pushing.

## Workflow

Copy this checklist and track progress:

```
PR Progress:
- [ ] Step 1: Preflight
- [ ] Step 2: Resolve the base branch
- [ ] Step 3: Read repo conventions and gather the diff
- [ ] Step 4: Commit and push
- [ ] Step 5: Write the title and description
- [ ] Step 6: Self-check, then create or edit the PR
- [ ] Step 7: Report the PR URL
```

**Step 1: Preflight.**

```bash
git branch --show-current                               # never open a PR from the base branch
git status                                              # pending changes to commit?
gh pr view --json number,url,baseRefName 2>/dev/null   # PR already exists? edit it, never duplicate
gh auth status                                          # gh missing or logged out: see "When gh is unavailable"
```

On the base branch (`main`, `develop`, or the repo's release branch), create a feature branch named for the change before continuing. If `gh pr view` succeeds, go to "Existing PR".

**Step 2: Resolve the base branch.** Never assume it is the repo's default branch. Follow [reference/base-branch.md](reference/base-branch.md); it ends in asking the user when evidence does not converge.

**Step 3: Read repo conventions and gather the diff.** Read `AGENTS.md`, `CLAUDE.md`, and `CONTRIBUTING.md` if present: a repo's own PR rules, title style, and commit rules outrank this skill's defaults. Then gather the real change:

```bash
git diff --stat origin/<base>...HEAD
git log origin/<base>..HEAD --oneline
gh pr list --state merged --limit 20 --json title   # title style actually in use
```

**Step 4: Commit and push.** Commit pending work following the `write-commits` skill if installed, otherwise Conventional Commits. If the repo requires a Developer Certificate of Origin (a `DCO` bot or check, a `Signed-off-by` line in recent `git log`, or CONTRIBUTING.md saying so), sign every commit with `git commit -s`. Then `git push -u origin <branch>`. Never force-push unless the user asked.

**Step 5: Write the title and description.** Follow [Title](#title) and [Description](#description) below. Write the body to a temp file with the template in [assets/pr-description.template.md](assets/pr-description.template.md).

**Step 6: Self-check, then create or edit.** Run the [self-check](#self-check). Then:

```bash
gh pr create --base <base> --title "<title>" --body-file <file> --assignee @me [--label <l1>,<l2>] [--draft]
```

Always pass the body with `--body-file`, never `--body "...\n..."`. Add `--draft` only if the work is incomplete or the user asked.

**Step 7: Report.** Give the PR URL, base branch, and anything left for the user (an unattached screenshot, a `TODO(author):` line, an unrun check).

## Title

Format: `<type>(<optional scope>): <description>`, Conventional Commits.

| Type | Use for |
|---|---|
| `feat` | A new feature |
| `fix` | A bug fix |
| `docs` | Documentation-only changes |
| `refactor` | A change that neither fixes a bug nor adds a feature |
| `test` | Adding or updating tests |
| `chore` | Build process, dependencies, or tooling |

- Use these six by default. If the merged-PR titles from Step 3 show other types (`perf`, `ci`, `build`, `style`, `revert`), use them where they fit.
- Scope names the area touched (`fix(history):`, `feat(worker):`). Reuse scopes seen in merged titles.
- Imperative mood ("Add", never "Added" or "Adds"), no trailing period, specific. `fix(history): Resolve deadlock in workflow execution` is good; `fix: bug fixes` is not.
- Match the casing of recent merged titles. With no history to match, capitalize the first word after the colon, as `feat(worker): Add batch processing API`.
- **Breaking change**: add `!` after the type or scope (`feat(api)!: Remove deprecated request field`), put a `BREAKING CHANGE:` footer in the body, and describe the migration in the description. If the change alters a schema or a public interface and the repo has a breaking-change PR template (look in `.github/`), fill it in: impact analysis, testing, rollout, and rollback plans.

## Description

If the repo has `.github/pull_request_template.md` (or `.github/PULL_REQUEST_TEMPLATE/`), ask once whether to use it as-is or replace it with the structure below. Do not choose silently.

Default structure, in this order:

| Section | Contents |
|---|---|
| `## Summary` | 1-3 sentences: what the PR does and why it matters. Link the issue here with `Closes #123` or `Refs #123` when one exists. |
| `## Problem` | What was broken or missing, with evidence: file paths, error messages, measured numbers. |
| `## Solution` | How it was solved and why that approach. Key decisions and trade-offs, not a retelling of the diff. |
| `## Screenshots` | Required only when the diff touches a UI path. See [reference/screenshots.md](reference/screenshots.md). |
| `## Test plan` | `### Automated`: exact commands and observed results (`88/88 passed`). `### Manual`: tickable scenarios for the reviewer, see [reference/manual-test-cases.md](reference/manual-test-cases.md). |
| `## Checklist` | Derived from the repo, see below. |

**Formatting rules.**

- Each prose paragraph is one line in the source. GitHub wraps it; never hand-wrap at 80 or 100 columns. Newlines are only for headings, list items, tables, code fences, and blank lines between blocks.
- Never paste the whole diff. `git diff --stat` and `git log` are for your context, not the body.
- Write in English unless the repo's `AGENTS.md`/`CLAUDE.md` names another language or the user does for this PR. The language of the conversation is not an input.

**Deriving the checklist.** Emit an item only for what the repo actually has, and fill each with the observed result:

1. Verification commands found in `package.json` scripts, `Makefile`, `Rakefile`, `justfile`, or `bin/`: one line per command, then run it and record the result (`- [x] npm test — 88/88 passed`). Ask before running anything slow or destructive.
2. Tests added or updated: ticked only if the diff touches a test file.
3. Documentation updated: only if the repo has docs this change plausibly touches.
4. Commits signed off (`git commit -s`): only if the repo requires DCO.
5. No secrets or live keys in the diff: always included; check the actual diff.

Tick a box only for something actually run or added. An item that does not apply keeps its wording and appends `— N/A, <reason>`; never delete it or replace it with a bare `N/A`.

## Self-check

Before creating or editing, confirm:

- The title matches `type(scope): Description` with a type from the table or the repo's own set.
- No two consecutive prose lines exist in the body (a hand-wrap); join them.
- Every checked box corresponds to a command you ran or a file you changed.
- Any breaking change carries `!`, a `BREAKING CHANGE:` footer, and a migration note.
- The description describes this diff, not the conversation ("as requested", "Claude changed...").

If any item fails, fix it and check again.

## Existing PR

When Step 1 found an open PR, update it in place and never call `gh pr create` again:

```bash
gh pr edit <number> --title "<title>" --body-file <file>
```

If the user asked only for a title or description fix, touch only that: no new commits, no checklist rerun. Read the live state first (`gh pr view <number> --json title,body,baseRefName,labels`) and do not overwrite sections the user did not ask you to change.

## Labels and assignee

Self-assign with `--assignee @me`. Pick labels only from `gh label list`; an empty label set beats an invented or weakly matching one.

## When gh is unavailable

If `gh` is missing or unauthenticated, do not fail. Push the branch if requested, print the resolved title, body, and checklist in full, and tell the user to run `gh auth login` (or open the PR in the browser with that text). Offer to run `gh pr create` once authenticated.

## Avoid

- Opening a PR while standing on the base branch, or assuming the base is `main`.
- Duplicating a PR that already exists for the branch.
- Bundling unrelated changes into one PR; ask whether to split.
- Ticking boxes for checks that were not run, or inventing a screenshot URL, label, credential, or test step.
- `--no-verify`, `--force`, or skipping failing CI checks to get the PR open.
