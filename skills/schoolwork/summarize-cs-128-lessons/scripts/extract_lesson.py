#!/usr/bin/env python3
"""Extract the summarizable content of a CS 128 lesson page saved from cs128.org.

Usage:
    python extract_lesson.py LESSON.html --out WORK_DIR

Reads from the first section after "Learning Objectives" through the "Summary"
section, and stops at "Programming Activity" or "Additional Practice".

Writes to WORK_DIR:
    lesson_source.md  the in-bounds lesson in reading order: section headings with
                      per-section length budgets, prose, code, tables, markers for
                      figures, activities, and runnable programs, and the Summary
                      section as a checklist
    lesson.json       title, sections, character counts, targets, figures,
                      activities, runnables (read by build_summary.py)
    figures/          figure-NN.svg for every diagram that could be copied

Requires: pip install beautifulsoup4
"""

import argparse
import base64
import json
import re
import sys
from pathlib import Path

try:
    from bs4 import BeautifulSoup, Comment, NavigableString, Tag
except ImportError:
    sys.exit("beautifulsoup4 is not installed. Run: pip install beautifulsoup4")

# Share of the lesson's text characters that each summary depth targets.
DEPTH_FRACTIONS = {"in-depth": 1 / 3, "standard": 1 / 4, "lightweight": 1 / 6}

# Readable names for the site's interactive widgets, keyed by their first cs128-* class.
ACTIVITY_KINDS = {
    "cs128-memory-diagram": "Memory diagram trace",
    "cs128-output-predictor": "Output prediction",
    "cs128-param-permissions": "Parameter permissions table",
    "cs128-parameter-contrast": "By-value vs. by-reference trace",
    "cs128-program-anatomy": "Program anatomy quiz",
    "cs128-grid-explorer": "Subscript explorer",
    "cs128-init-triage": "Initialization triage",
    "cs128-interface-explorer": "Interface explorer",
}

# Widgets that draw memory diagrams step by step. The page's JavaScript draws each
# step, so they can't be copied as images; they are reported as diagrams to view.
VISUAL_ACTIVITIES = {"cs128-memory-diagram", "cs128-parameter-contrast", "cs128-grid-explorer"}

# Widget prompts that only restate the activity type ("What does this program print?").
GENERIC_PROMPT = re.compile(r"^(what does this program print|what happens when|does this program compile)", re.I)

# A sentence with one of these verbs states what an activity asks the student to do.
TASK_VERBS = re.compile(r"\b(predict|step through|determine|identify|choose|classify|select|compare|decide)\b", re.I)

# Light-theme colors for the CSS variables the site's memory diagrams draw with, so a
# copied diagram renders on its own. The --md-* values come from the page's
# .cs128-memory-diagram rules; the --bs-* values are Bootstrap 5's light theme.
SVG_VAR_COLORS = {
    "--md-ink": "#212529", "--md-muted": "#6c757d", "--md-scope-dash": "#adb5bd",
    "--md-new": "#0a58ca", "--md-hop-0": "#0072b2", "--md-hop-1": "#b84f00",
    "--md-hop-2": "#007a58", "--md-hop-3": "#a8508a", "--md-hop-4": "#b36b00",
    "--bs-body-color": "#212529", "--bs-secondary-color": "#6c757d",
    "--bs-border-color": "#dee2e6", "--bs-primary": "#0d6efd",
}
DEFAULT_INK = "#212529"  # any other CSS variable falls back to body text color

# Elements skipped entirely when walking lesson prose.
SKIP_TAGS = {"script", "style", "button", "nav", "noscript", "template", "hr", "form", "input"}

# Activity descriptions in the report are cut to this many characters to stay scannable.
LEAD_IN_MAX = 200

# Code blocks at least this many lines long are printed once; later copies become a
# one-line reference (runnables and activities often repeat the same header file).
DEDUP_MIN_LINES = 4


# ---------------------------------------------------------------- text helpers

def norm(text):
    return re.sub(r"\s+", " ", text).strip()


def code_span(text):
    """Wrap text as a Markdown inline code span, widening the fence around backticks."""
    if not text:
        return ""
    fence = "`"
    while fence in text:
        fence += "`"
    pad = " " if text.startswith("`") or text.endswith("`") else ""
    return f"{fence}{pad}{text}{pad}{fence}"


def inline(node, md=True):
    """Render a node's inline content as Markdown (md=True) or plain text."""
    out = []
    for child in node.children:
        if isinstance(child, Comment):
            continue
        if isinstance(child, NavigableString):
            out.append(str(child))
            continue
        if not isinstance(child, Tag) or child.name in SKIP_TAGS or child.name == "svg":
            continue
        if child.name == "code":
            text = norm(child.get_text())
            out.append(code_span(text) if md else text)
        elif child.name in ("strong", "b", "em", "i", "dfn"):
            inner = inline(child, md)
            core = inner.strip()
            if not md or not core:
                out.append(inner)
                continue
            mark = "*" if child.name in ("em", "i") else "**"
            lead = inner[: len(inner) - len(inner.lstrip())]
            trail = inner[len(inner.rstrip()):]
            out.append(f"{lead}{mark}{core}{mark}{trail}")
        elif child.name == "br":
            out.append(" ")
        else:
            out.append(inline(child, md))
    return "".join(out)


def code_text(pre):
    """Source text of a <pre> block without Prism line-number or prompt decorations."""
    code = pre.find("code") or pre
    parts = []
    for node in code.descendants:
        if isinstance(node, NavigableString) and not isinstance(node, Comment):
            if not any(isinstance(p, Tag) and set(p.get("class") or []) & {"line-numbers-rows", "command-line-prompt"}
                       for p in node.parents):
                parts.append(str(node))
    return "".join(parts).strip("\n")


def lang_of(pre):
    names = (pre.get("class") or []) + ((pre.find("code") or pre).get("class") or [])
    m = re.search(r"language-([\w+-]+)", " ".join(names))
    lang = m.group(1) if m else "cpp"
    return {"bash": "text", "shell": "text"}.get(lang, lang)


def split_sentences(text):
    return [p for p in re.split(r"(?<=[.!?])\s+(?=[A-Z`(\"“])", norm(text)) if p]


def first_sentences(text, limit=LEAD_IN_MAX):
    """The opening sentences of text, at most `limit` characters, never cut mid-word."""
    text = norm(text)
    if len(text) <= limit:
        return text
    out = ""
    for sentence in split_sentences(text):
        if len(out) + len(sentence) + 1 > limit:
            break
        out = f"{out} {sentence}".strip()
    if not out:
        out = text[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "..."
    if out.count("`") % 2:  # cut inside a code span: drop the unclosed span
        out = out[: out.rfind("`")].rstrip(" ,;:") + "..."
    return out


def lead_in(paragraph, limit=LEAD_IN_MAX):
    """Describe an activity from the paragraph before it: its opening sentences, or, when
    a later sentence states the task, the opening sentence plus that task sentence."""
    sentences = split_sentences(paragraph)
    if not sentences:
        return ""
    task = next((s for s in sentences if TASK_VERBS.search(s)), None)
    if task is None or task == sentences[0]:
        text = first_sentences(paragraph, limit)
    elif len(sentences[0]) + len(task) + 1 <= limit:
        text = f"{sentences[0]} {task}"
    else:
        text = first_sentences(task, limit)
    text = re.sub(r"^In the (interactive )?activity below, (\w)", lambda m: m.group(2).upper(), text)
    return text


def classes(el):
    return (el.get("class") or []) if isinstance(el, Tag) else []


def standalone_svg(markup):
    """Make page SVG render on its own: namespace, concrete colors, white background."""
    if "xmlns=" not in markup.split(">", 1)[0]:
        markup = markup.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)

    def color(m):
        name, fallback = m.group(1), m.group(2)
        return SVG_VAR_COLORS.get(name) or (fallback.strip() if fallback else DEFAULT_INK)

    markup = re.sub(r"var\(\s*(--[\w-]+)\s*(?:,\s*([^)]+))?\)", color, markup)
    open_tag = re.match(r"<svg\b[^>]*>", markup)
    box = re.search(r'viewBox="\s*([-\d.]+)[\s,]+([-\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)',
                    open_tag.group(0)) if open_tag else None
    if box:
        x, y, w, h = box.groups()
        background = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#ffffff"/>'
        markup = markup[: open_tag.end()] + background + markup[open_tag.end():]
    return markup


# ---------------------------------------------------------------- extraction

class Lesson:
    def __init__(self, raw, soup, html_path):
        self.raw = raw
        self.line_starts = [0] + [m.end() for m in re.finditer("\n", raw)]
        self.soup = soup
        h1 = soup.find("h1", id="overview") or soup.find("h1")
        title = norm(h1.get_text(" ")) if h1 else ""
        if not title and soup.title:
            title = norm(soup.title.get_text()).replace("CS 128 |", "").strip()
        self.title = title or Path(html_path).stem
        self.sections = []
        self.figures = []
        self.activities = []
        self.runnables = []
        self.seen_code = {}         # code text -> where it was first printed
        self.state = "before"       # before -> objectives -> content -> summary -> done
        self.current = None
        self.last_md = ""           # most recent paragraph (Markdown): the next activity's lead-in

    # --- bounds -------------------------------------------------------------

    @staticmethod
    def h2_key(h2):
        return (h2.get("id") or "").lower(), norm(h2.get_text(" ")).lower()

    def is_objectives(self, h2):
        hid, text = self.h2_key(h2)
        return hid.startswith("learning_objectives") or text.startswith("learning objectives")

    def is_summary(self, h2):
        hid, text = self.h2_key(h2)
        return hid == "summary" or text == "summary"

    def is_stop(self, h2):
        hid, text = self.h2_key(h2)
        return (hid.startswith("programming_activity") or hid.startswith("additional_practice")
                or text.startswith("programming activity") or text.startswith("additional practice"))

    def open_section(self, h2, is_summary=False):
        self.current = {"name": norm(inline(h2, md=False)), "name_md": norm(inline(h2)),
                        "is_summary": is_summary, "chunks": [], "text_chars": 0, "summary_md": []}
        self.sections.append(self.current)

    @property
    def collecting(self):
        return self.state in ("content", "summary") and self.current is not None

    def add(self, chunk, text=""):
        """Append a Markdown chunk; `text` is its plain prose, counted toward the lesson total."""
        self.current["chunks"].append(chunk)
        plain = norm(text)
        self.current["text_chars"] += len(plain)
        if self.current["is_summary"] and plain:
            self.current["summary_md"].append(chunk)

    def code_block(self, code, lang, filename, where):
        """A fenced block, or a one-line pointer if the same code was already printed."""
        body = code.rstrip("\n")
        label = f"File: {filename}" if filename else "Code"
        if body.count("\n") + 1 >= DEDUP_MIN_LINES:
            if body.strip() in self.seen_code:
                return f"{label}: identical to the copy under {self.seen_code[body.strip()]}, not repeated."
            self.seen_code[body.strip()] = where
        fence = "```"
        while fence in body:
            fence += "`"
        block = f"{fence}{lang}\n{body}\n{fence}"
        return f"File: {filename}\n{block}" if filename else block

    def here(self):
        return f"section '{self.current['name']}'"

    # --- walking ------------------------------------------------------------

    def run(self):
        blocks = self.soup.select("div.page-blocks > section") or self.soup.select("section.block")
        proses = [p for b in blocks for p in b.select("div.prose")]
        if not any(self.is_objectives(h) for p in proses for h in p.find_all("h2", recursive=False)):
            self.state = "objectives"   # no objectives heading: start at the first section heading
        for block in blocks:
            if self.state == "done":
                break
            kind = classes(block)
            if "block--text" in kind or block.select_one("div.prose"):
                for prose in block.select("div.prose") or [block]:
                    self.walk(prose)
            elif "block--runnable" in kind:
                if self.collecting:
                    self.runnable(block)
            elif self.collecting:
                self.activity_block(block)

    def walk(self, container):
        for child in list(container.children):
            if self.state == "done":
                return
            if isinstance(child, Comment):
                continue
            if isinstance(child, NavigableString):
                if self.collecting and norm(child):
                    self.add(norm(child), norm(child))
                continue
            if not isinstance(child, Tag) or child.name in SKIP_TAGS:
                continue
            if child.name == "h2":
                self.heading(child)
            elif self.collecting:
                self.element(child)

    def heading(self, h2):
        if self.is_objectives(h2):
            self.state = "objectives"
        elif self.is_stop(h2) or self.state == "summary":
            self.state = "done"
        elif self.is_summary(h2):
            self.state = "summary"
            self.open_section(h2, is_summary=True)
        else:
            self.state = "content"
            self.open_section(h2)

    def element(self, el):
        cls, name = classes(el), el.name
        if self.is_activity(el):
            self.activity(el)
        elif name == "p":
            md, text = norm(inline(el)), norm(inline(el, md=False))
            if md:
                self.add(md, text)
                self.last_md = md
        elif name in ("ul", "ol"):
            lines, text = self.list_md(el)
            if lines:
                self.add("\n".join(lines), text)
        elif name == "table":
            self.table(el)
        elif name in ("figure", "img"):
            self.figure(el)
        elif name == "svg":
            self.svg_figure(el, "", "")
        elif name == "canvas":
            self.failed_figure("Canvas drawing", "the page draws it on a canvas, which is not saved in the HTML")
        elif "md-contrast" in cls:
            for part in el.select("div.md-figure") or [el]:
                self.drawn_diagram(part)
        elif "md-figure" in cls:
            self.drawn_diagram(el)
        elif name == "div" and "box" in cls:
            pre = el.find("pre")
            if pre:
                self.add(self.code_block(code_text(pre), lang_of(pre), el.get("data-file"), self.here()))
        elif name == "pre":
            self.add(self.code_block(code_text(el), lang_of(el), None, self.here()))
        elif name in ("h3", "h4", "h5", "h6"):
            md, text = norm(inline(el)), norm(inline(el, md=False))
            if md:
                self.add(f"### {md}", text)
        elif name == "blockquote":
            md, text = norm(inline(el)), norm(inline(el, md=False))
            if md:
                self.add(f"> {md}", text)
        elif name == "div" and el.find("svg") and not el.find(["p", "ul", "ol", "table", "pre"]):
            self.drawn_diagram(el)
        else:
            self.walk_nested(el)

    def walk_nested(self, el):
        """Unknown containers (div, details, section): process their children in place."""
        for child in list(el.children):
            if isinstance(child, Comment):
                continue
            if isinstance(child, NavigableString):
                if norm(child):
                    self.add(norm(child), norm(child))
            elif isinstance(child, Tag) and child.name not in SKIP_TAGS:
                if child.name == "h2":
                    self.heading(child)
                elif self.collecting:
                    self.element(child)

    # --- prose structures ---------------------------------------------------

    def list_md(self, lst, depth=0):
        lines, texts = [], []
        for i, li in enumerate(lst.find_all("li", recursive=False), 1):
            nested = [n.extract() for n in li.find_all(["ul", "ol"], recursive=False)]
            marker = f"{i}." if lst.name == "ol" else "-"
            lines.append("    " * depth + f"{marker} {norm(inline(li))}")
            texts.append(norm(inline(li, md=False)))
            for n in nested:
                sub_lines, sub_text = self.list_md(n, depth + 1)
                lines += sub_lines
                texts.append(sub_text)
        return lines, " ".join(texts)

    def table(self, table):
        rows, texts = [], []
        for tr in table.find_all("tr"):
            cells = tr.find_all(["th", "td"])
            rows.append([norm(inline(c)).replace("|", "\\|") for c in cells])
            texts += [norm(inline(c, md=False)) for c in cells]
        if not rows:
            return
        width = max(len(r) for r in rows)
        rows = [r + [""] * (width - len(r)) for r in rows]
        lines = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * width]
        lines += ["| " + " | ".join(r) + " |" for r in rows[1:]]
        self.add("\n".join(lines), " ".join(texts))

    # --- diagrams -----------------------------------------------------------

    def raw_svg(self, svg):
        """The SVG exactly as written in the file (keeps case-sensitive names such as viewBox)."""
        if svg.sourceline is None:
            return str(svg)
        start = self.line_starts[svg.sourceline - 1] + svg.sourcepos
        depth = 0
        for m in re.finditer(r"<(/?)svg\b[^>]*?(/?)>", self.raw[start:]):
            if m.group(1):
                depth -= 1
            elif not m.group(2):
                depth += 1
            if depth == 0:
                return self.raw[start: start + m.end()]
        return str(svg)

    def new_figure(self, title, description):
        fig = {"n": len(self.figures) + 1, "section": self.current["name"], "title": title or "Untitled diagram",
               "description": description, "file": None, "status": "captured", "reason": ""}
        self.figures.append(fig)
        self.current["chunks"].append(("FIGURE", fig["n"]))
        return fig

    def failed_figure(self, title, reason, description=""):
        fig = self.new_figure(title, description)
        fig["status"], fig["reason"] = "not captured", reason

    def svg_figure(self, svg, title, description):
        t, d = svg.find("title"), svg.find("desc")
        title = title or (norm(t.get_text()) if t else "")
        description = description or (norm(d.get_text()) if d else "")
        fig = self.new_figure(title, description)
        fig["svg"] = standalone_svg(self.raw_svg(svg))

    def figure(self, el):
        cap = el.find("figcaption") if el.name == "figure" else None
        caption = norm(cap.get_text(" ")) if cap else ""
        svg = el.find("svg") if el.name == "figure" else None
        img = el if el.name == "img" else el.find("img")
        if svg is not None:
            self.svg_figure(svg, caption, "")
            return
        title = (caption or norm(img.get("alt") or "")) if img is not None else caption
        src = (img.get("src") or "") if img is not None else ""
        m = re.match(r"data:image/([\w.+-]+);base64,(.*)", src, re.S)
        if m:
            fig = self.new_figure(title, "")
            fig["image"] = (m.group(1), m.group(2))
        else:
            reason = f"the image file is not inside the saved HTML ({src[:80]})" if src else "the figure holds no image"
            self.failed_figure(title or "Figure", reason)

    def drawn_diagram(self, el):
        """A static diagram the page draws (memory diagrams): copy its SVG."""
        cap = el.select_one(".md-caption")
        caption = norm(el.get("data-caption") or (cap.get_text(" ") if cap else "")).replace("`", "")
        sr = el.select_one(".cs128i-sr-only")
        description = norm(sr.get_text(" ")) if sr else ""
        svg = el.select_one("div.md-svgwrap > svg") or el.find("svg")
        if svg is not None:
            self.svg_figure(svg, caption or "Memory diagram", description)
        else:
            self.failed_figure(caption or "Diagram", "the page draws it with HTML and CSS, which can't be copied "
                               "as an image", first_sentences(el.get_text(" "), 300))

    # --- activities ---------------------------------------------------------

    @staticmethod
    def is_activity(el):
        if "cs128i-activity" in classes(el):
            return True
        label = el.select_one(".cs128i-label")
        return label is not None and "interactive" in label.get_text(" ").lower()

    def activity(self, el):
        cls = classes(el)
        base = next((c for c in cls if c.startswith("cs128-")), cls[0] if cls else "activity")
        kind = ACTIVITY_KINDS.get(base) or base.replace("cs128-", "").replace("-", " ").capitalize()
        if base == "cs128-memory-diagram" and "md-stackview" in cls:
            kind = "Stack frame trace"
        if base == "cs128-program-anatomy" and el.get("data-mode") == "classify":
            kind = "Classify the highlighted symbols"
        prompt_el = el.select_one(".cs128i-prompt")
        prompt = norm(inline(prompt_el)) if prompt_el else ""
        if not prompt or GENERIC_PROMPT.match(prompt):
            cap = el.select_one(".md-caption")
            prompt = norm(el.get("data-title") or "") or (norm(inline(cap)) if cap else "")
        visual = base in VISUAL_ACTIVITIES
        n = len(self.activities) + 1
        self.activities.append({"n": n, "section": self.current["name_md"], "kind": kind, "visual": visual,
                                "prompt": prompt, "lead_in": lead_in(self.last_md)})
        tag = f"{kind} · interactive diagram" if visual else kind
        chunk = f"> **[ACTIVITY {n} · {tag}]** {prompt}".rstrip()
        codes = self.activity_code(el, f"ACTIVITY {n}")
        if codes:
            chunk += "\n> Code from the activity (reusable as a snippet):\n\n" + "\n\n".join(codes)
        self.add(chunk)

    def activity_code(self, el, where):
        seen, blocks = set(), []
        for pre in el.find_all("pre"):
            if pre.find_parent("pre") or any("diag" in c for c in classes(pre)):
                continue
            text = code_text(pre)
            if not text.strip() or text in seen:
                continue
            seen.add(text)
            holder = pre.find_parent(attrs={"data-file": True})
            blocks.append(self.code_block(text, lang_of(pre), holder.get("data-file") if holder else None, where))
        if not blocks and el.get("data-code"):
            try:
                files = json.loads(el["data-code"])
            except ValueError:
                files = []
            for f in files if isinstance(files, list) else []:
                code, name = f.get("code", ""), f.get("name")
                if "{&}" in code:  # the & the activity toggles: absent by value, present by reference
                    for form, amp in (("by value", ""), ("by reference", "&")):
                        label = f"{name} ({form})" if name else form
                        blocks.append(self.code_block(code.replace("{&}", amp), "cpp", label, where))
                else:
                    blocks.append(self.code_block(code, "cpp", name, where))
        return blocks

    def runnable(self, block):
        scripts = " ".join(s.get_text() for s in block.find_all("script"))
        names = re.findall(r'"file_name"\s*:\s*"([^"]+)"', scripts)
        names = names or [b.get("data-file-name") for b in block.select("button[data-file-name]")]
        sources = [t.get_text() for t in block.select("textarea[id$='-original']")]
        title = re.sub(r"-\d+$", "", block.get("id") or "runnable").replace("-", " ").strip().capitalize()
        files = [(names[i] if i < len(names) else None, src) for i, src in enumerate(sources)]
        n = len(self.runnables) + 1
        self.runnables.append({"n": n, "section": self.current["name_md"], "title": title,
                               "files": [f for f, _ in files if f], "lead_in": lead_in(self.last_md)})
        chunk = f"> **[RUNNABLE {n} · {title}]** A program the lesson page runs."
        if files:
            chunk += "\n\n" + "\n\n".join(self.code_block(src, "cpp", name, f"RUNNABLE {n}") for name, src in files)
        self.add(chunk)

    def activity_block(self, block):
        """An exercise block placed inside the lesson body, before the Summary."""
        title_el = block.select_one(".block-title, h3, h4")
        label_el = block.select_one(".text-label")
        title = norm(title_el.get_text(" ")) if title_el else re.sub(r"-\d+$", "", block.get("id") or "").replace("-", " ")
        label = norm(label_el.get_text(" ")) if label_el else ""
        first_p = block.find("p")
        graded = any("grade" in norm(b.get_text(" ")).lower() for b in block.find_all("button"))
        kind = ("Graded exercise" if graded else "Exercise") + (f" (labeled '{label}' on the page)" if label else "")
        n = len(self.activities) + 1
        self.activities.append({"n": n, "section": self.current["name_md"], "kind": kind, "visual": False,
                                "prompt": title, "lead_in": lead_in(inline(first_p)) if first_p else ""})
        self.add(f"> **[ACTIVITY {n} · {kind}]** {title}")


# ---------------------------------------------------------------- output

def write_figures(figures, out_dir):
    fig_dir = out_dir / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    for fig in figures:
        if "svg" in fig:
            path = fig_dir / f"figure-{fig['n']:02d}.svg"
            path.write_text(fig.pop("svg"), encoding="utf-8")
        elif "image" in fig:
            subtype, data = fig.pop("image")
            ext = {"svg+xml": "svg", "jpeg": "jpg"}.get(subtype, subtype)
            path = fig_dir / f"figure-{fig['n']:02d}.{ext}"
            path.write_bytes(base64.b64decode(data))
        else:
            continue
        fig["file"] = f"figures/{path.name}"


def figure_marker(fig):
    if fig["status"] == "captured":
        head = f"> **[FIGURE {fig['n']} · captured]** {fig['title']}"
        tail = f"> Place it with a line containing only: {{{{FIGURE {fig['n']}}}}}"
    else:
        head = f"> **[FIGURE {fig['n']} · NOT captured]** {fig['title']}"
        tail = f"> Not available to place ({fig['reason']}). The build reports it to the user."
    lines = [head] + ([f"> {fig['description']}"] if fig["description"] else []) + [tail]
    return "\n".join(lines)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("html", help="lesson page saved from cs128.org (.html)")
    ap.add_argument("--out", required=True, help="work directory for lesson_source.md, lesson.json, figures/")
    args = ap.parse_args()

    html_path = Path(args.html)
    if not html_path.is_file():
        sys.exit(f"File not found: {html_path}")
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    with open(html_path, encoding="utf-8", errors="replace", newline="") as f:
        raw = f.read()
    lesson = Lesson(raw, BeautifulSoup(raw, "html.parser"), html_path)
    lesson.run()

    content = [s for s in lesson.sections if not s["is_summary"]]
    if not content:
        sys.exit("No lesson sections found. This does not look like a lesson page saved from cs128.org "
                 "(expected <h2> section headings inside div.prose blocks). Ask the user to open the lesson "
                 "and save it with Save Page As > Webpage, Complete.")
    write_figures(lesson.figures, out_dir)

    summary = next((s for s in lesson.sections if s["is_summary"]), None)
    checklist = split_sentences(" ".join(summary["summary_md"])) if summary else []
    text_chars = sum(s["text_chars"] for s in lesson.sections)
    targets = {k: round(text_chars * v) for k, v in DEPTH_FRACTIONS.items()}
    # The note has no Summary section, so the content sections share the whole target.
    content_chars = sum(s["text_chars"] for s in content) or 1
    for s in content:
        s["budgets"] = {k: round(t * s["text_chars"] / content_chars) for k, t in targets.items()}

    figs = {f["n"]: f for f in lesson.figures}
    parts = [f"# {lesson.title}", "",
             f"<!-- Lesson text: {text_chars:,} characters (code excluded). Summary targets: "
             + ", ".join(f"{k} {v:,}" for k, v in targets.items()) + " -->"]
    for s in content:
        budgets = " · ".join(f"{k} {v:,}" for k, v in s["budgets"].items())
        parts += ["", f"## {s['name_md']}", "",
                  f"<!-- section text: {s['text_chars']:,} characters · summary budget: {budgets} -->"]
        for chunk in s["chunks"]:
            parts += ["", figure_marker(figs[chunk[1]]) if isinstance(chunk, tuple) else chunk]
    if checklist:
        parts += ["", "## Summary checklist (the lesson's Summary section, one claim per line; "
                  "never a section of the output)", ""]
        parts += [f"{i}. {c}" for i, c in enumerate(checklist, 1)]
    with open(out_dir / "lesson_source.md", "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(parts) + "\n")

    meta = {
        "title": lesson.title,
        "source_html": str(html_path),
        "lesson_text_chars": text_chars,
        "targets": targets,
        "sections": [{"name": s["name"], "name_md": s["name_md"], "text_chars": s["text_chars"],
                      "budgets": s["budgets"]} for s in content],
        "summary_checklist": checklist,
        "figures": lesson.figures,
        "activities": lesson.activities,
        "runnables": lesson.runnables,
    }
    with open(out_dir / "lesson.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)

    missing = [f for f in lesson.figures if f["status"] != "captured"]
    visual = [a["n"] for a in lesson.activities if a["visual"]]
    print(f"Lesson: {lesson.title}")
    print(f"Sections: {len(content)}" + (f"; Summary checklist: {len(checklist)} claims" if checklist
                                          else "; no Summary section found"))
    print(f"Lesson text: {text_chars:,} characters (code excluded)")
    print("Targets: " + ", ".join(f"{k} {v:,}" for k, v in targets.items()))
    print(f"Figures: {len(lesson.figures) - len(missing)} captured, {len(missing)} not captured")
    for fig in lesson.figures:
        print(f"  FIGURE {fig['n']} [{fig['status']}] in '{fig['section']}': {fig['title']}"
              + (f" ({fig['reason']})" if fig["reason"] else ""))
    print(f"Activities in bounds: {len(lesson.activities)} ({len(visual)} interactive diagrams); "
          f"runnable programs: {len(lesson.runnables)}")
    print(f"Wrote {out_dir / 'lesson_source.md'} and {out_dir / 'lesson.json'}")


if __name__ == "__main__":
    main()
