# Manual test cases

`### Manual` under `## Test plan` tells a reviewer exactly what to try by hand, concretely enough to run without reading the diff. It complements `### Automated`, which holds commands and observed results.

## Contents

- When it applies
- Deriving scenarios
- Scenario shape
- Step rules
- Hard rules

## When it applies

Write scenarios when the diff changes behavior a person can observe: a UI path, an HTTP endpoint or route, a job or scheduled task, a CLI command, an email or webhook, or a migration with a visible effect.

It does not apply to a behavior-preserving refactor, dependency bump, CI or tooling change, docs-only change, test-only change, or type-only change. Say so in one line instead of dropping the subsection:

```markdown
### Manual

_None — this change has no observable surface: `OrderSerializer` was refactored with no behavior change, covered by the existing specs._
```

## Deriving scenarios

In order of preference:

1. The linked issue's acceptance criteria (`gh issue view <N> --json body`).
2. The PR's own Problem and Solution.
3. The diff: the paths touched and the behavior they change.

Skip anything a test added in this diff already asserts. Re-testing covered behavior by hand gets the section ignored.

## Scenario shape

```markdown
#### 1. A Viewer cannot delete a project

**Setup:** staging, signed in as a user with the Viewer role on project 42.

- [ ] Open `/projects/42/settings` and scroll to the "Danger zone" card
- [ ] Confirm the "Delete project" button is not rendered
- [ ] Request `DELETE /api/projects/42` directly with that session
- [ ] **Expected:** the button is absent, and the direct request returns 403 with a JSON error body, not 500 and not a redirect
```

- Title: `#### N. <actor + outcome>`, numbered from 1.
- `**Setup:**` is one line: environment, actor or role, data state.
- One observable action per `- [ ]` step.
- The last step is always `- [ ] **Expected:**` with a pass condition precise enough to fail on a near-miss.

## Step rules

- Name the exact route, screen, endpoint, or command, never "go to settings".
- Name the actor and the account state needed (role, plan, permissions).
- Name concrete data (ids, amounts, flags), preferring the repo's seed or fixture data; otherwise say what to create first.
- Anything not sourceable from the repo, issue, or conversation (a staging URL, test account, flag name) becomes a `TODO(author):` comment. Flag the missing detail only; still name the feature or route the step exercises.

```markdown
<!-- TODO(author): which staging account has the Admin role? -->
- [ ] Sign in as an Admin (account TBD, see TODO above) and open `/admin/exports/bulk`
```

## Hard rules

1. Never invent a credential, token, or real-looking email. Use placeholders such as `qa+viewer@acme.test`.
2. Every box ships unticked. You do not run manual tests.
3. No padding. Two real scenarios beat five padded ones; zero is correct when nothing qualifies.
