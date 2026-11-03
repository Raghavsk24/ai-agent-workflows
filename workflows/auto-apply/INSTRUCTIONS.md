# Auto Apply

The **Auto Apply Worflow** finds new jobs, writes a tailored resume for each one, and fills out the applications for you. It manages all applications through a repository that is initialized when this workflow is first run. The table below contains a description of each directory in the repository:

| Directory | Description |
|---|---|
| `master/` | Contains your master resume, at least one page long (its last page can stop anywhere). You can only have 1 master resume. |
| `base/` | Contains your base resume (1 page in length). You can have multiple base resumes for different roles |
| `tailored/` | Contains a tailored resume for each role that optimizes for keywords that the ATS uses |
| `archive/` | Contains archived tailored resumes sorted by application date |
| `logs/` | Contains the run logs and per-job records. It is gitignored, and the workflow keeps nothing else there |
| `inputs/` | Contains your profile, settings and any custom instructions you have the agent |
| `application-tracker.md` | Contains a table tracking every job you've applied to using this workflow|

## Getting started

### 1. Install what you need

- [Python](https://www.python.org/downloads/) 3.10 or newer
- [Git](https://git-scm.com/downloads)
- LaTeX: [MiKTeX](https://miktex.org/download) on Windows, [MacTeX](https://www.tug.org/mactex/) on Mac, or [TeX Live](https://www.tug.org/texlive/) on Linux
- An AI agent that can run commands. To fill out applications it also needs web access and a browser tool that can control your browser

### 2. Add your details

In the `workflows/auto-apply` folder:

1. Fill in `inputs/settings.md`. Set `repository-path` to the full path of the folder to create, for example `C:\Users\you\job-applications`. The optional settings are `placeholder-mode` (fill past a required question you have no answer for, with a marked placeholder), `link-fallback` (put your GitHub or LinkedIn in a website field when you have no website) and `auto-check-boxes` (tick required terms and consent boxes). All three default to no.
2. Fill in `inputs/candidate.md`.
3. Optionally add instructions in `inputs/system-instructions.md`.

### 3. Create your repository

Ask your agent:

> Run the workflow in WORKFLOW.md.

The agent checks your details, creates your repository, asks permission to download what the workflow needs, and stops. From now on, the agent works only in your new repository. 

The recommendation is to keep this repository private. However, if you decide to push changes onto a public repoitory, be aware that all personal details are exposed in the `candidate.md` in addition to your resumes. The best practice is to make a `.local` version that sits on your computer and commit a `.example` version to your repo.


### 4. Replace the placeholder resumes

The workflow will not run on the placeholder resumes. Each resume is a pair of files with the same name, a `.tex` and a `.pdf`.

1. Replace the text in `master/master-resume.tex` and `base/base-resume.tex` with your real resumes. Keep the first line, `\input{preamble}`. Your master resume must be at least one page long, and a base resume must fit on one page.
2. Rename `base/base-resume.tex` if you like, and add one `.tex` file to `base/` for each extra base resume, such as one for software roles and one for data roles.
3. Rebuild each PDF with the command below, using your own file name.

```bash
python scripts/workspace.py compile base/base-resume.tex
```

With more than one base resume, add a row for each to the base resume table in `inputs/settings.md`: the resume's name, and the words in a role's title that should get it. A `*` row, last, covers every other role. The agent asks you which base resume to use only for a role no row covers.

### 5. Run the Worklow

Ask your agent:

> Run the workflow in WORKFLOW.md.

1. The agent finds scrapes new jobs from your specified job listings sites. It skips jobs that are already in your application tracker, and it makes a tailored resume for each job that is a good fit for your profile. 
2. If you enable `browser-access`, the agent will open each application in the browser and fill it in for you. It will not apply by default unless you have turned that permission on. If you disable `browser-access`, you have to fill in the applications by yourself. 
3. Leave `let-agent-apply` off while you are starting out: the agent fills each application and leaves it open for you to review and submit. Once you have tuned the agent through `inputs/system-instructions.md`, turn it on to have the agent submit every application it filled out completely. It still asks you once per run, in one message, which of the ready applications to submit, unless your request already says to.
4. The agent will add each application that is submitted to the `application-tracker.md`. If you click apply on an application manually, the agent will not know. Inform the agent so that it adds the application to the tracker. Additionally, if you have an application tracker on another platform, set `spreadsheet-tracker` and `spreadsheet-tracker-access` in `inputs/settings.md` so the agent can update that one too.
5. The agent cannot sign in to an application site for you, and it cannot create an account. It finishes every application it has information for and lists the ones behind a login. Sign in to those sites in your browser, then ask the agent to fill the applications that needed a login.
6. All resume's in `tailored/` are moved to archive by the start of the first run on the next day.


## Updating the workflow

To get a newer version, copy `WORKFLOW.md`, `INSTRUCTIONS.md`, `requirements.txt`, `references/`, `scripts/` and `templates/` from the newer `workflows/auto-apply` folder over the ones here. Leave `inputs/` and your resumes as they are. New settings and `candidate.md` fields are optional: copy the ones you want from the newer `inputs/` files.

To use the workflow in a repository you already have, put it in a `workflow/` folder there and keep `master/` and `base/` at the repository's top level. The agent then works on that repository and creates nothing.

## Credits

The resume templates use [Jake's Resume](https://github.com/jakegut/resume) by Jake Gutierrez
