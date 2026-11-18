---
name: executive-summary
description: Writes a 100-200 word executive summary of a document (research paper, article, essay, blog post, social media post) from a link or uploaded file - a 1-3 sentence overview plus bolded key takeaways - so a busy reader can grasp it fast and decide whether to read it. Use when the user shares a document and asks for an executive summary, a quick summary, a TL;DR, or whether it is worth reading.
---

# Executive summary

The user gives a link or a file. The output is a 100-200 word snapshot: what the document is, then its key takeaways. Longer documents get summaries near 200 words, shorter ones near 100.

## Workflow

```
Executive Summary Progress:
- [ ] Step 1: Get the full text
- [ ] Step 2: Get the word target
- [ ] Step 3: Draft
- [ ] Step 4: Check, and fix until it passes
- [ ] Step 5: Deliver
```

**Step 1: Get the full text** into a temp file (`source.md`; not in the user's project). Keep only the document itself: title, body, headings, tables, and images as `![caption](absolute image url)`. Drop navigation, ads, comments, related links, and the bibliography.

- **Link**: fetch the page. If the fetch is shortened, partial, or blocked (common for social posts), open it in a browser and read the full text. A summary of a partial read is wrong; if the full text can't be read, tell the user and stop. For arXiv use `arxiv.org/html/<id>` or the PDF, not the abstract page.
- **Uploaded file**: PDF via `pdftotext -layout file.pdf` or pypdf (`pip install pypdf`); `.docx` via pandoc or python-docx; `.html`, `.md`, `.txt` as is.

**Step 2: Get the word target.**

```bash
python scripts/count_words.py source.md
```

It prints the source's word count and the target summary length: 100 words for a source of 500 words or fewer, 200 for 5,000 or more, scaling linearly between.

**Step 3: Draft** to a temp file (`draft.md`) in the [format](#format) below.

**Step 4: Check.**

```bash
python scripts/count_words.py source.md --draft draft.md
```

A `FAIL` line means the draft is outside its allowed range. Cut or add content (never filler) and rerun. Done when there is no `FAIL`.

**Step 5: Deliver.** Print the summary in chat and save no file. Nothing else: no word counts, no preamble, no offer to go deeper.

## Format

Use exactly this structure:

```markdown
<Overview: 1-3 sentences saying what the document is, what it covers, and its main idea, in your own words.>

**Key takeaways**

1. **<Big idea>**: <One to three sentences with the detail.>
2. **<Big idea>**: <...>
```

- The **big idea** is a word or short phrase, bolded, followed by a colon and then the explanation. One idea per takeaway; never more than three sentences.
- Use as many takeaways as fit the word range. Order them by importance, not by position in the document.
- Keep exact numbers, names, and results that carry a takeaway.
- Write for a reader skimming on the go: plain words, no jargon left unexplained, no filler ("the author discusses...").
- Report what the document says, not your opinion. A reader should be able to tell from the summary alone whether the document is worth their time.

## Images

If the document has an image, chart, or diagram that carries a takeaway, embed it as HTML on its own line directly under that takeaway, indented to stay inside the list item:

```markdown
2. **Accuracy gain**: The new model beats the baseline by 8 points on every benchmark.
   <img src="https://example.com/fig3.png" alt="Accuracy by benchmark, new model vs. baseline" width="480">
```

- Use the image's absolute URL. Skip any image with no usable URL, and skip decorative images.
- At most two images, only where they add real value. Images don't count toward the word limit.
- With no suitable image, include none.
