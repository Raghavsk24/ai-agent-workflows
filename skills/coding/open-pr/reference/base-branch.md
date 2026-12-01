# Resolving the base branch

Never guess. Work down this ladder and stop at the first rung that gives one unambiguous answer.

1. **The user named it** ("open a PR against staging"). Nothing below runs.
2. **An already-open PR for this branch.** Its actual base wins over everything else.

   ```bash
   gh pr view --json baseRefName
   ```

3. **A repo instruction.** `AGENTS.md`, `CLAUDE.md`, or `CONTRIBUTING.md` names the branch PRs target.
4. **`gh`'s per-branch setting.**

   ```bash
   git config branch."$(git branch --show-current)".gh-merge-base
   ```

5. **The branch's fork point.**

   ```bash
   git reflog show <branch> | grep 'branch: Created from'
   ```

   If the value after "Created from" is a branch name, that is the base. If it is a SHA, `HEAD`, or nothing, run `git branch -a --contains <sha>`, drop the branch itself and its own remote-tracking ref, and use the result only if exactly one candidate remains.
6. **Ask the user**, listing the real candidates: survivors from rung 5, branches checked out in sibling worktrees (`git worktree list`), and the repo's default branch (`gh repo view --json defaultBranchRef`) as one option among them, never pre-selected. Do not push or open the PR until they answer.

## Why not the default branch

`gh repo view --json defaultBranchRef` answers "what does `git clone` check out", not "what do PRs merge into". Many repos merge into `develop` or `staging`.

## Anti-patterns

- `git rev-parse --abbrev-ref @{u}` returns the branch's own upstream (`origin/feature-x`), not its base.
- `git symbolic-ref refs/remotes/origin/HEAD` often fails on ordinary clones; its absence does not mean there is no default branch.
- Several branches from `git branch -a --contains` is ambiguity. Picking the shortest name or "`main` if present" reintroduces the silent default; go to rung 6.
