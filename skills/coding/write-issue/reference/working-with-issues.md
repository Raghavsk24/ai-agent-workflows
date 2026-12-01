# Working with GitHub issues

Contents: [Read an issue](#read-an-issue) · [Comment](#comment) · [Edit and relabel](#edit-and-relabel) · [Prioritize](#prioritize) · [Link to a PR](#link-to-a-pr) · [Split and nest](#split-and-nest) · [Close and reopen](#close-and-reopen)

Every action here changes shared state. Do it only when the user asked for it.

## Read an issue

Read the whole thread before acting: the body, every comment, labels, linked PRs, and state.

```bash
gh issue view <number> --comments
gh issue view <number> --json title,body,state,labels,assignees,milestone,comments,closedByPullRequestsReferences
```

Check the issue is still open, is not assigned to someone else, and has no open PR already fixing it. If another person is assigned or a PR exists, tell the user before starting work.

## Comment

Comment to add new evidence, answer a question, or report progress. Do not comment to say "+1" or "any update?".

```bash
gh issue comment <number> --body-file <file>
```

- Lead with the new information. For a duplicate, link the original: `Duplicate of #123`.
- When asking the reporter for missing information, list exactly what is needed (version, full log, minimal reproduction) as a numbered list.
- Post progress as short facts (`Reproduced on 2.4.1; root cause is the unchecked null in src/auth.py`), not narration.

## Edit and relabel

Edit in place rather than filing a replacement.

```bash
gh issue edit <number> --title "<title>" --body-file <file>
gh issue edit <number> --add-label bug --remove-label needs-triage
gh issue edit <number> --add-assignee @me --milestone "<name>"
```

Read the live body first and change only what the user asked. Never overwrite other people's text or remove their labels without being asked.

## Prioritize

Rank by impact and effort, then record the result as a label, milestone, and assignee.

| | Low effort | High effort |
|---|---|---|
| **High impact** | Quick win: do first | Big bet: plan, milestone, split |
| **Low impact** | Fill-in: do when idle | Avoid: close as `not planned` or defer |

- **Impact** is how many users it affects and how badly: data loss, security exposure, or a crash on a common path is high; a cosmetic glitch with a workaround is low.
- **Priority labels**: use `priority:high`, `priority:medium`, `priority:low` only if the repo already has them (`gh label list`). Creating a new label needs the user's yes.
- **Milestones** group issues into a release goal. Assign one only when it names a real release.
- **Assignees** make one person responsible. Assign only with the user's say-so.
- Use `needs-triage` or `needs-info` style labels only if they already exist.

## Link to a PR

- Closing keywords in a PR description (`Closes #12`, `Fixes #12`, `Resolves #12`) auto-close the issue on merge, but only when the PR targets the default branch. Repeat the keyword before each issue: `Closes #12, closes #13`. For a different repo, use `Fixes owner/repo#12`.
- Use `Refs #12` or `Related to #12` when merging should not close the issue.
- Start work from the issue with a linked branch: `gh issue develop <number> --checkout` (add `--name <branch>` to set the name; follow the repo's branch naming).
- Open the PR with the `open-pr` skill, and put the closing keyword in its Summary section.

## Split and nest

- File each independent piece as its own issue. Group them under a parent with sub-issues through the REST API (the `sub_issue_id` is the child's numeric `id`, not its issue number):

  ```bash
  gh api repos/{owner}/{repo}/issues/<parent>/sub_issues -F sub_issue_id="$(gh api repos/{owner}/{repo}/issues/<child> --jq .id)"
  ```

  If your `gh` build offers `gh issue edit --add-sub-issue`, prefer it. If the call errors (sub-issues unavailable on this host), list the children as a task list in the parent body: `- [ ] #14`. A parent holds up to 100 sub-issues.
- Mark ordering with `Blocked by #N` in the body.
- The CLI has no issue-type flag in older builds; use a label for the kind unless `gh issue create --help` lists `--type`.

## Close and reopen

Merging a PR with a closing keyword closes the issue; do not close it by hand too. Close manually only when the user asks.

```bash
gh issue close <number> --reason completed --comment "<what changed and where>"
gh issue close <number> --reason "not planned" --comment "<why>"
gh issue close <number> --duplicate-of <original>   # sets the reason to duplicate
gh issue reopen <number> --comment "<new evidence>"
```

Always give the reason and a one-line explanation. Before closing for a fix, confirm the fix is merged or released, not just committed locally.
