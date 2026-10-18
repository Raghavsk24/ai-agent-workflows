"""Check a drafted README against the README format and report every rule it breaks."""

import argparse
import re
import sys
from pathlib import Path

# Import the sibling scripts without leaving __pycache__ folders inside the skill.
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import badges  # noqa: E402  (sibling script)
import scan_repo  # noqa: E402

# Section order the format requires; the two marked optional may be left out.
SECTIONS = ["Tech Stack", "System Overview", "Repository Layout", "How it Works", "Getting Started", "License"]
OPTIONAL = {"System Overview", "Repository Layout"}

# Intro: 4-5 sentences that say what the project is (achievement sentences, the bold ones, are extra).
INTRO_MIN_SENTENCES, INTRO_MAX_SENTENCES = 4, 5

# A brief intro runs about 400-650 prose characters. In testing, intros of 414 and 534 characters read as
# brief, while 723 and 766 had drifted into mechanics and background that belong in How it Works.
INTRO_MAX_CHARS = 650

# How it Works shapes required by the format.
STEPS_MIN, STEPS_MAX = 5, 8
SECTIONS_MIN, SECTIONS_MAX = 3, 5
MAX_IMAGES_PER_PART, MAX_IMAGES_TOTAL = 2, 5
MAX_CODE_PER_PART, MAX_CODE_TOTAL = 1, 5
MAX_CODE_LINES = 12

# How it Works length targets, in prose characters per step or section (code, images, tables excluded).
# Calibrated on reference READMEs: steps averaging about 310 characters read as too brief (target 1.3x that),
# and sections averaging about 1,220 characters read as too wordy (target 0.75x that).
STEP_TARGET = 405
SECTION_TARGET = 920

# Allowed distance of the whole How it Works section from (count x target) before a warning.
LENGTH_TOLERANCE = 0.25

# One step or section below or above these fractions of its target reads as a stub or a wall of text.
THIN_FRACTION, LONG_FRACTION = 0.4, 2.0

# Paragraphs longer than this read as a block of text.
MAX_PARAGRAPH_CHARS = 450

# The optional intro line under "How it Works", before the first step or section.
MAX_HOW_INTRO_SENTENCES = 2

# Getting Started needs at least clone, install, and run.
MIN_START_STEPS = 3

# Diagram and layout lines wider than this scroll sideways on GitHub.
MAX_BLOCK_WIDTH = 100

# Commands that differ between macOS/Linux and Windows, so both variants are needed when one appears.
OS_SPECIFIC = re.compile(r"(\bsource\s+\S*activate|/bin/activate|\\Scripts\\|\bexport\s+[A-Z_]+=|\bpython3\b|"
                         r"\bchmod\b|\bbrew\s|\bapt(-get)?\s|\$env:|\bset\s+[A-Z_]+=)")

# Strings that look like real credentials; a README must never contain one.
SECRET = re.compile(r"(sk-ant-[A-Za-z0-9_-]{10,}|sk-[A-Za-z0-9]{24,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|"
                    r"AIza[0-9A-Za-z_-]{30,}|xox[baprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|"
                    r"eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}|sb_secret_[A-Za-z0-9_-]{8,})")

# Leftover drafting markers that must never ship.
PLACEHOLDER = re.compile(r"\b(TODO|TBD|FIXME|lorem ipsum)\b|\{\{|\[Name of", re.I)

# Short license names accepted in the License section.
LICENSE_NAME = re.compile(r"^(MIT|Apache[- ]2\.0|GPL[- ]?[23]\.0|LGPL[- ]?[23]\.[01]|AGPL[- ]?3\.0|MPL[- ]2\.0|"
                          r"BSD[- ][23][- ]Clause|ISC|Unlicense|CC0[- ]1\.0|CC[- ]BY[- -A-Z0-9.]*|[\w.+-]+(\s[\w.+-]+){0,3})$")

# Words that end in a period without ending a sentence.
ABBREVIATIONS = ["e.g.", "i.e.", "etc.", "vs.", "approx.", "Dr.", "Mr.", "Ms.", "St.", "U.S.", "No.", "Inc.", "Ltd."]

# Technologies that, named in the intro, mean the stack leaked into it (used when no repo is given).
COMMON_TECH = ["React", "Next.js", "Vue", "Angular", "Svelte", "TypeScript", "JavaScript", "Python", "FastAPI",
               "Flask", "Django", "Node.js", "Express", "TensorFlow", "PyTorch", "Keras", "scikit-learn",
               "OpenCV", "Supabase", "Firebase", "Firestore", "PostgreSQL", "MongoDB", "Docker", "Tailwind",
               "Vercel", "Arduino", "Raspberry Pi", "Claude", "OpenAI", "Gemini", "LangChain", "Hugging Face"]

# Markdown patterns: code fences, <img> tags, Markdown images, step titles, and Getting Started step lines.
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
IMG_TAG = re.compile(r"<img\b[^>]*>", re.I)
MD_IMAGE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)[^)]*\)")
STEP_TITLE = re.compile(r"^Step (\d+): \S")
START_STEP = re.compile(r"^\*\*(\d+)\.\s+[^*]+\*\*\s*$")


class Report:
    def __init__(self):
        self.errors, self.warnings, self.notes = [], [], []

    def error(self, where, msg):
        self.errors.append(f"[{where}] {msg}")

    def warn(self, where, msg):
        self.warnings.append(f"[{where}] {msg}")

    def note(self, where, msg):
        self.notes.append(f"[{where}] {msg}")


def norm_name(text):
    return re.sub(r"[^a-z0-9]", "", text.lower())


def split_blocks(lines):
    """Yield (kind, lines) for paragraphs, code blocks, and blank separators, keeping code intact."""
    blocks, current, fence = [], [], None
    for line in lines:
        m = FENCE.match(line)
        if fence:
            current.append(line)
            if m and line.strip().startswith(fence):
                blocks.append(("code", current))
                current, fence = [], None
            continue
        if m:
            if current:
                blocks.append(("text", current))
            current, fence = [line], m.group(1)[0] * 3
            continue
        if not line.strip():
            if current:
                blocks.append(("text", current))
                current = []
            continue
        current.append(line)
    if current:
        blocks.append(("code" if fence else "text", current))
    return blocks


def prose(text_lines):
    """Prose characters of text lines: no HTML, tables, images, headings, or Markdown marks."""
    out = []
    for line in text_lines:
        s = line.strip()
        if not s or s.startswith(("<", "|", "#")) or MD_IMAGE.fullmatch(s):
            continue
        s = re.sub(r"^([-*+]|\d+[.)])\s+", "", s)
        s = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", s)
        s = re.sub(r"<[^>]+>", "", s)
        s = s.replace("**", "").replace("`", "").replace("*", "")
        out.append(s)
    return re.sub(r"\s+", " ", " ".join(out)).strip()


def sentences(text):
    """Split prose into sentences without breaking on abbreviations, decimals, or URLs."""
    protected = re.sub(r"`[^`]*`", "CODE", text)
    protected = re.sub(r"https?://\S+", "URL", protected)
    for abbr in ABBREVIATIONS:
        protected = protected.replace(abbr, abbr.replace(".", "\x00"))
    parts = re.split(r"(?<=[.!?])[*_]*\s+(?=[*_\"'(]*[A-Z0-9])", protected)
    return [p.replace("\x00", ".").strip() for p in parts if p.strip()]


def parse(md_lines):
    """Split the README into the H1 line index, intro lines, and H2 sections (outside code blocks)."""
    h1, sections, current, fence = [], [], None, None
    intro = []
    for i, line in enumerate(md_lines):
        m = FENCE.match(line)
        if fence:
            if m and line.strip().startswith(fence):
                fence = None
        elif m:
            fence = m.group(1)[0] * 3
        elif re.match(r"^#\s", line):
            h1.append(i)
            continue
        elif re.match(r"^##\s", line):
            current = {"title": line[3:].strip(), "line": i + 1, "lines": []}
            sections.append(current)
            continue
        if current is not None:
            current["lines"].append(line)
        elif h1:
            intro.append(line)
    return h1, intro, sections


def images_in(lines):
    text = "\n".join(lines)
    return IMG_TAG.findall(text), MD_IMAGE.findall(text)


def check_image_table(where, lines, count, rep):
    """Two or more images: one <table>, two cells per row, count/2 rows, every image width 100%."""
    text = "\n".join(lines)
    tables = re.findall(r"<table\b.*?</table>", text, re.I | re.S)
    if len(tables) != 1:
        rep.error(where, f"{count} images must sit in one <table> with two columns.")
        return
    rows = re.findall(r"<tr\b.*?</tr>", tables[0], re.I | re.S)
    for n, row in enumerate(rows, 1):
        cells = re.findall(r"<td\b.*?</td>", row, re.I | re.S)
        if len(cells) != 2:
            rep.error(where, f"Table row {n} has {len(cells)} cells; every row needs exactly 2.")
    if len(rows) != count // 2:
        rep.error(where, f"{count} images need {count // 2} table rows; found {len(rows)}.")
    for tag in IMG_TAG.findall(tables[0]):
        check_img_tag(where, tag, rep)
    outside = len(IMG_TAG.findall(text)) - len(IMG_TAG.findall(tables[0]))
    if outside:
        rep.error(where, f"{outside} image(s) sit outside the table.")


def check_img_tag(where, tag, rep):
    if not re.search(r'width\s*=\s*["\']?100%', tag, re.I):
        rep.error(where, f"Image needs width=\"100%\": {tag[:90]}")
    if re.search(r"height\s*=", tag, re.I):
        rep.error(where, f"Remove the height attribute so the image keeps its full height: {tag[:90]}")
    if not re.search(r'alt\s*=\s*["\'][^"\']+', tag, re.I):
        rep.warn(where, f"Image has no alt text: {tag[:90]}")


def check_intro(md_lines, h1_lines, intro, repo, techs, rep):
    if len(h1_lines) != 1:
        rep.error("Title", f"Found {len(h1_lines)} level-1 headings; the README has exactly one, the project name.")
        if not h1_lines:
            return
    first_content = next((i for i, l in enumerate(md_lines) if l.strip()), None)
    if first_content != h1_lines[0]:
        rep.error("Title", "Nothing may come before the '# Project Name' heading.")
    title = md_lines[h1_lines[0]][2:].strip()
    if repo:
        name = scan_repo.repo_name(repo)
        if norm_name(title) != norm_name(name):
            rep.error("Title", f"'# {title}' must match the repo name '{name}' (spacing and case may differ).")

    blocks = split_blocks(intro)
    if not blocks or blocks[0][0] != "text" or blocks[0][1][0].lstrip().startswith(("-", "<", "!", "|")):
        rep.error("Intro", "The heading must be followed by the 4-5 sentence description paragraph.")
        return
    para = prose(blocks[0][1])
    sents = sentences(para)
    raw_sents = sentences(" ".join(l.strip() for l in blocks[0][1]))
    achievements = [s for s in raw_sents if "**" in s]
    described = len(sents) - len(achievements)
    if not INTRO_MIN_SENTENCES <= described <= INTRO_MAX_SENTENCES:
        rep.error("Intro", f"The description has {described} sentences (plus {len(achievements)} bold achievement "
                           f"sentence(s)); it needs {INTRO_MIN_SENTENCES}-{INTRO_MAX_SENTENCES}.")
    desc_chars = len(prose([" ".join(s for s in raw_sents if "**" not in s)]))
    if desc_chars > INTRO_MAX_CHARS:
        rep.warn("Intro", f"The description runs {desc_chars} characters; a brief intro is about 400-{INTRO_MAX_CHARS}. "
                          "Keep what the project does and for whom, and move mechanics, numbers, and background into "
                          "How it Works.")
    named = [t for t in techs if re.search(rf"(?<![\w.]){re.escape(t)}(?![\w])", para)]
    if named:
        rep.warn("Intro", "The description names technologies (" + ", ".join(named) + "). The intro says what the "
                 "project is; the stack belongs in Tech Stack unless the technology is the product itself.")

    rest = blocks[1:]
    i = 0
    while i < len(rest) and rest[i][0] == "text" and all(re.match(r"^\s*[-*]\s", l) for l in rest[i][1]):
        for line in rest[i][1]:
            if not re.match(r"^\s*[-*]\s+\*\*[^*]+:\*\*\s+(<?https?://\S+>?|\[https?://[^\]]+\]\(https?://[^)]+\))\s*$", line):
                rep.error("Intro", f"Link bullets look like '- **Live App:** https://example.com' (bold label "
                                   f"with colon, then the full URL): {line.strip()[:90]}")
        i += 1

    image_blocks = rest[i:]
    tags, md_imgs = images_in([l for _, b in image_blocks for l in b])
    if md_imgs:
        rep.error("Intro", "Use <img> tags (width=\"100%\") for project images, not Markdown image syntax.")
    count = len(tags) + len(md_imgs)
    stray = [b for kind, b in image_blocks if kind == "code" or (
        prose(b) and not all(l.strip().startswith("<") for l in b))]
    if stray:
        rep.error("Intro", "Only link bullets, <br>, and images may follow the description: "
                           + stray[0][0].strip()[:90])
    if count == 0:
        return
    texts = [l.strip() for _, b in image_blocks for l in b]
    first_img = next(n for n, l in enumerate(texts) if re.search(r"<(img|table|p|div)\b", l, re.I))
    if not (first_img > 0 and re.fullmatch(r"<br\s*/?>", texts[first_img - 1], re.I)):
        rep.error("Intro", "Put <br> on its own line right before the image(s).")
    if count == 1:
        if any("<table" in t.lower() for t in texts):
            rep.error("Intro", "A single image stands alone at full width, not inside a table.")
        for tag in tags:
            check_img_tag("Intro", tag, rep)
    elif count % 2:
        rep.error("Intro", f"{count} images: the table needs an even number. Ask the user for one more image or "
                           "drop one (a single image is the only odd count allowed).")
    else:
        check_image_table("Intro", texts, count, rep)


def check_tech_stack(sec, catalog_urls, rep):
    where = "Tech Stack"
    text = "\n".join(sec["lines"])
    if re.search(r"^#{3,6}\s", text, re.M):
        rep.error(where, "No subheadings: the section is only centered rows of badges.")
    if not re.search(r'align\s*=\s*["\']?center', text, re.I):
        rep.error(where, 'Center the badges: wrap the rows in <div align="center"> ... </div>.')

    # GitHub only renders Markdown inside an HTML block when a blank line follows the opening tag.
    lines = sec["lines"]
    for n, line in enumerate(lines[:-1]):
        if re.fullmatch(r"\s*<div\b[^>]*>\s*", line, re.I) and lines[n + 1].strip().startswith(("![", "[![")):
            rep.error(where, 'Leave a blank line after <div align="center">, or GitHub shows the badges as raw Markdown.')

    rows = []
    p_rows = re.findall(r"<p\b[^>]*align[^>]*>(.*?)</p>", text, re.I | re.S)
    if p_rows:
        rows = [r for r in p_rows if r.strip()]
    else:
        for kind, block in split_blocks(sec["lines"]):
            body = [l for l in block if not re.fullmatch(r"\s*</?(div|p)\b[^>]*>\s*", l, re.I)]
            if body:
                rows.append("\n".join(body))
    counts = []
    for n, row in enumerate(rows, 1):
        urls = [u for u in MD_IMAGE.findall(row)] + re.findall(r'<img\b[^>]*src\s*=\s*["\']([^"\']+)', row, re.I)
        leftover = MD_IMAGE.sub("", row)
        leftover = re.sub(r"<img\b[^>]*>|</?a\b[^>]*>|\[|\]\([^)]*\)|&nbsp;|</?(p|div)\b[^>]*>", "", leftover, flags=re.I)
        if leftover.strip():
            rep.error(where, f"Row {n} has text besides badges: '{leftover.strip()[:60]}'. The section holds only badges.")
        counts.append(len(urls))
        for url in urls:
            if badges.clean_url(url) not in catalog_urls:
                rep.error(where, f"Row {n}: badge not from Badges4 or Ileriayo/markdown-badges: {url[:100]}. "
                                 "Get badges with badges.py.")
    if len(rows) != badges.ROW_COUNT:
        rep.error(where, f"{len(rows)} rows of badges; the format has exactly {badges.ROW_COUNT}.")
    for n, c in enumerate(counts, 1):
        if c < badges.MIN_PER_ROW:
            rep.error(where, f"Row {n} has {c} badges; every row needs at least {badges.MIN_PER_ROW}.")
    if len(counts) == badges.ROW_COUNT and max(counts[0], counts[-1]) > min(counts[1:-1]):
        rep.warn(where, f"Row sizes {counts}: shorter rows usually go first and last, longer rows in the middle.")
    all_urls = MD_IMAGE.findall(text) + re.findall(r'<img\b[^>]*src\s*=\s*["\']([^"\']+)', text, re.I)
    dupes = {u for u in all_urls if all_urls.count(u) > 1}
    if dupes:
        rep.error(where, f"Repeated badge(s): {', '.join(sorted(dupes))[:120]}")


def only_code_block(sec, where, rep):
    """System Overview and Repository Layout hold one code block and nothing else."""
    blocks = split_blocks(sec["lines"])
    code = [b for kind, b in blocks if kind == "code"]
    text = [b for kind, b in blocks if kind == "text"]
    if len(code) != 1:
        rep.error(where, f"The section holds exactly one text-diagram code block; found {len(code)}.")
    if text:
        rep.error(where, f"Nothing goes outside the code block: '{text[0][0].strip()[:70]}'.")
    if not code:
        return []
    body = code[0][1:-1]
    wide = [l for l in body if len(l) > MAX_BLOCK_WIDTH]
    if wide:
        rep.warn(where, f"{len(wide)} line(s) are wider than {MAX_BLOCK_WIDTH} characters and will scroll on GitHub.")
    return body


def tree_paths(body):
    """Paths named in a rendered tree (lines like '│   ├── api/   <- description')."""
    stack, paths = [], []
    for line in body[1:]:
        m = re.match(r"^((?:│   |    |\|   )*)(?:├── |└── |\|-- |`-- )(.+?)(?:\s{2,}<-.*|\s*<-.*)?$", line)
        if not m:
            continue
        depth = len(m.group(1)) // 4
        name = m.group(2).strip().rstrip("/")
        stack = stack[:depth] + [name]
        paths.append("/".join(stack))
    return paths


def check_layout(sec, repo, rep):
    where = "Repository Layout"
    body = only_code_block(sec, where, rep)
    for line in body[1:]:
        if not line.strip() or re.fullmatch(r"[│|\s]+", line):
            continue
        if "<-" not in line:
            rep.error(where, f"Every entry needs '<- description': {line.strip()[:70]}")
            continue
        words = len(line.split("<-", 1)[1].split())
        if not scan_repo.DESC_MIN_WORDS <= words <= scan_repo.DESC_MAX_WORDS:
            rep.error(where, f"Description has {words} words; it needs {scan_repo.DESC_MIN_WORDS}-"
                             f"{scan_repo.DESC_MAX_WORDS}: {line.strip()[:80]}")
    if not repo:
        return
    files = scan_repo.list_files(repo)
    dirs = scan_repo.list_dirs(files)
    if len(dirs) < scan_repo.LAYOUT_MIN_DIRS:
        rep.error(where, f"The repo has {len(dirs)} directories; Repository Layout is only for "
                         f"{scan_repo.LAYOUT_MIN_DIRS}+. Remove the section.")
    paths = tree_paths(body)
    if body and not paths:
        rep.warn(where, "Could not read the tree. Render it with scan_repo.py --render so paths can be checked.")
        return
    known = set(files) | {"/".join(f.split("/")[:i]) for f in files for i in range(1, f.count("/") + 1)}
    for p in paths:
        if p not in known:
            rep.error(where, f"'{p}' is not in the repo.")
    missing = [d for d in dirs if d not in paths]
    if missing:
        rep.warn(where, "Directories missing from the layout: " + ", ".join(f"{d}/" for d in missing[:15])
                 + (" ..." if len(missing) > 15 else ""))


def check_how(sec, rep):
    where = "How it Works"
    lines = sec["lines"]
    parts, intro, current = [], [], None
    fence = None
    for line in lines:
        m = FENCE.match(line)
        if fence:
            if m and line.strip().startswith(fence):
                fence = None
        elif m:
            fence = m.group(1)[0] * 3
        elif re.match(r"^###\s", line):
            current = {"title": line[4:].strip(), "lines": []}
            parts.append(current)
            continue
        elif re.match(r"^#{4,6}\s", line):
            rep.error(where, f"Only ### headings for steps or sections: {line.strip()[:60]}")
        (current["lines"] if current else intro).append(line)

    intro_blocks = split_blocks(intro)
    if intro_blocks:
        if len(intro_blocks) > 1 or intro_blocks[0][0] == "code" or len(sentences(prose(intro_blocks[0][1]))) > MAX_HOW_INTRO_SENTENCES:
            rep.warn(where, "Before the first step or section, allow at most one short line (where the logic lives).")
        if images_in(intro)[0] or images_in(intro)[1]:
            rep.error(where, "Images belong inside a step or section, not before the first one.")

    if not parts:
        rep.error(where, "No ### steps or sections found.")
        return
    steps = [STEP_TITLE.match(p["title"]) for p in parts]
    if any(steps) and not all(steps):
        rep.error(where, "Mix of 'Step N:' and plain titles. Use the steps format or the sections format, not both.")
        return
    is_steps = all(steps)
    if is_steps:
        nums = [int(s.group(1)) for s in steps]
        if nums != list(range(1, len(nums) + 1)):
            rep.error(where, f"Steps must be numbered 1..{len(nums)} in order; found {nums}.")
        if not STEPS_MIN <= len(parts) <= STEPS_MAX:
            rep.error(where, f"{len(parts)} steps; the steps format has {STEPS_MIN}-{STEPS_MAX}.")
    else:
        if not SECTIONS_MIN <= len(parts) <= SECTIONS_MAX:
            rep.error(where, f"{len(parts)} sections; the sections format has {SECTIONS_MIN}-{SECTIONS_MAX}. "
                             "(If these are steps, title them 'Step N: Name'.)")
        for p in parts:
            if re.match(r"^(\d+[.):]?\s|(Section|Part|Step)\s*\d+\b)", p["title"], re.I):
                rep.error(where, f"Section titles are only the name, no number: '### {p['title']}'.")

    target = STEP_TARGET if is_steps else SECTION_TARGET
    unit = "step" if is_steps else "section"
    total_imgs = total_code = 0
    lengths = []
    for p in parts:
        label = f"{where} > {p['title'][:40]}"
        tags, md_imgs = images_in(p["lines"])
        n_img = len(tags) + len(md_imgs)
        total_imgs += n_img
        if n_img > MAX_IMAGES_PER_PART:
            rep.error(label, f"{n_img} images; at most {MAX_IMAGES_PER_PART} per {unit}.")
        elif n_img == 2:
            check_image_table(label, p["lines"], 2, rep)
        for tag in tags:
            if n_img == 1:
                check_img_tag(label, tag, rep)
        blocks = split_blocks(p["lines"])
        code = [b for kind, b in blocks if kind == "code"]
        total_code += len(code)
        if len(code) > MAX_CODE_PER_PART:
            rep.error(label, f"{len(code)} code snippets; at most {MAX_CODE_PER_PART} per {unit} (merge or cut).")
        for b in code:
            n_lines = len(b) - 2
            if n_lines > MAX_CODE_LINES:
                rep.error(label, f"Code snippet has {n_lines} lines; the limit is {MAX_CODE_LINES}.")
        chars = len(prose([l for kind, b in blocks if kind == "text" for l in b]))
        lengths.append((p["title"], chars))
        if chars < target * THIN_FRACTION:
            rep.warn(label, f"{chars} prose characters reads as a stub (target about {target} per {unit}). "
                            "Add what happens and why, not filler.")
        elif chars > target * LONG_FRACTION:
            rep.warn(label, f"{chars} prose characters is long (target about {target} per {unit}); cut or move "
                            "detail into the code snippet or image.")
        for kind, b in blocks:
            if kind != "text":
                continue
            paras, cur = [], []
            for l in b:
                if re.match(r"^\s*([-*+]|\d+[.)])\s", l) and cur:
                    paras.append(cur)
                    cur = []
                cur.append(l)
            paras.append(cur)
            for para in paras:
                size = len(prose(para))
                if size > MAX_PARAGRAPH_CHARS:
                    rep.warn(label, f"A {size}-character paragraph reads as a block of text (limit "
                                    f"{MAX_PARAGRAPH_CHARS}). Split it, or turn discrete items into bullets or "
                                    "bold lead-ins.")
    if total_imgs > MAX_IMAGES_TOTAL:
        rep.error(where, f"{total_imgs} images in the section; the limit is {MAX_IMAGES_TOTAL}.")
    if total_code > MAX_CODE_TOTAL:
        rep.error(where, f"{total_code} code snippets in the section; the limit is {MAX_CODE_TOTAL}.")
    total = sum(c for _, c in lengths)
    goal = target * len(parts)
    if abs(total - goal) > goal * LENGTH_TOLERANCE:
        detail = "; ".join(f"{t[:28]}: {c}" for t, c in lengths)
        rep.warn(where, f"{total} prose characters across {len(parts)} {unit}s; aim for about {goal} "
                        f"(±{int(LENGTH_TOLERANCE * 100)}%). Per {unit}: {detail}.")


def check_getting_started(sec, repo_info, rep):
    where = "Getting Started"
    lines = sec["lines"]
    blocks = split_blocks(lines)
    text_lines = [l for kind, b in blocks if kind == "text" for l in b]
    if any(re.match(r"^#{3,6}\s", l) for l in text_lines):
        rep.error(where, "No headings here. Steps are bold numbered lines such as '**1. Clone the repository**'.")
    if any(re.match(r"^\s*\d+\.\s", l) for l in text_lines):
        rep.error(where, "Write steps as bold lines ('**2. Install dependencies**'), not a Markdown numbered list.")
    nums = [int(m.group(1)) for l in text_lines for m in [START_STEP.match(l.strip())] if m]
    if len(nums) < MIN_START_STEPS:
        rep.error(where, f"Found {len(nums)} bold numbered steps; Getting Started needs at least {MIN_START_STEPS}.")
    elif nums != list(range(1, len(nums) + 1)):
        rep.error(where, f"Steps must be numbered 1..{len(nums)} in order; found {nums}.")
    code = "\n".join(l for kind, b in blocks if kind == "code" for l in b)
    body = "\n".join(lines)
    if OS_SPECIFIC.search(code):
        if not re.search(r"\bWindows\b", body) or not re.search(r"\b(macOS|Mac|Linux)\b", body):
            rep.warn(where, "Some commands differ by OS (venv activation, export, python3). Give separate "
                            "macOS/Linux and Windows snippets under the same step.")
    if repo_info and repo_info.get("deploy"):
        if not re.search(r"\bproduction\b", body, re.I):
            rep.warn(where, f"The repo has a production path ({', '.join(repo_info['deploy'])}); add the production run "
                            "or deploy command as its own snippet under the run step, next to the local one.")


def check_license(sec, repo, rep):
    where = "License"
    content = [l.strip() for l in sec["lines"] if l.strip()]
    if len(content) != 1 or not LICENSE_NAME.match(content[0]) or len(content[0].split()) > 4:
        rep.error(where, "The section holds only the license name on one line, for example 'MIT'.")
        return
    if not repo:
        return
    info = scan_repo.collect(repo, scan_repo.list_files(repo))
    found = info["license"]
    if found and found != "unknown type" and norm_name(found) != norm_name(content[0]):
        rep.error(where, f"The README says '{content[0]}' but the LICENSE file is {found}. Use {found} or ask the user.")
    if not found:
        rep.note(where, "The repo has no LICENSE file, so the README line alone does not license the code. Tell the "
                        "user and offer to add the standard LICENSE file.")


def repo_details(repo):
    files = scan_repo.list_files(repo)
    info = scan_repo.collect(repo, files)
    techs = [t for t, v in info["techs"].items() if v["kind"] == "core" and len(t) > 2]
    deploy = [t for t in ("Vercel", "Firebase", "Netlify", "Docker", "Heroku", "Render", "HuggingFace") if t in info["techs"]]
    for scripts in info["scripts"].values():
        if "start" in scripts or "deploy" in scripts:
            deploy = deploy or ["a production start script"]
    return {"techs": techs, "deploy": deploy}


def check(readme, repo):
    rep = Report()
    md_lines = Path(readme).read_text(encoding="utf-8").splitlines()
    full = "\n".join(md_lines)
    catalog_urls = badges.known_urls(badges.load_catalog())
    repo_info = repo_details(repo) if repo else None
    techs = (repo_info["techs"] if repo_info else []) or COMMON_TECH

    h1, intro, sections = parse(md_lines)
    check_intro(md_lines, h1, intro, repo, techs, rep)

    if re.search(r"<h[1-6]\b", full, re.I):
        rep.error("Headings", "Use Markdown headings (#, ##, ###), not HTML <h1>-<h6> tags.")
    titles = [s["title"] for s in sections]
    unknown = [t for t in titles if t not in SECTIONS]
    for t in unknown:
        close = [s for s in SECTIONS if norm_name(s) == norm_name(t)]
        hint = f" Write it exactly as '## {close[0]}'." if close else " Allowed: " + ", ".join(SECTIONS) + "."
        rep.error("Sections", f"'## {t}' is not part of the format.{hint}")
    known = [t for t in titles if t in SECTIONS]
    if known != sorted(known, key=SECTIONS.index) or len(set(known)) != len(known):
        rep.error("Sections", "Sections must appear once each, in this order: " + " > ".join(SECTIONS) + ".")
    for required in SECTIONS:
        if required not in OPTIONAL and required not in titles:
            rep.error("Sections", f"Missing '## {required}'.")

    by_title = {s["title"]: s for s in sections}
    for s in sections:
        if not any(l.strip() for l in s["lines"]):
            rep.error(s["title"], "The section is empty.")
    if "Tech Stack" in by_title:
        check_tech_stack(by_title["Tech Stack"], catalog_urls, rep)
    if "System Overview" in by_title:
        only_code_block(by_title["System Overview"], "System Overview", rep)
    if "Repository Layout" in by_title:
        check_layout(by_title["Repository Layout"], repo, rep)
    elif repo:
        n_dirs = len(scan_repo.list_dirs(scan_repo.list_files(repo)))
        if n_dirs >= scan_repo.LAYOUT_MIN_DIRS:
            rep.note("Repository Layout", f"The repo has {n_dirs} directories; a Repository Layout usually helps here.")
    if "How it Works" in by_title:
        check_how(by_title["How it Works"], rep)
    if "Getting Started" in by_title:
        check_getting_started(by_title["Getting Started"], repo_info, rep)
    if "License" in by_title:
        check_license(by_title["License"], repo, rep)

    for n, line in enumerate(md_lines, 1):
        if SECRET.search(line):
            rep.error("Secrets", f"Line {n} looks like a real credential. Replace it with an empty value.")
        if PLACEHOLDER.search(line):
            rep.error("Placeholders", f"Line {n} still has a placeholder: {line.strip()[:70]}")
    if repo:
        for ref in re.findall(r'(?:src\s*=\s*["\']|\]\()([^"\')\s]+)', full):
            if not re.match(r"^(https?:|mailto:|#|data:)", ref) and not (Path(repo) / ref).exists():
                rep.warn("Links", f"Relative path '{ref}' does not exist in the repo.")
    else:
        rep.note("Repo", "No --repo given, so the repo name, layout paths, license file, and production checks were skipped.")
    return rep


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("readme", help="the drafted README.md")
    ap.add_argument("--repo", help="repository root (default: the README's folder if it looks like a repo)")
    args = ap.parse_args()

    readme = Path(args.readme)
    if not readme.is_file():
        sys.exit(f"File not found: {readme}")
    repo = Path(args.repo) if args.repo else None
    if repo is None:
        parent = readme.resolve().parent
        markers = (".git", "package.json", "pyproject.toml", "requirements.txt", "src")
        if any((parent / m).exists() for m in markers):
            repo = parent
    if repo is not None and not repo.is_dir():
        sys.exit(f"Repo not found: {repo}")

    rep = check(readme, repo)
    for e in rep.errors:
        print(f"ERROR {e}")
    for w in rep.warnings:
        print(f"WARNING {w}")
    for n in rep.notes:
        print(f"NOTE {n}")
    verdict = "FAIL" if rep.errors else "PASS"
    print(f"{verdict}: {len(rep.errors)} errors, {len(rep.warnings)} warnings, {len(rep.notes)} notes")
    sys.exit(1 if rep.errors else 0)


if __name__ == "__main__":
    main()
