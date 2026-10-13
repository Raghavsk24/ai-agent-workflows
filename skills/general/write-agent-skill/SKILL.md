---
name: write-agent-skill
description: Writes, restructures, and reviews SKILL.md files for agent skills following Anthropic's skill authoring best practices, covering the name and description fields, concise body writing, degrees of freedom, progressive disclosure with reference files, workflows, bundled scripts, and evaluations. Use when creating a new skill, turning a repeated workflow into a skill, editing or splitting an existing SKILL.md, writing a skill's name or description, or reviewing a skill before sharing it.
---

# Writing agent skills

A skill is a directory containing a SKILL.md and optional bundled files. Claude loads it in three stages, and every authoring decision follows from this:

1. `name` and `description` of every installed skill are pre-loaded into the system prompt.
2. SKILL.md is read only when the skill becomes relevant.
3. Other files are read only when SKILL.md points Claude to them. Scripts are executed, so only their output enters context.

## Where skills live

Create every new skill at `ai-agent-workflows/skills/<category>/<skill-name>/SKILL.md`. Put it in an existing category directory when one fits (for example `general/`), and create a new category only when none does. The skill's directory name must equal its `name` field.

## Workflow

Copy this checklist and track progress:

```
Skill Progress:
- [ ] Step 1: Identify the gap
- [ ] Step 2: Write three evaluations
- [ ] Step 3: Write the frontmatter
- [ ] Step 4: Write the body
- [ ] Step 5: Split into reference files if needed
- [ ] Step 6: Run the quality checklist
- [ ] Step 7: Test and iterate
```

**Step 1: Identify the gap.** Find what Claude gets wrong or lacks without the skill: context the user keeps repeating, rules Claude forgets, a sequence that breaks when done out of order. The skill exists to fill that gap and nothing else. If the skill comes from a task just completed in the conversation, extract the reusable parts: table names, field definitions, filtering rules, stated preferences, common patterns.

**Step 2: Write three evaluations** before writing extensive instructions, so the skill solves observed failures rather than imagined ones. Each evaluation is a realistic request plus observable expected behavior:

```json
{
  "skills": ["processing-pdfs"],
  "query": "Extract all text from this PDF file and save it to output.txt",
  "files": ["test-files/document.pdf"],
  "expected_behavior": [
    "Reads the PDF using an appropriate PDF library or command-line tool",
    "Extracts text from every page without skipping any",
    "Saves the extracted text to output.txt in a readable format"
  ]
}
```

**Step 3: Write the frontmatter.** Follow [Frontmatter](#frontmatter).

**Step 4: Write the body.** Write the minimum that closes the gap from Step 1. Follow [Writing the body](#writing-the-body).

**Step 5: Split into reference files** when the body approaches 500 lines or when large sections apply only to some tasks. Follow [Progressive disclosure](#progressive-disclosure).

**Step 6: Run the [quality checklist](#quality-checklist).** Fix each failed item, then run the checklist again. Proceed only when every applicable item passes.

**Step 7: Test and iterate.** Run the evaluations with a fresh instance that has the skill loaded, and compare against a run without it. Watch how Claude navigates the skill:

- Reads files in an unexpected order: the structure is not intuitive.
- Misses a reference to an important file: make the link more explicit or prominent.
- Rereads the same reference file every time: move that content into SKILL.md.
- Never opens a bundled file: it is unnecessary or poorly signaled.
- Skips a rule the skill states: make it more prominent or restructure the workflow around it.

Fix the specific gap observed and retest. Test with every model the skill will run on: Haiku may need more guidance, while Opus is hurt by over-explaining.

## Frontmatter

```yaml
---
name: processing-pdfs
description: Extracts text and tables from PDF files, fills forms, and merges documents. Use when working with PDF files or when the user mentions PDFs, forms, or document extraction.
---
```

### `name`

- Maximum 64 characters; lowercase letters, numbers, and hyphens only.
- No XML tags. Must not contain the reserved words "anthropic" or "claude".
- Use one naming pattern across the collection. Gerund form (`processing-pdfs`) is preferred; noun phrases (`pdf-processing`) and action form (`process-pdfs`) are acceptable. This repo already uses action form (`write-agent-skill`), so match it.
- Avoid vague names (`helper`, `utils`, `tools`) and generic ones (`documents`, `data`, `files`).

### `description`

The description is the only thing Claude sees when choosing among potentially 100+ skills. It decides whether the skill is ever used.

- Non-empty, maximum 512 characters, no XML tags.
- Always third person, because it is injected into the system prompt. Write "Processes Excel files and generates reports", never "I can help you process Excel files" or "You can use this to process Excel files".
- State both what the skill does and when to use it. Name the concrete triggers: file types, key terms, and phrases a user would say.

Good:

```yaml
description: Generate descriptive commit messages by analyzing git diffs. Use when the user asks for help writing commit messages or reviewing staged changes.
```

Bad: `Helps with documents`, `Processes data`, `Does stuff with files`.

## Writing the body

### Be concise

Claude is already very smart. Once SKILL.md loads, every token competes with the conversation and other context, so add only what Claude does not already know. For each paragraph ask: does Claude need this explanation, and does it justify its token cost?

Good (about 50 tokens):

````markdown
## Extract PDF text

Use pdfplumber for text extraction:

```python
import pdfplumber

with pdfplumber.open("file.pdf") as pdf:
    text = pdf.pages[0].extract_text()
```
````

Bad: a paragraph explaining what a PDF is, that libraries exist, and how to install one before reaching the code.

### Match freedom to fragility

| Freedom | Form | Use when | Example |
|---|---|---|---|
| High | Text instructions and heuristics | Several approaches are valid; the right one depends on context | Code review |
| Medium | Pseudocode or a script with parameters | A preferred pattern exists; some variation is fine | Report generation |
| Low | An exact command, few or no parameters | The operation is fragile, consistency is critical, or the sequence is fixed | Database migration |

A narrow bridge with cliffs on both sides gets exact guardrails ("Run exactly this script. Do not modify the command or add flags."). An open field gets general direction and trust.

### Content rules

- **Give one default, not a menu.** "Use pdfplumber for text extraction. For scanned PDFs requiring OCR, use pdf2image with pytesseract instead." Never list five interchangeable libraries.
- **Use one term per concept.** Always "field", never a mix of "field", "box", "element", "control". Always "extract", never a mix with "pull", "get", "retrieve".
- **Keep it timeless.** No "before August 2025, do X". Describe the current method, and put deprecated approaches in a collapsed "Old patterns" section:

  ```markdown
  ## Old patterns

  <details>
  <summary>Legacy v1 API (deprecated 2025-08)</summary>

  The v1 API used: `api.example.com/v1/messages`
  </details>
  ```

- **Make examples concrete**, with real file names, commands, and values.
- **Use forward slashes** in every path (`reference/guide.md`), even on Windows.
- **Use fully qualified MCP tool names** in `ServerName:tool_name` form, such as `GitHub:create_issue`. Without the server prefix Claude may not find the tool.

### Patterns

Pick the pattern that fits the task; most skills use one or two.

**Workflow with checklist.** For multi-step tasks, give numbered steps plus a checklist Claude copies into its response and ticks off (as in [Workflow](#workflow) above). Clear steps stop Claude from skipping validation.

**Feedback loop.** Validate, fix, repeat; proceed only when validation passes. The validator can be a script (`python scripts/validate.py unpacked_dir/`) or a reference document Claude checks against (`STYLE_GUIDE.md`).

**Template.** Match strictness to the need. For data formats and API responses, write "ALWAYS use this exact template structure" and give it. Where adaptation helps, write "Here is a sensible default format, but use your best judgment" and mark which sections may change.

**Examples.** When output quality depends on style, give input/output pairs:

````markdown
**Example 1:**
Input: Added user authentication with JWT tokens
Output:
```
feat(auth): implement JWT-based authentication

Add login endpoint and token validation middleware
```
````

**Conditional workflow.** Start with a decision point that routes to a sub-workflow ("Creating new content? Follow the creation workflow. Editing existing content? Follow the editing workflow."). When the branches grow large, move each into its own file and tell Claude which to read for which case.

## Progressive disclosure

SKILL.md is the overview and table of contents; detail lives in files Claude opens only when the task needs them. Bundled files cost no context until read, so full API docs, long example sets, and large datasets belong in them rather than in SKILL.md.

- Keep the SKILL.md body under 500 lines.
- Link every reference file directly from SKILL.md. References nested inside other references may be only partially read (for example with `head -100`), so Claude ends up with incomplete information.
- Give any reference file longer than 100 lines a table of contents at the top, so a partial read still shows its full scope.
- Name files by content (`form_validation_rules.md`, not `doc2.md`) and organize directories by domain or feature (`reference/finance.md`, `reference/sales.md`).

Example layout:

```
bigquery-skill/
├── SKILL.md            overview and navigation
└── reference/
    ├── finance.md      revenue, billing metrics
    ├── sales.md        opportunities, pipeline
    └── product.md      API usage, features
```

Linking from SKILL.md:

```markdown
**Finance**: Revenue, ARR, billing. See [reference/finance.md](reference/finance.md)
**Sales**: Opportunities, pipeline, accounts. See [reference/sales.md](reference/sales.md)
```

A question about revenue then loads only `finance.md`.

## Skills with scripts

Skip this section if the skill is instructions only.

- **Prefer scripts for deterministic operations.** A bundled `validate_form.py` is more reliable than generated code, costs no tokens to load, and behaves the same every run.
- **State the intent for each script.** "Run `analyze_form.py` to extract fields" means execute. "See `analyze_form.py` for the extraction algorithm" means read. Execution is the usual choice.
- **Document each script** with its command, arguments, and output format.
- **Solve, don't defer.** Handle errors inside the script (create the missing file, fall back to a default) instead of crashing and leaving Claude to work it out.
- **Justify every constant** with a comment explaining the value (`REQUEST_TIMEOUT = 30  # most requests finish within 30s`). A bare `TIMEOUT = 47` gives Claude nothing to reason from.
- **Never assume a package is installed.** List required packages with the install command (`pip install pypdf`). claude.ai can install from npm and PyPI and pull from GitHub; the Claude API has no network access and no runtime installation.
- **Use plan, validate, execute for risky work.** For batch operations, destructive changes, or complex rules, have Claude write a plan file (such as `changes.json`), check it with a validation script, and only then apply it. Make validator errors specific: "Field 'signature_date' not found. Available fields: customer_name, order_total, signature_date_signed".
- **Render to images when layout matters**, so Claude can analyze the visual structure (for example converting PDF form pages to images before locating fields).

## Quality checklist

Copy into your response and check every applicable item before finishing.

```
Core quality
- [ ] name: max 64 chars, lowercase/numbers/hyphens, no reserved words, matches directory name
- [ ] description: third person, specific key terms, states what it does AND when to use it
- [ ] SKILL.md body under 500 lines
- [ ] Only context Claude lacks; no explanations of things it already knows
- [ ] Degree of freedom matches each task's fragility
- [ ] One default per choice, with an escape hatch only where needed
- [ ] Consistent terminology throughout
- [ ] No time-sensitive information outside an "Old patterns" section
- [ ] Examples are concrete, not abstract
- [ ] Workflows have clear numbered steps
- [ ] Additional details in separate files, linked one level deep from SKILL.md
- [ ] Reference files over 100 lines have a table of contents
- [ ] All paths use forward slashes

Code and scripts (if any)
- [ ] Scripts handle errors rather than deferring to Claude
- [ ] No unexplained constants
- [ ] Required packages listed with install commands
- [ ] Each script documented, with execute-or-read intent stated
- [ ] MCP tools fully qualified as ServerName:tool_name
- [ ] Validation or feedback loop for critical operations

Testing
- [ ] At least three evaluations written
- [ ] Tested on every model the skill will run on
- [ ] Tested with real usage scenarios
```
