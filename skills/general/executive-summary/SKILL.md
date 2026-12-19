---
name: executive-summary
description: Writes a 150-250 word executive summary of a document (research paper, article, essay, blog post, social media post) from a link or uploaded file - a 3-5 sentence overview plus key takeaways, each grounded in a specific piece of evidence from the document - so a busy reader can grasp it fast and decide whether to read it. Use when the user shares a document and asks for an executive summary, a quick summary, a TL;DR, or whether it is worth reading.
---

# Executive summary

The user gives a link or a file. The output is a 150-250 word snapshot: an overview of the whole document, then its key takeaways, each backed by evidence from the document. Longer documents get summaries near 250 words, shorter ones near 150.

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

It prints the source's word count and the target summary length: 150 words for a source of 500 words or fewer, 250 for 5,000 or more, scaling linearly between.

**Step 3: Draft** to a temp file (`draft.md`) in the [format](#format) below.

**Step 4: Check.**

```bash
python scripts/count_words.py source.md --draft draft.md
```

A `FAIL` line means the draft is outside its allowed range. Cut or add content (never filler) and rerun. Done when there is no `FAIL`.

**Step 5: Deliver.** Reply in chat and save no file; write a `.md` file only if the user asked for one. Images are delivered differently in each (see [Images](#images)). Nothing else: no word counts, no preamble, no offer to go deeper.

## Format

Use exactly this structure:

```markdown
<Overview: 3-5 sentences summarizing the whole document in your own words.>

**Key takeaways**

1. **<Big idea>**: <One to three sentences stating the evidence.>
2. **<Big idea>**: <...>
```

**Overview.** One paragraph of 3 to 5 sentences covering the whole document: what it is (kind of document and, if it matters, who wrote it), the question or problem it takes on, how it goes about it, what it finds or argues, and why that matters. A reader who stops here should still know what the document is about and where it lands.

**Key takeaways.** Each takeaway is one piece of key evidence from the document, not a general claim.

- The **big idea** is a word or short phrase, bolded, followed by a colon. It names what the evidence shows.
- The detail after the colon states the evidence itself, in one to three sentences. Evidence is a specific datum from the document: a number, measurement, comparison, named result, date, direct quote, or a concrete example or case the document gives. Quantitative evidence is preferred when the document has it; use qualitative evidence (a quote, a named example) when it doesn't.
- A takeaway with no specific datum from the document is not allowed. Replace it with the evidence that supports it, or drop it.
- Use as many takeaways as fit the word range. Order them by importance, not by position in the document.
- Keep numbers, names, and quotes exactly as the document gives them.
- The evidence must support the big idea and the claim exactly as the document does. Don't strengthen the document's wording (a "key source of failure" is not "most failures"), don't hang a result on a label the document doesn't tie it to (a worked example about low prior odds is not evidence about small studies), and don't quote a line against its meaning (if the document is being ironic or hedging, say so or pick another quote). A thought experiment or assumed scenario stays hypothetical ("if 60 nutrients were all claimed to...", not "60 nutrients were tested and...").

Example, for a blog post about a team's database migration:

- Weak: `**Faster queries**: The migration made the product noticeably faster.`
- Grounded: `**Faster queries**: After the move, the slowest 1% of search queries dropped from 2.4 seconds to 310 milliseconds, and the support tickets about timeouts stopped.`

Write for a reader skimming on the go: plain words, no jargon left unexplained, no filler ("the author discusses..."). Report what the document says, not your opinion. A reader should be able to tell from the summary alone whether the document is worth their time.

## Images

If the document has an image, chart, or diagram that shows a takeaway's evidence, include it with that takeaway. In `draft.md`, write it as centered HTML directly under the takeaway, with a blank line before and after, indented 3 spaces so it stays inside the list item:

```markdown
2. **Accuracy gain**: The new model beats the baseline by 8 points on every benchmark.

   <p align="center"><img src="https://example.com/fig3.png" alt="Accuracy by benchmark, new model vs. baseline" width="480"></p>

3. **Cost**: ...
```

- Use the image's absolute URL. Skip any image with no usable URL, and skip decorative images.
- At most two images, only where they add real value. Images don't count toward the word limit.
- With no suitable image, include none.

How the image is delivered depends on the output:

- **Markdown file** (the user asked for a `.md` file): keep the HTML block in the file as written above. This is the only case where the image's code is part of the output.
- **Chat reply** (the default): the reader sees the picture, never its code. Don't print the `<p>`/`<img>` block. Show the image with whatever the app offers for displaying one, such as a tool that sends or renders a file (download the image to a temp folder first if it needs a local file). Keep it under its takeaway if the app allows: reply up to that takeaway, show the image, then continue. Use `![alt](url)` only if you know this chat renders it as a picture. If the app can't display images, leave the image out, with no code, link, or note in its place.
