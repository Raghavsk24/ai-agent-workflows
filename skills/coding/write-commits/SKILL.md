---
name: write-commits
description: Writes git commit messages in the Conventional Commits 1.0.0 format (type, optional scope, description, optional body and footers). Use whenever a coding agent is about to run git commit, amend a commit, or draft a commit message or squash-merge title, including when the user says "commit this" or "commit my changes".
---

# Writing commit messages

Every commit message follows Conventional Commits 1.0.0, so history stays readable and tools can generate changelogs and version bumps from it. Apply this before every `git commit`, including amends and merge or squash titles.

## Format

```
<type>[optional scope][!]: <description>

[optional body]

[optional footer(s)]
```

## Workflow

Copy this checklist and track progress:

```
Commit Progress:
- [ ] Step 1: Inspect what is staged
- [ ] Step 2: Split if the change mixes types
- [ ] Step 3: Pick the type, scope, and breaking-change marker
- [ ] Step 4: Write the description, body, and footers
- [ ] Step 5: Check against the rules, then commit
```

**Step 1: Inspect what is staged.** Run `git status` and `git diff --staged`. Describe what is staged, not what the conversation was about. If nothing is staged, stage only the files that belong to this change. Never stage secrets or `.env` files.

**Step 2: Split if the change mixes types.** One commit carries one type. If the diff holds a feature plus an unrelated fix or refactor, make separate commits, staging each part with `git add -p` or by path. Do not join types in one message ("feat/fix:" is invalid).

**Step 3: Pick the type, scope, and breaking-change marker.**

| Type | Use for | SemVer |
|---|---|---|
| `feat` | A new feature for the application or library | MINOR |
| `fix` | A bug fix | PATCH |
| `docs` | Documentation only | none |
| `style` | Formatting, whitespace, semicolons; no behavior change | none |
| `refactor` | Restructuring that neither fixes a bug nor adds a feature | none |
| `perf` | A performance improvement | none |
| `test` | Adding or correcting tests | none |
| `build` | Build system or dependency changes | none |
| `ci` | CI configuration and scripts | none |
| `chore` | Maintenance that fits nowhere else (no source or test change) | none |
| `revert` | Reverting an earlier commit | none |

Use `feat` and `fix` only when they are literally true, because tooling keys on them. Use the repo's own types and scopes when its `git log` or commitlint config shows them; otherwise use the table above.

- **Scope** is optional: a noun for the part of the codebase touched, in parentheses, such as `fix(parser):` or `feat(auth):`. Reuse scopes already present in `git log --oneline -20`. Omit it when the change spans the whole project.
- **Breaking change**: if the commit breaks the public API or behavior consumers rely on, mark it with `!` immediately before the colon (`feat(api)!:`), a `BREAKING CHANGE:` footer, or both. Any type can be breaking.

**Step 4: Write the description, body, and footers.**

- **Description**: required, directly after `: `. A short summary in the imperative mood ("add", not "added" or "adds"), lowercase first letter, no trailing period, aiming for 50 characters and at most 72 for the whole first line. It says what changed.
- **Body**: optional, after one blank line, wrapped at about 72 characters. Add it when the diff does not explain itself: say why the change was needed and any consequence a reader would not guess. Skip it for self-evident changes. Free-form paragraphs are allowed.
- **Footers**: optional, after one blank line following the body. Each is `Token: value` or `Token #value`, with `-` in place of spaces in the token (`Reviewed-by: Z`, `Refs: #123`). A breaking-change footer is exactly `BREAKING CHANGE: <what breaks and how to migrate>` in uppercase.

**Step 5: Check against the rules, then commit.** Before running the commit, confirm:

- The first line matches `type(scope)!: description`, with the colon and one space after it.
- The type is lowercase and drawn from the table (or the repo's own set).
- Exactly one blank line separates the header from the body, and the body from the footers.
- A breaking change is marked with `!`, a `BREAKING CHANGE:` footer, or both.
- The message describes the staged diff and nothing else.

If any item fails, fix the message and check again. Pass multi-line messages with repeated `-m` flags (one per paragraph) or a heredoc, so the blank lines survive:

```
git commit -m "fix(parser): handle empty input" -m "The tokenizer returned null on empty strings, which crashed callers." -m "Refs: #123"
```

If the repo's pre-commit hooks or commitlint reject the message, read the error, fix the message, and commit again. Do not bypass hooks with `--no-verify`.

## Examples

Self-evident change, no body:

```
docs: correct spelling of CHANGELOG
```

Scoped feature:

```
feat(lang): add Polish language
```

Bug fix with a body and footers:

```
fix: prevent racing of requests

Introduce a request id and a reference to the latest request. Dismiss
incoming responses other than from the latest request.

Reviewed-by: Z
Refs: #123
```

Breaking change marked with `!` only:

```
feat(api)!: send an email to the customer when a product is shipped
```

Breaking change with a footer:

```
feat!: drop support for Node 6

BREAKING CHANGE: use JavaScript features not available in Node 6.
```

Revert, naming the reverted commits in a footer:

```
revert: let us never again speak of the noodle incident

Refs: 676104e, a215868
```

## Avoid

- Vague descriptions: `fix: bug fixes`, `chore: updates`, `feat: changes`.
- Messages that describe the conversation or the agent ("as requested", "Claude updated the file").
- A past-tense or capitalized description: `fix: Fixed the crash.`
- Several unrelated changes squeezed into one commit to save a step.
- A wrong type to dodge a version bump, or `chore` for something that changes behavior.

## Attribution lines

If the session or the user's instructions require an attribution trailer such as `Co-Authored-By:`, add it as the last footer, after one blank line following any other footers. It is a valid footer under the same rules.
