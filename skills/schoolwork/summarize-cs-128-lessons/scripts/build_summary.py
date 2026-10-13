#!/usr/bin/env python3
"""Validate a drafted CS 128 lesson summary and assemble the final Markdown note.

Usage:
    python build_summary.py DRAFT.md --work WORK_DIR --depth in-depth \
        --number 31 --date 10/14/2026 --out OUTPUT_DIR

DRAFT.md is the summary body: one "## <section>" per lesson section, in lesson
order, with a line containing only {{FIGURE n}} wherever a diagram goes. The
properties block and the "# <lesson title>" line are added here.

On success prints "WROTE <path>" and exits 0. Otherwise prints every problem,
writes nothing, and exits 1. Either way prints the activity list and any
diagrams that could not be copied, and saves that report to WORK_DIR/report.md.
"""

import argparse
import base64
import datetime
import json
import re
import sys
from pathlib import Path

# A summary passes when its text length is within this fraction of the depth target.
# The user's three reference in-depth summaries land at 1.02x-1.19x of target; the
# rejected ones land at 0.46x-0.80x and also skip sections.
LENGTH_TOLERANCE = 0.20

# A section's budget is its share of the target, in proportion to its text. In the
# user's reference summaries, well-covered sections land at 0.69x-2.51x of budget (short,
# definition-heavy sections compress least), so below 0.5x a section has become a stub.
THIN_SECTION = 0.5

DEPTH_FRACTIONS = {"in-depth": 1 / 3, "standard": 1 / 4, "lightweight": 1 / 6}

PROPERTIES = {"Class": "CS 128", "Professor": "Michael Nowak", "Subject": "Computer Science"}

# Phrases that point at the lesson page's widgets instead of standing alone as notes.
PAGE_REFERENCES = re.compile(
    r"\b(step through|press next|interactive|the activity|this activity|the runnable|"
    r"click|predict (what|the|which)|run it|try it)\b", re.I)

# At most this many unmatched code lines are listed, so one bad paste doesn't bury the rest.
MAX_CODE_WARNINGS = 8

FIGURE_LINE = re.compile(r"^\s*\{\{\s*FIGURE\s+(\d+)\s*\}\}\s*$")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
NESTED_ITEM = re.compile(r"^([ \t]+)(?=([-*+]|\d+[.)])\s)")
MIME = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".gif": "image/gif", ".webp": "image/webp"}


def key(text):
    """Loose heading identity: ignores Markdown marks, case, and spacing."""
    return re.sub(r"\s+", " ", re.sub(r"[`*_]", "", text)).strip().lower()


def text_chars(lines):
    """Prose characters, counted the way extract_lesson.py counts the lesson:
    no code blocks, headings, figures, or Markdown syntax."""
    out, in_code = [], None
    for line in lines:
        m = FENCE.match(line)
        if m:
            if in_code is None:
                in_code = m.group(1)[0] * 3
            elif line.strip().startswith(in_code):
                in_code = None
            continue
        s = line.strip()
        if in_code or not s or s.startswith("#") or FIGURE_LINE.match(s) or re.match(r"^\|?\s*:?-{3,}", s):
            continue
        s = re.sub(r"^(>\s*)+", "", s)
        s = re.sub(r"^([-*+]|\d+[.)])\s+", "", s)
        s = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", s)
        s = s.replace("**", "").replace("`", "")
        s = re.sub(r"(?<![\w*])\*(?!\s)|(?<!\s)\*(?![\w*])", "", s)
        s = re.sub(r"\s*\|\s*", " ", s).strip()
        out.append(s)
    return len(re.sub(r"\s+", " ", " ".join(out)).strip())


def safe_filename(title):
    name = title.replace(":", " -")
    name = re.sub(r'[\\/*?"<>|]', "", name)
    return re.sub(r"\s+", " ", name).strip(" .")


def drop_comments(lines):
    """Remove HTML comments outside code, such as budget notes copied from lesson_source.md."""
    out, in_code, in_comment = [], None, False
    for line in lines:
        if in_comment:
            if "-->" in line:
                in_comment = False
                rest = line.split("-->", 1)[1]
                if rest.strip():
                    out.append(rest)
            continue
        m = FENCE.match(line)
        if m:
            in_code = None if in_code and line.strip().startswith(in_code) else (in_code or m.group(1)[0] * 3)
        elif not in_code and "<!--" in line:
            before, after = line.split("<!--", 1)
            if "-->" in after:
                line = before + after.split("-->", 1)[1]
            else:
                in_comment, line = True, before
            if not line.strip():
                continue
        out.append(line)
    return out


def strip_preamble(lines):
    """Drop a properties block and a leading '# title' line if the draft included them."""
    i = 0
    while i < len(lines) and not lines[i].strip():
        i += 1
    if i < len(lines) and lines[i].strip() == "---":
        j = i + 1
        while j < len(lines) and lines[j].strip() != "---":
            j += 1
        i = j + 1 if j < len(lines) else i
    while i < len(lines) and not lines[i].strip():
        i += 1
    if i < len(lines) and re.match(r"^#\s", lines[i]):
        i += 1
    return lines[i:]


def lesson_code_lines(work):
    """Every code line in lesson_source.md, stripped: fenced blocks and inline code spans."""
    path = work / "lesson_source.md"
    if not path.is_file():
        return None
    lines, in_code = set(), None
    for line in path.read_text(encoding="utf-8").splitlines():
        m = FENCE.match(line)
        if m:
            in_code = None if in_code and line.strip().startswith(in_code) else (in_code or m.group(1)[0] * 3)
        elif in_code:
            lines.add(line.strip())
        else:
            lines.update(span.strip() for span in re.findall(r"`([^`]+)`", line))
    lines.discard("")
    return lines


def check(body, meta, depth, lesson_code=None):
    errors, warnings = [], []
    sections = meta["sections"]
    by_key = {key(s["name_md"]): idx for idx, s in enumerate(sections)}
    figures = {f["n"]: f for f in meta["figures"]}

    seen_sections, placed, last_idx = [], {}, -1
    current_body = None
    in_code = None
    first_heading_seen = False
    unmatched, outputs = [], False  # code lines not in the lesson; inside a "// Prints" tail
    for no, line in enumerate(body, 1):
        m = FENCE.match(line)
        if m:
            if in_code is None:
                in_code, outputs = m.group(1)[0] * 3, False
            elif line.strip().startswith(in_code):
                in_code = None
            if current_body is not None:
                current_body.append(line)
            continue
        if in_code:
            code = line.strip()
            outputs = outputs or code.lower().startswith("// prints")
            if lesson_code is not None and code and not (outputs and code.startswith("//")) \
                    and code not in lesson_code:
                unmatched.append(f"line {no}: {code[:80]}")
            if current_body is not None:
                current_body.append(line)
            continue
        h = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", line)
        if h:
            level, text = len(h.group(1)), h.group(2)
            if level == 1:
                errors.append(f"Draft line {no}: '{line.strip()}' is an H1. Only the lesson title is H1 "
                              f"(added by this script); lesson sections use '## '.")
            elif level == 2:
                first_heading_seen = True
                if key(text) == "summary" or key(text).startswith("summary checklist"):
                    errors.append(f"Draft line {no}: remove the '## {text}' section. Check the summary's topics "
                                  f"against the notes instead of adding a Summary section.")
                    current_body = None
                    continue
                idx = by_key.get(key(text))
                if idx is None:
                    errors.append(f"Draft line {no}: '## {text}' is not a lesson section. Use the lesson's "
                                  f"section names exactly: " + "; ".join(s["name_md"] for s in sections))
                    current_body = None
                    continue
                if idx in [i for i, _ in seen_sections]:
                    errors.append(f"Draft line {no}: section '{sections[idx]['name_md']}' appears twice.")
                elif idx < last_idx:
                    errors.append(f"Draft line {no}: section '{sections[idx]['name_md']}' is out of lesson order.")
                last_idx = max(last_idx, idx)
                current_body = []
                seen_sections.append((idx, current_body))
            elif current_body is not None:
                current_body.append(line)
            continue
        if not first_heading_seen and line.strip():
            errors.append(f"Draft line {no}: text before the first '## ' section. Every note belongs under "
                          f"a lesson section.")
            first_heading_seen = True
        f = FIGURE_LINE.match(line)
        if f:
            n = int(f.group(1))
            if n not in figures:
                errors.append(f"Draft line {no}: there is no FIGURE {n}. Figures: {sorted(figures) or 'none'}.")
            elif figures[n]["status"] != "captured":
                errors.append(f"Draft line {no}: FIGURE {n} was not captured; remove the placeholder and "
                              f"report the figure to the user instead.")
            elif n in placed:
                errors.append(f"Draft line {no}: FIGURE {n} is placed twice (first on line {placed[n]}).")
            else:
                placed[n] = no
        elif "{{" in line and "FIGURE" in line.upper():
            errors.append(f"Draft line {no}: a figure placeholder must be alone on its line: {{{{FIGURE n}}}}")
        elif re.search(r"!\[\[|!\[[^\]]*\]\(", line):
            errors.append(f"Draft line {no}: don't embed images by hand; use a {{{{FIGURE n}}}} line.")
        if PAGE_REFERENCES.search(line):
            warnings.append(f"Draft line {no}: '{PAGE_REFERENCES.search(line).group(0)}' refers to the lesson "
                            f"page. Notes should stand alone; reword unless it is lesson content.")
        if current_body is not None:
            current_body.append(line)
    if in_code:
        errors.append("A code block is never closed: the draft has an odd number of ``` fences.")

    if unmatched:
        more = f" (and {len(unmatched) - MAX_CODE_WARNINGS} more)" if len(unmatched) > MAX_CODE_WARNINGS else ""
        warnings.append("Code not found in the lesson; copy it exactly from lesson_source.md (only \"// Prints\" "
                        "lines may be added): " + "; ".join(unmatched[:MAX_CODE_WARNINGS]) + more)

    present = {i for i, _ in seen_sections}
    missing = [s["name_md"] for i, s in enumerate(sections) if i not in present]
    if missing:
        errors.append("Missing lesson sections: " + "; ".join(missing))
    for idx, sec_body in seen_sections:
        if not any(l.strip() for l in sec_body):
            errors.append(f"Section '{sections[idx]['name_md']}' is empty.")

    for n, fig in figures.items():
        if fig["status"] == "captured" and n not in placed:
            warnings.append(f"FIGURE {n} ({fig['title']}) is captured but not placed. Place it after the "
                            f"bullet it illustrates in '{fig['section']}'.")

    chars = text_chars(body)
    target = meta["targets"][depth]
    lesson_chars = meta["lesson_text_chars"] or 1
    low, high = round(target * (1 - LENGTH_TOLERANCE)), round(target * (1 + LENGTH_TOLERANCE))
    length = (f"Length: {chars:,} text characters = {chars / lesson_chars:.2f} of the lesson's "
              f"{lesson_chars:,} ({depth} target {target:,}; accepted {low:,}-{high:,}).")

    # A section's budget is its share of the target, from the extractor (sums to the target).
    content_chars = sum(s["text_chars"] for s in sections) or 1
    rows = []  # (section name, characters in the draft, budget)
    for idx, sec_body in seen_sections:
        s = sections[idx]
        budget = s.get("budgets", {}).get(depth, target * s["text_chars"] / content_chars)
        rows.append((s["name_md"], text_chars(sec_body), budget))
    for name, n, budget in rows:
        if budget >= 1 and n < budget * THIN_SECTION:
            warnings.append(f"Section '{name}' has {n:,} characters, {n / budget:.2f} of its budget "
                            f"({round(budget):,}). Restore its main points.")

    length_ok = low <= chars <= high
    if chars < low:
        errors.append(length + f" Add about {target - chars:,} characters to reach the target ({low - chars:,} "
                      f"at minimum), in the sections with the lowest ratio in the table above, restoring points, "
                      f"examples, and consequences the draft dropped.")
    elif chars > high:
        errors.append(length + f" Cut about {chars - target:,} characters to reach the target ({chars - high:,} "
                      f"at minimum), from the sections with the highest ratio in the table above: restatements "
                      f"and secondary detail first, never a topic from the Summary checklist.")
    return errors, warnings, length, rows, length_ok, set(placed)


def section_table(rows):
    lines = ["Prose per section against its budget from lesson_source.md:",
             "  chars  budget  ratio  section"]
    for name, n, budget in rows:
        ratio = f"{n / budget:5.2f}" if budget >= 1 else "    -"
        lines.append(f"  {n:5,}  {round(budget):6,}  {ratio}  {name}")
    return "\n".join(lines)


def tab_indent(lines):
    """Rewrite nested-bullet indentation as one tab per level, as in the user's notes.
    The draft may indent with spaces (any consistent width) or tabs."""
    def width(ws):
        return len(ws.expandtabs(4))

    in_code, widths = None, []
    for line in lines:
        m = FENCE.match(line)
        if m:
            in_code = None if in_code and line.strip().startswith(in_code) else (in_code or m.group(1)[0] * 3)
            continue
        if not in_code:
            ind = NESTED_ITEM.match(line)
            if ind:
                widths.append(width(ind.group(1)))
    if not widths:
        return lines
    unit = min(widths)
    out, in_code = [], None
    for line in lines:
        m = FENCE.match(line)
        if m:
            in_code = None if in_code and line.strip().startswith(in_code) else (in_code or m.group(1)[0] * 3)
        ind = None if (in_code or m) else NESTED_ITEM.match(line)
        if ind:
            level = max(1, round(width(ind.group(1)) / unit))
            line = "\t" * level + line[ind.end():]
        out.append(line)
    return out


def assemble(body, meta, work, number, date):
    sections = meta["sections"]
    by_key = {key(s["name_md"]): s["name_md"] for s in sections}
    figures = {f["n"]: f for f in meta["figures"]}
    out, in_code, blank = [], None, True
    for line in tab_indent(body):
        m = FENCE.match(line)
        if m:
            if in_code is None:
                in_code = m.group(1)[0] * 3
            elif line.strip().startswith(in_code):
                in_code = None
            out.append(line.rstrip())
            blank = False
            continue
        if in_code:
            out.append(line.rstrip("\n"))
            continue
        h = re.match(r"^##\s+(.*?)\s*#*\s*$", line)
        f = FIGURE_LINE.match(line)
        if h and key(h.group(1)) in by_key:
            if out and not blank:
                out.append("")
            out += [f"## {by_key[key(h.group(1))]}", ""]
            blank = True
        elif f:
            fig = figures[int(f.group(1))]
            path = work / fig["file"]
            data = base64.b64encode(path.read_bytes()).decode("ascii")
            alt = re.sub(r"\s+", " ", fig["title"]).strip()
            alt = alt.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")
            if out and not blank:
                out.append("")
            out += [f"![{alt}](data:{MIME.get(path.suffix.lower(), 'image/png')};base64,{data})", ""]
            blank = True
        elif not line.strip():
            if not blank:
                out.append("")
            blank = True
        else:
            out.append(line.rstrip())
            blank = False
    while out and not out[-1].strip():
        out.pop()
    props = ["---", f"Date: {date}"] + [f"{k}: {v}" for k, v in PROPERTIES.items()] + ["---"]
    return "\n".join(props + ["", f"# {meta['title']}", ""] + out) + "\n"


def report(meta, placed):
    """The activity list and diagram notes the user gets in chat, in page order."""
    lines = []
    acts, runs, figs = meta["activities"], meta["runnables"], meta["figures"]
    if acts:
        lines.append(f"Activities to complete on the lesson page ({len(acts)}), in page order:")
        section, previous = None, None
        for a in acts:
            if a["section"] != section:
                section, previous = a["section"], None
                lines += ["", f"**{section}**"]
            if a["prompt"]:
                detail = a["prompt"]
            elif previous and a["lead_in"] and a["lead_in"] == previous["lead_in"]:
                detail = f"the next program after the same lead-in as activity {previous['n']}"
            else:
                detail = a["lead_in"]
            previous = a
            kind = a["kind"] + (" (interactive diagram)" if a.get("visual") else "")
            lines.append(f"{a['n']}. {kind}: {detail}".rstrip(": "))
    else:
        lines.append("No activities inside the lesson's sections.")
    if runs:
        lines += ["", f"Runnable programs on the page ({len(runs)}):"]
        lines += [f"- {r['section']}: {r['title']}" for r in runs]

    captured = [f for f in figs if f["status"] == "captured"]
    missing = [f for f in figs if f["status"] != "captured"]
    visual = [a["n"] for a in acts if a.get("visual")]
    lines += ["", "Diagrams:"]
    if captured:
        lines.append(f"- {len(placed)} of the {len(captured)} diagrams copied from the lesson are in the note.")
    for f in missing:
        lines.append(f"- Tried to add '{f['title']}' (section '{f['section']}') but couldn't: {f['reason']}. "
                     f"It's an important visualization, so look at it on the lesson page.")
    if visual:
        nums = ", ".join(str(n) for n in visual)
        lines.append(f"- Interactive diagram{'s' if len(visual) > 1 else ''} (activit{'ies' if len(visual) > 1 else 'y'} "
                     f"{nums}) draw memory step by step and can't be copied into a note; step through "
                     f"{'them' if len(visual) > 1 else 'it'} on the lesson page.")
    if not figs and not visual:
        lines.append("- The lesson has no diagrams.")
    return "\n".join(lines)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("draft", help="drafted summary body (Markdown)")
    ap.add_argument("--work", required=True, help="work directory written by extract_lesson.py")
    ap.add_argument("--depth", choices=sorted(DEPTH_FRACTIONS), default="in-depth")
    ap.add_argument("--number", type=int, required=True, help="lesson number for the file name")
    ap.add_argument("--date", help="M/D/YYYY in the user's time zone (default: today on this machine)")
    ap.add_argument("--out", default=".", help="folder for the finished note")
    args = ap.parse_args()

    work = Path(args.work)
    meta_path = work / "lesson.json"
    if not meta_path.is_file():
        sys.exit(f"{meta_path} not found. Run extract_lesson.py with --out {work} first.")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    draft_path = Path(args.draft)
    if not draft_path.is_file():
        sys.exit(f"Draft not found: {draft_path}")
    if args.date:
        if not re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", args.date):
            sys.exit(f"--date must look like 10/9/2026 (M/D/YYYY), got {args.date}")
        month, day, year = args.date.split("/")
        date = f"{int(month)}/{int(day)}/{year}"
    else:
        today = datetime.date.today()
        date = f"{today.month}/{today.day}/{today.year}"

    body = strip_preamble(drop_comments(draft_path.read_text(encoding="utf-8").splitlines()))
    errors, warnings, length, rows, length_ok, placed = check(body, meta, args.depth, lesson_code_lines(work))
    activity_report = report(meta, placed)
    (work / "report.md").write_text(activity_report + "\n", encoding="utf-8")

    print(length)
    if not length_ok and rows:
        print(section_table(rows))
    for w in warnings:
        print("WARNING " + w)
    if errors:
        print(f"\n{len(errors)} problem(s); nothing written. Fix the draft and run again:")
        for e in errors:
            print("ERROR " + e)
    else:
        out_dir = Path(args.out)
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"{args.number}. {safe_filename(meta['title'])}.md"
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(assemble(body, meta, work, args.number, date))
        print(f"WROTE {path}")
    print("\n" + activity_report)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
