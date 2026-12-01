<!--
  PR description skeleton. Fill every section with real content; delete a section
  only where SKILL.md says it does not apply. One line per paragraph, no hand-wrapping.
-->

## Summary

<One to three sentences: what this PR does and why it matters. Closes #<issue>.>

## Problem

<What was broken or missing, with evidence: file paths, error messages, measured numbers.>

## Solution

<How it was solved and why that approach: key decisions and trade-offs, not a retelling of the diff.>

<!-- Breaking change only: describe the migration here and add the footer below.
BREAKING CHANGE: <what breaks and how to migrate>
-->

## Screenshots

<!-- Only when the change is visible in the UI. See reference/screenshots.md. -->
<!-- ![Alt text](./path/to/screenshot.png) -->

## Test plan

### Automated

<!-- Exact commands and observed results, e.g. "npm test — 88/88 passed" -->

### Manual

<!-- Tickable scenarios for the reviewer, see reference/manual-test-cases.md. -->
<!-- Write "_None — <reason>_" when nothing observable changed. -->
<!--
#### 1. <Actor + outcome>

**Setup:** <environment, actor or role, data state>.

- [ ] <one concrete action>
- [ ] **Expected:** <the precise pass condition>
-->

## Checklist

<!-- Derived per repo, see SKILL.md. Example shape: -->
- [ ] `<test command>` — result: …
- [ ] Tests were added or updated for this change
- [ ] Documentation added or updated where it applies
- [ ] Commits signed off (`git commit -s`) — only if the repo requires DCO
- [ ] No secrets or live keys in the diff
