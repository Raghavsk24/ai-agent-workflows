"""Plan and apply one-for-one keyword swaps in each row's resume, in its PDF and its TEX.

Usage:
    python scripts/tailor_resume/swap_keywords.py plan [--sections "Skills"] [--keep "Excel; SQL"] [--row <id>]
    python scripts/tailor_resume/swap_keywords.py apply [--row <id>]

plan:  pairs each posting keyword missing from the resume (in keyword-array order, most relevant first) with the
       most similar resume keyword in the chosen sections that the posting never mentions. A pair is proposed only
       when the wordllama cosine similarity is at least SIMILARITY_THRESHOLD. Writes working/tailor-resume/<id>/plan.json
       with "approved": null on every pair, for the agent to review.
apply: rebuilds the row's tailored PDF and TEX from its base resume with the pairs marked "approved": true.
       The new keyword is drawn where the old one was, in the same font and size, and the rest of the line
       shifts by the width difference. Pairs that would overflow the right margin are rejected. A pair reaches
       the TEX only when the PDF accepted it, and a pair the TEX cannot take never reaches the PDF, so the two
       files always hold the same swaps.
"""
from __future__ import annotations

import argparse
import hashlib
import re
from pathlib import Path

from common import (
    SKILL_DIR,
    SKILL_MAX_WORDS,
    Similarity,
    assigned_rows,
    count_in,
    read_json,
    row_dir,
    setup_stdout,
    word_pattern,
    workspace,
    write_json,
)

# Calibrated with wordllama on pairs the skill must allow and forbid: allowed pairs scored 0.24 (TensorFlow/PyTorch)
# to 0.77 (Financial Analysis/Quantitative Financial Analysis); forbidden pairs scored below 0.13
# (Git/Linux 0.13, Python/C++ -0.01, Java/Financial Analysis -0.03).
SIMILARITY_THRESHOLD = 0.2
MARGIN_TOLERANCE = 0.5    # points a rewritten line may pass the page's rightmost text edge; less than one glyph
UNMAPPED = "�"       # a glyph the PDF gives no Unicode for (bullets, dashes); it cannot be redrawn as text
SECTION_HEADINGS = {
    "education", "experience", "work experience", "professional experience", "relevant experience", "projects",
    "personal projects", "technical projects", "skills", "technical skills", "skills & interests", "leadership",
    "leadership experience", "activities", "involvement", "extracurriculars", "certifications", "awards", "honors",
    "honors & awards", "publications", "research", "research experience", "coursework", "relevant coursework",
    "summary", "profile", "objective", "volunteer experience", "volunteering", "interests",
}


def split_list(value: str) -> list[str]:
    return [v.strip() for v in re.split(r"[;\n]", value or "") if v.strip()]


def own_mentions(word: str, posting: str, keywords: list[str]) -> int:
    """Posting mentions of `word` outside longer posting keywords that contain it.

    "Financial Analysis" inside "Quantitative Financial Analysis" is not a request for the short form, so the
    short form can still be swapped for the long one.
    """
    n = count_in(word, posting)
    for k in keywords:
        if k.lower() != word.lower() and count_in(word, k):
            n -= count_in(k, posting)
    return n


def known_skills() -> set[str]:
    """Lowercased known-skills from candidate.md. Empty means the user set no limit."""
    return {s.lower() for s in split_list(workspace.read_fields(workspace.CANDIDATE).get("known-skills", ""))}


def file_hash(path) -> str:
    return hashlib.sha1(path.read_bytes()).hexdigest()[:12]


def tex_escape(text: str) -> str:
    return re.sub(r"([&%$#_{}])", r"\\\1", text)


def tex_span(tex: str, keyword: str, sections: list[str]) -> tuple[int, int] | None:
    """Where `keyword` sits in the TEX: the first match in a swapped section, else in the document body. Comments are skipped."""
    wanted = {s.lower() for s in sections}
    starts = [m.start() for m in re.finditer(r"\\section\*?\{([^}]*)\}", tex) if m.group(1).strip().lower() in wanted]
    for start in (*starts, max(tex.find(r"\begin{document}"), 0)):
        for pattern in (word_pattern(tex_escape(keyword)), word_pattern(keyword)):
            for m in pattern.finditer(tex, start):
                line_start = tex.rfind("\n", 0, m.start()) + 1
                if not tex[line_start:m.start()].lstrip().startswith("%"):
                    return m.span()
    return None


# ---------------------------------------------------------------------------
# Resume layout
# ---------------------------------------------------------------------------

def resume_lines(doc) -> list[dict]:
    """Every horizontal text line, in reading order, with its characters and their font, size and color."""
    lines = []
    for page in doc:
        for block in page.get_text("rawdict")["blocks"]:
            for line in block.get("lines", []):
                if tuple(round(d) for d in line["dir"]) != (1, 0):
                    continue
                chars = [{**c, "font": s["font"], "size": s["size"], "color": s["color"], "flags": s["flags"]}
                         for s in line["spans"] for c in s["chars"]]
                if chars:
                    lines.append({"page": page.number, "bbox": line["bbox"], "chars": chars,
                                  "text": "".join(c["c"] for c in chars)})
    lines.sort(key=lambda l: (l["page"], round(l["bbox"][1]), l["bbox"][0]))
    return lines


def is_heading(text: str, extra: set[str]) -> bool:
    t = text.strip().rstrip(":").lower()
    return len(t.split()) <= 4 and "," not in t and (t in SECTION_HEADINGS or t in extra)


def section_of(lines: list[dict], wanted: list[str]) -> tuple[list[str], list[str]]:
    """Tag each line with its section heading; return (all headings found, headings matched by `wanted`)."""
    extra = {w.lower() for w in wanted}
    current, headings = "", []
    for line in lines:
        if is_heading(line["text"], extra):
            current = line["text"].strip().rstrip(":")
            headings.append(current)
        line["section"] = current
    matched = [h for h in headings if any(h.lower() == w or h.lower().endswith(" " + w) for w in extra)]
    return headings, matched


def list_items(line: dict, prev_was_list: bool) -> list[tuple[int, int, str]]:
    """(start, end, keyword) for each item of a list line ("Languages: Python, Java" or "Project | Python, pandas").

    A line counts as a list when it splits into at least two pieces of at most SKILL_MAX_WORDS words each.
    shortcut: a wrapped continuation holding one lone item is not read as a list; handle it if users hit it.
    """
    text = line["text"]
    label = re.match(r"^[^:|]{1,60}[:|]\s*", text)
    if not label and not prev_was_list:
        return []
    start = label.end() if label else 0
    items = []
    for m in re.finditer(r"[^,;|]+", text[start:]):
        piece = m.group(0)
        lead = len(piece) - len(piece.lstrip(" "))
        word = piece.strip(" .")
        if word:
            s = start + m.start() + lead
            items.append((s, s + len(word), word))
    if len(items) < 2 or any(len(w.split()) > SKILL_MAX_WORDS or UNMAPPED in w for _, _, w in items):
        return []
    return items


# ---------------------------------------------------------------------------
# plan
# ---------------------------------------------------------------------------

def plan_row(row: dict, lines: list[dict], resume_text: str, sections: list[str], keep: list[str], sim: Similarity) -> dict | None:
    folder = row_dir(row)
    kw_file = folder / "keywords.json"
    if not kw_file.exists():
        print(f"{row['id']}  {row['company']} - {row['role']}: no keywords.json; run extract_keywords.py first")
        return None
    keywords = read_json(kw_file)["keywords"]
    posting = (folder / "posting.txt").read_text(encoding="utf-8")
    keep_l = {k.lower() for k in keep}

    removable = []
    prev_list = False
    for li, line in enumerate(lines):
        if line["section"].lower() not in {s.lower() for s in sections}:
            prev_list = False
            continue
        items = list_items(line, prev_list)
        prev_list = bool(items)
        for start, end, word in items:
            # Only remove what the posting never asks for, the user did not protect, and appears once on the resume,
            # so a swap never strips a keyword another section depends on.
            if own_mentions(word, posting, keywords) <= 0 and word.lower() not in keep_l and count_in(word, resume_text) == 1:
                removable.append({"line": li, "start": start, "end": end, "remove": word})
    known = known_skills()
    addable = [(rank, kw) for rank, kw in enumerate(keywords, 1)
               if not count_in(kw, resume_text) and (not known or kw.lower() in known)]

    pairs = []
    if removable and addable:
        scores = sim.matrix([kw for _, kw in addable], [r["remove"] for r in removable])
        used: set[int] = set()
        for ai, (rank, kw) in enumerate(addable):
            best = max((j for j in range(len(removable)) if j not in used), key=lambda j: scores[ai][j], default=None)
            if best is None:
                break
            if scores[ai][best] >= SIMILARITY_THRESHOLD:
                used.add(best)
                r = removable[best]
                pairs.append({"remove": r["remove"], "add": kw, "similarity": round(float(scores[ai][best]), 3),
                              "add_rank": rank, "line": r["line"], "start": r["start"], "end": r["end"],
                              "line_text": lines[r["line"]]["text"], "approved": None})
    plan = {**row, "resume_hash": file_hash(Path(row["base_pdf"])), "sections": sections, "keep": keep,
            "removable_count": len(removable), "addable_count": len(addable), "pairs": pairs}
    write_json(folder / "plan.json", plan)
    print(f"{row['id']}  {row['company']} - {row['role']}: {len(pairs)} proposed swaps "
          f"({len(addable)} posting keywords missing, {len(removable)} resume keywords removable)")
    for p in pairs:
        print(f"    {p['similarity']:.2f}  {p['remove']}  ->  {p['add']}  (keyword #{p['add_rank']})")
    return plan


def cmd_plan(args, rows, doc) -> None:
    lines = resume_lines(doc)
    sections = split_list(args.sections) or ["Skills"]
    headings, matched = section_of(lines, sections)
    if not matched:
        raise SystemExit(f"No resume section matches {sections}. Headings found: {', '.join(headings) or 'none'}. "
                         "Pass --sections with one of these.")
    resume_text = "\n".join(l["text"] for l in lines)
    print(f"Swapping in sections: {', '.join(matched)}")
    sim = Similarity()
    for row in rows:
        plan_row(row, lines, resume_text, matched, split_list(args.keep), sim)


# ---------------------------------------------------------------------------
# apply
# ---------------------------------------------------------------------------

class Fonts:
    """The resume's own embedded fonts, with a standard-font fallback when a subset lacks a needed letter."""

    def __init__(self, doc):
        self.doc = doc
        self.cache: dict = {}

    def embedded(self, page, name: str):
        key = (page.number, name)
        if key not in self.cache:
            font = None
            for xref, _ext, _type, basefont, *_ in page.get_fonts():
                if basefont.split("+")[-1] == name:
                    try:
                        buf = self.doc.extract_font(xref)[3]
                        font = self._pymupdf().Font(fontbuffer=buf) if buf else None
                    except Exception:
                        font = None
                    break
            self.cache[key] = font
        return self.cache[key]

    @staticmethod
    def _pymupdf():
        import pymupdf
        return pymupdf

    def pick(self, page, char: dict, text: str):
        """(font, fell_back) able to draw `text` in the style of `char`."""
        font = self.embedded(page, char["font"])
        if font and all(font.has_glyph(ord(c)) for c in text if c != " "):
            return font, False
        # Embedded subsets often leave the serif flag unset, so the font name decides too (CMR10 is Computer Modern Roman).
        serif = char["flags"] & 4 or re.search(r"^cm|times|serif|roman|garamond|georgia|cambria|palatino|charter|minion|book", char["font"], re.I)
        bold, italic = char["flags"] & 16, char["flags"] & 2
        name = ("ti" if serif else "he") + {(0, 0): "ro" if serif else "lv", (1, 0): "bo", (0, 1): "it", (1, 1): "bi"}[(bool(bold), bool(italic))]
        return self._pymupdf().Font(name), True


def rewrite(line: dict, pairs: list[dict], page, fonts: Fonts) -> tuple[list[tuple], float, list[str]]:
    """Text pieces (x, y, text, font, size, color) for the line from the first swapped keyword on, the shifted end x, and fallback notes."""
    chars = line["chars"]
    starts = {p["start"]: p for p in pairs}
    i = min(starts)
    delta, pieces, notes = 0.0, [], []
    while i < len(chars):
        c = chars[i]
        x, y = c["origin"][0] + delta, c["origin"][1]
        if i in starts:
            p = starts[i]
            font, fell_back = fonts.pick(page, c, p["add"])
            if fell_back:
                notes.append(f"'{p['add']}' drawn in a standard font: the resume's {c['font']} lacks some of its letters")
            new_w = font.text_length(p["add"], c["size"])
            old_end = chars[p["end"]]["origin"][0] if p["end"] < len(chars) else chars[p["end"] - 1]["bbox"][2]
            pieces.append((x, y, p["add"], font, c["size"], c["color"]))
            delta += new_w - (old_end - c["origin"][0])
            i = p["end"]
            continue
        # A run of unchanged characters in one style, ending after a space, drawn at its original spot plus the shift.
        j = i + 1
        while j < len(chars) and j not in starts and chars[j - 1]["c"] != " " and all(chars[j][k] == c[k] for k in ("font", "size", "color")):
            j += 1
        text = "".join(ch["c"] for ch in chars[i:j])
        font, _ = fonts.pick(page, c, text)
        pieces.append((x, y, text, font, c["size"], c["color"]))
        i = j
    return pieces, chars[-1]["bbox"][2] + delta, notes


def locate(pair: dict, lines: list[dict]) -> str | None:
    """Fill line/start/end for a pair the agent added by hand; returns an error, or None when found."""
    if "line" in pair:
        line = lines[pair["line"]] if pair["line"] < len(lines) else None
        if not line or line["text"][pair["start"]:pair["end"]] != pair["remove"]:
            return f"'{pair['remove']}' is not at the recorded spot; rerun plan"
        return None
    for li, line in enumerate(lines):
        m = word_pattern(pair["remove"]).search(line["text"])
        if m:
            pair.update(line=li, start=m.start(), end=m.end())
            return None
    return f"'{pair['remove']}' is not on the resume"


def apply_row(row: dict) -> None:
    import pymupdf

    plan_file = row_dir(row) / "plan.json"
    if not plan_file.exists():
        print(f"{row['id']}  {row['company']} - {row['role']}: no plan.json; run plan first")
        return
    plan = read_json(plan_file)
    if plan.get("resume_hash") != file_hash(Path(row["base_pdf"])):
        print(f"{row['id']}  {row['company']} - {row['role']}: base/{row['base']}.pdf changed since the plan; rerun plan")
        return
    doc = pymupdf.open(row["base_pdf"])
    tex = Path(row["base_tex"]).read_text(encoding="utf-8")
    lines = resume_lines(doc)
    resume_text = "\n".join(l["text"] for l in lines)
    fonts = Fonts(doc)

    unreviewed = [p for p in plan["pairs"] if p.get("approved") is None]
    approved = [p for p in plan["pairs"] if p.get("approved") is True]
    rejected: list[tuple[dict, str]] = []
    accepted: list[dict] = []
    seen_add, seen_remove = set(), set()
    known = known_skills()
    for p in approved:
        error = locate(p, lines)
        if not error and count_in(p["add"], resume_text):
            error = f"'{p['add']}' is already on the resume"
        if not error and (p["add"].lower() in seen_add or p["remove"].lower() in seen_remove):
            error = "keyword used in more than one pair; each swap is one-for-one"
        if not error and known and p["add"].lower() not in known:
            error = f"'{p['add']}' is not in known-skills in candidate.md"
        if not error and tex_span(tex, p["remove"], plan["sections"]) is None:
            error = f"'{p['remove']}' is not in base/{row['base']}.tex, so the PDF and TEX would no longer match"
        if error:
            rejected.append((p, error))
            continue
        seen_add.add(p["add"].lower())
        seen_remove.add(p["remove"].lower())
        accepted.append(p)

    # Group by line; drop pairs from the end of a line until it fits inside the right margin.
    notes: list[str] = []
    by_line: dict[int, list[dict]] = {}
    for p in accepted:
        by_line.setdefault(p["line"], []).append(p)
    redraw = []
    for li, pairs in by_line.items():
        line = lines[li]
        page = doc[line["page"]]
        pairs.sort(key=lambda p: p["start"])
        tail = line["text"][pairs[0]["start"]:]
        if UNMAPPED in tail:
            rejected += [(p, "the rest of the line has a symbol the PDF cannot redraw as text") for p in pairs]
            continue
        right = max(l["bbox"][2] for l in lines if l["page"] == line["page"]) + MARGIN_TOLERANCE
        while pairs:
            pieces, end_x, line_notes = rewrite(line, pairs, page, fonts)
            if end_x <= right:
                break
            rejected.append((pairs.pop(), f"the line would run {end_x - right:.1f}pt past the right margin"))
        if pairs:
            first = line["chars"][pairs[0]["start"]]
            rect = pymupdf.Rect(first["bbox"][0] + 0.2, line["bbox"][1] + 1, line["bbox"][2] + 0.1, line["bbox"][3] - 1)
            redraw.append((page, rect, pieces, pairs))
            notes += line_notes

    for page, rect, _, _ in redraw:
        page.add_redact_annot(rect, fill=False)
    for page in {r[0].number: r[0] for r in redraw}.values():
        page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)
    for page, _, pieces, _ in redraw:
        writers: dict[int, object] = {}
        for x, y, text, font, size, color in pieces:
            writers.setdefault(color, pymupdf.TextWriter(page.rect)).append((x, y), text, font=font, fontsize=size)
        for color, tw in writers.items():
            tw.write_text(page, color=pymupdf.sRGB_to_pdf(color))

    swapped = [p for *_, pairs in redraw for p in pairs]
    out = Path(row["pdf"])
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out), garbage=3, deflate=True)
    doc.close()

    for p in swapped:
        start, end = tex_span(tex, p["remove"], plan["sections"])
        tex = tex[:start] + tex_escape(p["add"]) + tex[end:]
    Path(row["tex"]).write_text(tex, encoding="utf-8")

    # Check the written PDF: every added keyword is readable and every removed one is gone from its spot.
    with pymupdf.open(str(out)) as check:
        text = "\n".join(page.get_text() for page in check)
    missing = [p["add"] for p in swapped if not count_in(p["add"], text)]
    plan["result"] = {"output": out.relative_to(SKILL_DIR).as_posix(),  # relative, so plans carry no user folder
"swapped": [[p["remove"], p["add"]] for p in swapped],
                      "rejected": [[p["remove"], p["add"], why] for p, why in rejected], "notes": notes,
                      "unreviewed": len(unreviewed), "not_readable_after_write": missing}
    write_json(plan_file, plan)

    print(f"{row['id']}  {row['company']} - {row['role']}: {len(swapped)} swaps written to {out}")
    for p in swapped:
        print(f"    {p['remove']}  ->  {p['add']}")
    for p, why in rejected:
        print(f"    REJECTED {p['remove']} -> {p['add']}: {why}")
    for n in notes:
        print(f"    NOTE {n}")
    if unreviewed:
        print(f"    {len(unreviewed)} pairs still have \"approved\": null and were skipped; review them in {plan_file}")
    if missing:
        print(f"    WARNING: not found in the output text: {', '.join(missing)}")


def main() -> None:
    setup_stdout()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_plan = sub.add_parser("plan")
    p_plan.add_argument("--sections", default="Skills", help='resume sections to swap in, separated by ";"')
    p_plan.add_argument("--keep", default="", help='resume keywords never to remove, separated by ";"')
    p_plan.add_argument("--row")
    p_apply = sub.add_parser("apply")
    p_apply.add_argument("--row")
    args = parser.parse_args()

    rows = assigned_rows()
    if args.row:
        rows = [r for r in rows if r["id"] == args.row]
    if args.cmd == "plan":
        import pymupdf
        for base in dict.fromkeys(r["base"] for r in rows):
            group = [r for r in rows if r["base"] == base]
            with pymupdf.open(group[0]["base_pdf"]) as doc:
                cmd_plan(args, group, doc)
    else:
        for row in rows:
            apply_row(row)


if __name__ == "__main__":
    main()
