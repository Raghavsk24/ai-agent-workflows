# Settings

<!-- "repository-path: File path of the initialized repository
      browser-access: Allows agent access to use your computer and browser
      let-agent-apply: Allows agent to automatically apply without human approval
      spreadsheet-tracker: Link to spreadsheet you use to track applications (if any)
      spreadsheet-tracker-access: Give the agent read or write permissions" -->

repository-path =
browser-access = yes | no
let-agent-apply = yes | no
spreadsheet-tracker =
spreadsheet-tracker-access = read | write

<!-- "Optional. Blank means no.
      placeholder-mode: yes lets the agent type a clearly marked placeholder into a required field it has no answer for and keep filling the rest of the form. A row with a placeholder is never submitted, and the report lists every placeholder for you to replace.
      link-fallback: yes lets the agent put your GitHub, then your LinkedIn, into a website or portfolio field when website is blank. no leaves that field blank and never puts one kind of link into another kind of field.
      auto-check-boxes: yes lets the agent tick the required terms, privacy, consent and acknowledgement boxes on an application. The certification box is ticked only when let-agent-apply is yes. Optional marketing and email opt-ins are never ticked." -->

placeholder-mode = yes | no
link-fallback = yes | no
auto-check-boxes = yes | no

## Base resumes

<!-- "One row per resume in base/, named as the file without its extension. The agent picks the first row with one of its terms in the role's title, as a whole word. Separate several terms with semicolons. A * term covers every role the rows above do not, so put it last. Without a matching row the agent asks you which resume to use." -->

| Base resume | Role title contains |
|---|---|
| base-resume | * |
