# Auto Apply

Auto Apply finds new jobs, writes a tailored resume for each one, and fills out the applications for you. Your resumes, your settings and the record of what you applied to all live in this repository.

| Folder or file | What it holds |
|---|---|
| `master/` | Your master resume. It can run longer than one page |
| `base/` | Your base resumes, one page each. Every tailored resume starts from one of these |
| `tailored/` | Today's tailored resumes, one folder per job |
| `archive/` | Earlier days' resumes, in folders named by date |
| `inputs/` | Your profile, your settings and any extra instructions for the agent |
| `application-tracker.md` | Every job you have applied to |

## Getting started

### 1. Install what you need

- [Python](https://www.python.org/downloads/) 3.10 or newer
- [Git](https://git-scm.com/downloads)
- LaTeX: [MiKTeX](https://miktex.org/download) on Windows, [MacTeX](https://www.tug.org/mactex/) on Mac, or [TeX Live](https://www.tug.org/texlive/) on Linux
- An AI agent that can run commands. To fill out applications it also needs web access and a browser tool that can control your browser

### 2. Create your repository

Open `inputs/settings.md` in the `workflows/auto-apply` folder and set `repository-path` to the full path of the folder to create, for example `C:\Users\you\job-applications`. Fill in only this field for now, then ask your agent:

> Run the workflow in WORKFLOW.md.

The agent creates your repository, installs everything the workflow needs on your computer, and stops. From now on, work only in your new repository. Edits to the original `workflows/auto-apply` folder no longer have any effect.

Keep this repository private if you put it on GitHub. It holds your resume and your answers to application questions.

### 3. Add your details

In your new repository:

1. Fill in `inputs/candidate.md`.
2. Fill in `inputs/settings.md`.
3. Optionally add instructions in `inputs/instructions/`.

| Setting | What it does |
|---|---|
| `browser-access` | `yes` lets the agent use your browser to fill out applications. `no` stops the workflow before it fills anything. With `yes`, your agent must have a browser tool installed |
| `let-agent-apply` | `yes` makes the agent submit every application it fills out completely. `no` leaves each one open for you to review and submit |
| `spreadsheet-tracker` | Optional link to your own application spreadsheet |
| `spreadsheet-tracker-access` | `read` skips jobs already in the spreadsheet. `write` also adds a row for each job you apply to. Be signed in to the spreadsheet in your browser |
| Base resumes table | Which base resume each role uses. To add a resume, add a row above the `*` row and put the resume in `base/` |

**Before you set `let-agent-apply` to `yes`:** many applications ask you to certify that your answers are true. With this setting on, the agent ticks those boxes for you and submits. Everything it enters comes from your files, so make sure `inputs/candidate.md` and your resumes are accurate. The agent may swap skills on your resume for closely related ones a posting asks for. To limit this to skills you really have, list them under `known-skills` in `inputs/candidate.md`.

In `inputs/candidate.md`, these fields may stay blank: `job-lists`, `preferred-name`, `address`, `gpa`, `linkedin`, `github`, `website`, `willing-to-relocate` and `known-skills`.

### 4. Replace the placeholder resumes

The workflow will not run on the placeholder resumes. Each resume is a pair of files with the same name, a `.tex` and a `.pdf`.

1. Replace the text in `master/master-resume.tex` and in each `.tex` file in `base/` with your real resumes. Keep the first line, `\input{preamble}`.
2. Rebuild each PDF with the command below, using your own file name. Base resumes must fit on one page.

```bash
python scripts/workspace.py compile base/swe-intern.tex
```

### 5. Run it

Ask your agent:

> Run the workflow in WORKFLOW.md.

## Each day

- The agent finds new jobs, skips those already in your tracker, and writes a tailored resume for each one in `tailored/`.
- When `browser-access` is `yes`, it opens each application in its own browser tab and fills it out.
- When `let-agent-apply` is `no`, review the tabs and submit the ones you want. Then tell the agent which ones you submitted, and it adds them to `application-tracker.md`.
- When `let-agent-apply` is `yes`, the agent submits for you and adds them itself.
- Applications that need a login or an answer the agent doesn't have are left for you. The agent lists what each one needs.
- The next day's first run moves the previous day's resumes to `archive/`.

You can schedule the agent to run this every morning. If nobody is there to answer it, the agent stops at the first step that needs you. To finish later the same day, ask it to continue today's applications.

## Updating the workflow

To get a newer version, copy `WORKFLOW.md`, `INSTRUCTIONS.md`, `requirements.txt`, `references/`, `scripts/` and `templates/` from the newer `workflows/auto-apply` folder over the ones here. Leave `inputs/` and your resumes as they are.

## Credits

The resume templates use [Jake's Resume](https://github.com/jakegut/resume) by Jake Gutierrez, under the MIT License.
