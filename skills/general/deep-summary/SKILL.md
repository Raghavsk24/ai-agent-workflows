---
name: deep-summary
description: Writes a deep summary of a long, complex document (article, essay, research paper, report, long post) from a link or uploaded file, at one third of its character count, section by section under its own headings, in full sentences. Assumes a reader just out of high school with broad general knowledge but no specialty, and explains jargon. Reads the external links the document relies on. Use when the user shares a long read (5,000+ characters) and asks to summarize it, deep summarize it, or break it down.
---

# Deep summary

The user gives a link or a file. The output is a Markdown summary that keeps every section of the document, at one third of its length, written so a smart 18-year-old with no college specialty can follow it.

## Workflow

Copy this checklist and track progress:

```
Deep Summary Progress:
- [ ] Step 1: Get the full text into source.md
- [ ] Step 2: Measure it
- [ ] Step 3: Read the external links
- [ ] Step 4: Draft the summary
- [ ] Step 5: Check, and fix until it passes
- [ ] Step 6: Deliver
```

Work in `deep-summary/<slug>/`, where `<slug>` is a short kebab-case name for the document (`attention-is-all-you-need`).

**Step 1: Get the full text into `source.md`.**

- **Link**: fetch the page. If a fetch returns a shortened or summarized version, or stops partway, open the page in a browser and read its full text instead; a deep summary of a partial read is wrong. A link to a PDF goes to the PDF path below. For arXiv, use the HTML version (`arxiv.org/html/<id>`) or the PDF, not the abstract page.
- **Uploaded file**: PDF via `pdftotext -layout file.pdf` or pypdf (`pip install pypdf`); `.docx` via pandoc or python-docx; `.html`, `.md`, `.txt` as is.
- Save only the document itself: title, body, headings, images and diagrams, tables, footnotes. Keep each image or diagram where it appears, as `![caption](image url)` with its absolute URL. For a PDF, use the figure URLs from the same paper's web version (such as arXiv HTML) when one exists. A figure with no image URL is left out entirely, caption included. Drop navigation, ads, share buttons, comments, related-article lists, the author bio, and the reference list or bibliography.
- Mark every heading in the document as a Markdown heading at its own level (`#` title, `##` section, `###` subsection), with its exact wording. Keep the links in the body as `[text](url)`.
- A document with no headings is one section. Don't invent headings for it.
- Check that no heading was lost: list the headings the page shows (its table of contents, heading tags, and bold or numbered title lines) and confirm `source.md` has each one. Converters silently drop or merge sections on messy HTML and on headings that start with page markers like `[p. 87]`.
- Repair extraction damage against the page or PDF: exponents and superscripts flattened into digits (`10^9` extracted as `109`, `5^6` as `56`), dropped symbols (π, ±, σ, §), and numbers split by stray spaces (`15, 625`). A wrong number in the source becomes a wrong number in the summary.

**Step 2: Measure it.** Run:

```bash
python scripts/count_sections.py deep-summary/<slug>/source.md
```

It prints each section's character count, its summary budget (one third of the section, up to a cap of 53%), the total budget, and the reading time. If it prints a `SHORT` line (under 5,000 characters), still write the deep summary, but open the reply (Step 6) with one sentence saying this document is shorter than the long, complex reads this skill is built for, so the summary saves less reading time.

**Step 3: Read the external links.** Follow every link in the body that the document relies on to make its point: a study it cites as evidence, the post it is responding to, a dataset, a definition it links instead of explaining. Skip links to the author's other work, social media, sign-ups, and anything that is navigation. For a paper with a long bibliography, read the cited works the text discusses at length, not every entry. Use what they say only to explain the document's claims accurately; the summary still describes the document, and the links add no length to the budget. If a link can't be read, move on and list it when delivering.

**Step 4: Draft the summary** in `deep-summary/<slug>/summary.md`, following [Writing the summary](#writing-the-summary).

**Step 5: Check, and fix until it passes.**

```bash
python scripts/count_sections.py deep-summary/<slug>/source.md --draft deep-summary/<slug>/summary.md
```

Every `FAIL` line must be fixed, then run it again. A heading mismatch means a section is missing, merged, renamed or out of order. A section under budget gets more of the document's content: a point, example, number or argument step the draft dropped, never filler. A section over the cap gets its explanations and wording tightened first, and loses content only if that is not enough. Done when the script exits with no `FAIL`.

**Step 6: Deliver.** Give the user `summary.md` (attach it, or print its path in a terminal) and paste the summary in chat. Then add one line with the source length, the summary length, and any link that couldn't be read.

## Writing the summary

**The reader.** Assume an 18-year-old who just finished high school: solid general knowledge of math (through algebra, basic statistics, some precalculus), science (biology, chemistry, physics at a high school level), technology, history, literature and art. Explain anything beyond that the first time it appears: field jargon, acronyms, named theories, methods, and people or events the document assumes you know. Don't explain what that reader already knows (photosynthesis, the stock market, a percentage, the French Revolution).

**How to explain a term.** In one clause or one sentence, right where it first appears, in plain words, often with a quick everyday comparison. Then use the term normally.

- Good: "The authors use a transformer, a kind of neural network that reads a whole sentence at once and works out which words matter most to each other, instead of reading word by word."
- Bad: a paragraph on the history of neural networks before getting to the point, or the term used with no explanation at all.

**Structure.**

- Use every heading from `source.md`, word for word, at the same level and in the same order. Never merge, skip, rename or add a section.
- Under each heading, write paragraphs of complete sentences. No bullet lists, no fragments, no tables of notes. A table in the document may be kept as a Markdown table when its numbers are the point, followed by a sentence on what it shows.
- Each section summarizes that section only. Its length follows its budget from Step 2.
- Put every image and diagram from `source.md` in the summary, in the section where it appears, as `![caption](image url)`, followed by a sentence on what it shows. Images don't count toward the length.

**Content.**

- Follow the document's argument in its order: the claim, the reasons and evidence, the examples, the objections it answers, and the conclusion. For a story or memoir, follow the events in order instead, keeping the moments and realizations the author dwells on. Keep exact numbers, names, dates, results and quotes that carry the argument.
- Keep the author's position distinct from yours: write "the author argues", "the study found", and don't add your own verdict.
- Leave out what the document leaves out. Context from the external links clarifies a claim; it doesn't add new claims.
- Explanations of terms count toward the length. That's what the room between one third and the 53% cap is for: a jargon-heavy section can use it, a plain one should land near one third. Content comes first: never drop a point, example, number or argument step to make room for an explanation; if a section is over the cap, shorten explanations and wording before cutting content.

## Example

Source section (about 910 characters):

```markdown
## Results

Across all twelve cohorts, participants in the intervention arm showed a mean reduction in HbA1c of 0.8 percentage points at 24 weeks (95% CI 0.6–1.0), compared with 0.2 in the control arm. The effect was attenuated but persisted at 52 weeks. Adherence, measured by continuous glucose monitor wear time, explained roughly 40% of the between-cohort variance in effect size. Subgroup analysis found no significant difference by age or sex, though the study was not powered to detect small interactions. Adverse events were rare and did not differ between arms; two participants in the intervention arm discontinued due to skin irritation from the sensor adhesive. Notably, cohorts recruited through primary care clinics showed effects nearly twice as large as those recruited through online advertising, which the authors attribute to differences in baseline disease severity rather than recruitment channel per se.
```

Summary section (about 360 characters, within the 304–484 budget):

```markdown
## Results

Program participants lowered their HbA1c, a blood test showing average blood sugar over the past three months, by 0.8 points after 24 weeks, versus 0.2 for controls. The benefit shrank but lasted a year. People who wore the glucose sensor more gained more, side effects were rare, and clinic-recruited groups improved about twice as much as online-recruited ones.
```
