# Screenshots and video

## Contents

- When a screenshot is required
- Getting the image
- Attaching with the GitHub CLI
- What not to do

## When a screenshot is required

The diff touches a UI path: an `apps/web` or `apps/mobile` directory, `resources/views`, `templates/`, or component files. A repo with no UI never needs one; mark the checklist line `— N/A, not a UI change`.

## Getting the image

Stop at the first rung that yields a file on disk.

1. A path the user already gave.
2. An end-to-end artifact already on disk: `playwright-report/**/*.png`, `test-results/**/*.png`, `cypress/screenshots/**/*.png`.
3. A live capture, only after confirming with the user and only if the app is already running and reachable. Never start infrastructure (`docker compose up`, a dev server, a deploy) just to take a screenshot.
4. Ask the user, and leave an explicit placeholder in the description meanwhile:

   ```markdown
   <!-- TODO(author): attach a screenshot of the updated settings page here -->
   ```

The image only needs to exist locally long enough to upload. It is never added to the git tree.

## Attaching with the GitHub CLI

`gh` 2.99.0 and later has an `--attach` flag that uploads a local image or video and puts its URL in the body.

```bash
gh --version   # needs >= 2.99.0
```

Reference the local path in the body first, so the URL lands in place with its alt text:

```markdown
## Screenshots

![Login error state](./screenshots/login-error.png)
```

```bash
gh pr create --base main --title "fix(auth): Show inline error on failed login" \
  --body-file body.md \
  --attach './screenshots/login-error.png#Login error state'

gh pr edit 123 --attach './screenshots/login-error.png#Login error state'
```

Alt text follows `#`. Repeat `--attach` once per file. A file attached but never referenced in the body is appended at the end of the PR.

Supported: PNG, JPEG, GIF, WebP, SVG, MP4, MOV, WebM. Limit 10 MB for images; video 10 MB on Free plans, 100 MB on paid. Needs write access; not supported on GitHub Enterprise Server.

If `gh` is older than 2.99.0, stop: tell the user to upgrade and rerun `gh pr edit --attach`, and leave the placeholder. Use no other upload path.

## What not to do

- Do not use the undocumented `uploads.github.com` endpoint or the GitHub MCP server (it has no attachment support).
- Do not host the image externally or as a base64 data URI unless the user asks.
- Do not commit the screenshot into the repo to link it via `raw.githubusercontent.com`; that adds a review-only binary to history permanently.
- Do not invent an image or video URL. An unavailable screenshot is a placeholder and a question.
