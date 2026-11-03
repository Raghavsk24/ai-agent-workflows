"""Plan and apply one-for-one keyword swaps in each row's resume, in its PDF and its TEX.

Usage:
    python scripts/tailor_resume/swap_keywords.py plan [--sections "Skills"] [--keep "Excel; SQL"] [--row <id>]
    python scripts/tailor_resume/swap_keywords.py apply [--row <id>]

plan:  for each posting keyword missing from the resume (in keyword-array order, most relevant first), picks the
       resume keyword in the chosen sections whose removal keeps the line's width best: the line must not wrap,
       run past the page's right edge or end with blank space. Whether the two keywords are related does not
       matter. Only keywords the posting never mentions are removed. Writes working/tailor-resume/<id>/plan.json.
apply: rebuilds the row's tailored TEX from its base resume with the planned pairs (all but those marked
       "approved": false), and compiles its PDF from that TEX, so the two files always hold the same swaps. Each
       swap is built and checked on its own: one that would wrap its line, add a page or leave blank space is
       retried with the next-best keyword to remove, or dropped.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import shutil
from pathlib import Path

from common import (
    SKILL_DIR,
    SKILL_MAX_WORDS,
    assigned_rows,
    count_in,
    read_json,
    resume_text as pdf_text,
    row_dir,
    setup_stdout,
    word_pattern,
    workspace,
    write_json,
)

GAP_PT = 12.0   # a line may end at most this far (about one short word) before where it ended before the swap
EDGE_PT = 1.0   # estimated new text must stay this far inside the page's right edge
UNMAPPED = "�"       # a glyph the PDF gives no Unicode for (bullets, dashes); it cannot be read as a keyword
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

def width_info(lines: list[dict]) -> dict:
    """Average width of each glyph by font and size, to estimate how wide a new keyword will be."""
    total: dict = {}
    for line in lines:
        for c in line["chars"]:
            entry = total.setdefault((c["font"], round(c["size"], 1), c["c"]), [0.0, 0])
            entry[0] += c["bbox"][2] - c["bbox"][0]
            entry[1] += 1
    glyph = {key: s / n for key, (s, n) in total.items()}
    letters: dict = {}
    for (font, size, ch), w in glyph.items():
        if ch.isalpha():
            letters.setdefault((font, size), []).append(w)
    return {"glyph": glyph, "letter": {key: sum(v) / len(v) for key, v in letters.items()}}


def estimate_width(word: str, font: str, size: float, info: dict) -> float:
    size = round(size, 1)
    fallback = info["letter"].get((font, size), size * 0.5)
    return sum(info["glyph"].get((font, size, ch), fallback) for ch in word)


def page_edges(lines: list[dict]) -> dict[int, float]:
    """The right edge of each page's text: the end of its longest line."""
    edges: dict[int, float] = {}
    for line in lines:
        edges[line["page"]] = max(edges.get(line["page"], 0.0), line["bbox"][2])
    return edges


def plan_row(row: dict, lines: list[dict], resume_text: str, sections: list[str], keep: list[str]) -> dict | None:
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
            # A resume keyword that contains a posting keyword ("Microsoft Excel" for "Excel") is the one the posting asks for.
            wanted = any(count_in(k, word) for k in keywords)
            if own_mentions(word, posting, keywords) <= 0 and not wanted and word.lower() not in keep_l and count_in(word, resume_text) == 1:
                chars = line["chars"]
                removable.append({"line": li, "start": start, "end": end, "remove": word,
                                  "width": chars[end - 1]["bbox"][2] - chars[start]["bbox"][0],
                                  "font": chars[start]["font"], "size": chars[start]["size"]})
    addable = [(rank, kw) for rank, kw in enumerate(keywords, 1) if not count_in(kw, resume_text)]

    info, edge = width_info(lines), page_edges(lines)
    first_end = {li: line["bbox"][2] for li, line in enumerate(lines)}   # where each line ended before any swap
    end_x = dict(first_end)                                              # where it ends after the swaps chosen so far
    used: set[int] = set()
    pairs, unplaced = [], []
    for rank, kw in addable:
        fits = []
        for j, r in enumerate(removable):
            if j in used:
                continue
            delta = estimate_width(kw, r["font"], r["size"], info) - r["width"]
            new_end = end_x[r["line"]] + delta
            if new_end <= edge[lines[r["line"]]["page"]] - EDGE_PT and first_end[r["line"]] - new_end <= GAP_PT:
                fits.append((abs(delta), j, delta))
        if not fits:
            unplaced.append(kw)
            continue
        fits.sort()
        _, j, delta = fits[0]
        used.add(j)
        r = removable[j]
        end_x[r["line"]] += delta
        pairs.append({"remove": r["remove"], "add": kw, "add_rank": rank, "line": r["line"], "start": r["start"], "end": r["end"],
                      "line_text": lines[r["line"]]["text"], "width_change": round(delta, 1),
                      "alternatives": [{k: removable[j2][k] for k in ("remove", "line", "start", "end")} for _, j2, _ in fits[1:4]]})
    plan = {**row, "resume_hash": file_hash(Path(row["base_pdf"])), "sections": sections, "keep": keep,
            "removable_count": len(removable), "addable_count": len(addable), "unplaced": unplaced, "pairs": pairs}
    write_json(folder / "plan.json", plan)
    print(f"{row['id']}  {row['company']} - {row['role']}: {len(pairs)} planned swaps "
          f"({len(addable)} posting keywords missing, {len(removable)} resume keywords removable)")
    for p in pairs:
        print(f"    {p['remove']}  ->  {p['add']}  ({p['width_change']:+.0f}pt, keyword #{p['add_rank']})")
    if unplaced:
        print(f"    no room for: {', '.join(unplaced)}")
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
    for row in rows:
        plan_row(row, lines, resume_text, matched, split_list(args.keep))


# ---------------------------------------------------------------------------
# apply
# ---------------------------------------------------------------------------

def build(tex: str, row: dict) -> str:
    """Compile `tex` in the row's working folder, under a plain name because pdflatex cannot take the `&` in some titles. Returns an error, or ""."""
    source = row_dir(row) / "resume.tex"
    source.write_text(tex, encoding="utf-8")
    return workspace.compile_tex(source)[1]


def layout(row: dict) -> tuple[int, list[dict]]:
    """(pages, text lines) of the last build."""
    import pymupdf

    with pymupdf.open(str(row_dir(row) / "resume.pdf")) as doc:
        return len(doc), resume_lines(doc)


def structure_problem(base: tuple[int, list[dict]], new: tuple[int, list[dict]]) -> str:
    """Why a swap breaks the layout, or "": an extra page, a wrapped line, text past the right edge, or blank space
    left at the end of a line."""
    (pages0, old), (pages1, cur) = base, new
    if pages1 > pages0:
        return "the new keyword would add a page"
    if len(cur) != len(old):
        return "the new keyword would wrap its line"
    edge = page_edges(old)
    for a, b in zip(old, cur):
        if b["bbox"][2] > edge.get(b["page"], 0.0) + 0.5:
            return "the new keyword runs past the right edge of the page"
        if a["bbox"][2] - b["bbox"][2] > GAP_PT:
            return f"the swap leaves {a['bbox'][2] - b['bbox'][2]:.0f}pt of blank space at the end of a line"
    return ""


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
    with pymupdf.open(row["base_pdf"]) as doc:
        lines = resume_lines(doc)
    tex = Path(row["base_tex"]).read_text(encoding="utf-8")
    resume_text = "\n".join(l["text"] for l in lines)

    error = build(tex, row)
    if error:
        print(f"{row['id']}  {row['company']} - {row['role']}: kept the base resume, because base/{row['base']}.tex does not compile: {error}")
        return
    base_layout = layout(row)
    swapped: list[dict] = []
    rejected: list[tuple[dict, str]] = []
    used_remove: set[str] = set()
    for p in (p for p in plan["pairs"] if p.get("approved") is not False):  # one at a time, so a swap that breaks the layout costs only itself
        error = ""
        if count_in(p["add"], resume_text) or any(s["add"].lower() == p["add"].lower() for s in swapped):
            error = f"'{p['add']}' is already on the resume"
        placed = False
        for option in [] if error else [p, *({**p, **alt} for alt in p.get("alternatives", []))]:
            remove = option["remove"]
            if remove.lower() in used_remove or not count_in(remove, resume_text):
                continue
            span = tex_span(tex, remove, plan["sections"])
            if span is None:
                error = f"'{remove}' is not in base/{row['base']}.tex, so the PDF and TEX would no longer match"
                continue
            trial = tex[:span[0]] + tex_escape(p["add"]) + tex[span[1]:]
            error = build(trial, row) or structure_problem(base_layout, layout(row))
            if not error:
                tex, placed = trial, True
                swapped.append(option)
                used_remove.add(remove.lower())
                break
        if not placed:
            rejected.append((p, error or "no keyword left to remove"))
    build(tex, row)
    out = Path(row["pdf"])
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(row_dir(row) / "resume.pdf", out)
    Path(row["tex"]).write_text(tex, encoding="utf-8")

    # Check the written PDF: every added keyword is readable.
    with pymupdf.open(str(out)) as check:
        text = "\n".join(page.get_text() for page in check)
    missing = [p["add"] for p in swapped if not count_in(p["add"], text)]
    master_text = pdf_text(workspace.master_pdf())
    new_to_user = [p["add"] for p in swapped if not count_in(p["add"], master_text)]
    plan["result"] = {"output": out.relative_to(SKILL_DIR).as_posix(),  # relative, so plans carry no user folder
                      "swapped": [[p["remove"], p["add"]] for p in swapped],
                      "rejected": [[p["remove"], p["add"], why] for p, why in rejected],
                      "not_on_master_resume": new_to_user, "not_readable_after_write": missing}
    write_json(plan_file, plan)

    print(f"{row['id']}  {row['company']} - {row['role']}: {len(swapped)} swaps written to {out}")
    for p in swapped:
        print(f"    {p['remove']}  ->  {p['add']}")
    for p, why in rejected:
        print(f"    SKIPPED {p['remove']} -> {p['add']}: {why}")
    if new_to_user:
        print(f"    NOTE: not on your master resume: {', '.join(new_to_user)}")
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
