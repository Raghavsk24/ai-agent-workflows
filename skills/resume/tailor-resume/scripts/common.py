"""Shared helpers for the tailor-resume scripts: paths, the application table, web fetches,
posting sections, keyword splitting, resume text and semantic similarity.

The posting-section and keyword-splitting code is copied from the find-jobs skill so both skills
build keyword arrays the same way, and each skill stays self-contained when zipped on its own.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
INPUTS_DIR = SKILL_DIR / "inputs"
RESUME_PATH = INPUTS_DIR / "resume.pdf"
TABLE_PATH = INPUTS_DIR / "application-table.md"
SYSTEM_PROMPT_PATH = INPUTS_DIR / "system-prompt.md"
OUTPUTS_DIR = SKILL_DIR / "outputs"
WORK_DIR = SKILL_DIR / ".work"

PLACEHOLDER_MARKER = "you@example.com"  # the template resume's sample email; no real resume has it
MAX_KEYWORDS = 100        # cap on the keyword array per posting, fixed by the skill spec
SKILL_MAX_WORDS = 4       # list pieces longer than this are sentences, not keywords


def setup_stdout() -> None:
    """Force UTF-8 output so accented names print on Windows consoles."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def read_json(path: Path):
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------------------
# Application table
# ---------------------------------------------------------------------------

def row_id(url: str) -> str:
    return hashlib.sha1(url.strip().encode("utf-8")).hexdigest()[:10]


def read_table(path: Path = TABLE_PATH) -> tuple[list[dict], list[str]]:
    """(rows, problems). Rows are | Company | Role | Age | URL |; the header and divider rows are skipped."""
    rows, problems = [], []
    if not path.exists():
        return rows, [f"{path.name} is missing"]
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", c) for c in cells if c) or cells[0].lower() == "company":
            continue
        if not any(cells):
            continue
        if len(cells) != 4:
            problems.append(f"line {n}: expected 4 cells (Company | Role | Age | URL), found {len(cells)}")
            continue
        company, role, age, url = cells
        m = re.search(r"\((https?://[^)\s]+)\)", url) or re.search(r"https?://\S+", url)  # [Apply](url) or a bare url
        if not m:
            problems.append(f"line {n}: no URL in the fourth cell ({url or 'empty'})")
            continue
        url = m.group(1) if m.groups() else m.group(0)
        rows.append({"id": row_id(url), "company": company, "role": role, "age": age, "url": url})
    return rows, problems


def row_dir(row: dict) -> Path:
    path = WORK_DIR / row["id"]
    path.mkdir(parents=True, exist_ok=True)
    return path


def safe_name(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").lower() or "untitled"


def output_path(row: dict) -> Path:
    return OUTPUTS_DIR / f"{safe_name(row['company'])}-{safe_name(row['role'])}.pdf"


# ---------------------------------------------------------------------------
# Web
# ---------------------------------------------------------------------------

REQUEST_TIMEOUT = 20  # seconds; job boards answer well under this, slower means blocked or down
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def normalize_ws(text: str) -> str:
    text = text.replace("\xa0", " ").replace("’", "'").replace("‘", "'")
    text = text.replace("“", '"').replace("”", '"').replace("–", "-").replace("—", " - ")
    text = re.sub(r"[ \t\f\v]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def html_to_text(html: str) -> str:
    """Readable text from HTML: list items become bullet lines, blocks become new lines."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg", "iframe", "form", "button"]):
        tag.decompose()
    for li in soup.find_all("li"):
        li.insert_before("\n- ")
    for br in soup.find_all("br"):
        br.replace_with("\n")
    for tag in soup.find_all(["p", "div", "section", "article", "ul", "ol", "tr", "table", "h1", "h2", "h3", "h4", "h5", "h6"]):
        tag.insert_before("\n")
        tag.insert_after("\n")
    return normalize_ws(soup.get_text())


def _get(url: str, accept_json: bool = False) -> str:
    import requests

    headers = {"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9"}
    if accept_json:
        headers["Accept"] = "application/json"
    resp = requests.get(url, headers=headers, timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()
    return resp.text


def fetch_posting(url: str) -> str:
    """Posting text from the job board's public API (Greenhouse, Lever, Ashby, Workday, as in find-jobs),
    else the page's JSON-LD JobPosting description, else the page text. Raises on failure."""
    from html import unescape
    from urllib.parse import urlparse

    parts = urlparse(url)
    host = parts.netloc.lower()
    path = [s for s in parts.path.split("/") if s]
    def greenhouse(board: str, jid: str) -> str:
        job = json.loads(_get(f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{jid}", True))
        return html_to_text(unescape(job.get("content", "")))

    if "greenhouse.io" in host and "jobs" in path:
        return greenhouse(path[0], path[path.index("jobs") + 1])
    gh = re.search(r"[?&]gh_jid=(\d+)", url)
    if gh:  # a company site embedding a Greenhouse job; the board name is usually the domain name
        try:
            return greenhouse(host.removeprefix("www.").split(".")[0], gh.group(1))
        except Exception:
            pass
    if host.endswith("lever.co") and len(path) >= 2:
        api = "api.eu.lever.co" if ".eu." in host else "api.lever.co"
        job = json.loads(_get(f"https://{api}/v0/postings/{path[0]}/{path[1]}", True))
        texts = [job.get("descriptionPlain", "")]
        for block in job.get("lists", []):
            texts += [block.get("text", ""), html_to_text(block.get("content", ""))]
        return normalize_ws("\n".join(texts + [job.get("additionalPlain", "")]))
    if host == "jobs.ashbyhq.com" and len(path) >= 2:
        for job in json.loads(_get(f"https://api.ashbyhq.com/posting-api/job-board/{path[0]}", True)).get("jobs", []):
            if path[1] in job.get("jobUrl", "") or job.get("id") == path[1]:
                return job.get("descriptionPlain") or html_to_text(job.get("descriptionHtml", ""))
    if "myworkdayjobs.com" in host:
        segs = [s for s in path if not re.fullmatch(r"[a-z]{2}-[A-Z]{2}", s)]  # drop locale segments like en-US
        site = segs[0] if segs else ""
        ext = parts.path.split(f"/{site}", 1)[-1]
        info = json.loads(_get(f"https://{host}/wday/cxs/{host.split('.')[0]}/{site}{ext}", True)).get("jobPostingInfo", {})
        return html_to_text(unescape(info.get("jobDescription", "")))
    page = _get(url)
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', page, re.S | re.I):
        try:
            data = json.loads(block.strip())
        except json.JSONDecodeError:
            continue
        for item in data if isinstance(data, list) else data.get("@graph", [data]):
            if isinstance(item, dict) and item.get("@type") == "JobPosting" and item.get("description"):
                desc = unescape(item["description"])
                if re.search(r"&lt;\w", desc):  # some boards escape the HTML twice
                    desc = unescape(desc)
                return html_to_text(desc)
    return html_to_text(page)


# ---------------------------------------------------------------------------
# Posting sections (copied from find-jobs common.py)
# ---------------------------------------------------------------------------

HEADING_KINDS = [
    ("preferred", r"(preferred|nice[- ]to[- ]have|bonus|pluses|plus if|desired|desirable|additional qualifications|ideal(ly)?|extra credit|it would be great|we'?d love|stand out|even better)"),
    ("required", r"(minimum|basic|required|requirements|qualifications|what you('ll)? (need|bring)|what we('re)? looking for|who you are|you (have|bring|are|might be)|must[- ]haves?|skills|about you|your background|ideal candidate|we('re)? looking for|eligibility|what you need)"),
    ("responsibilities", r"(responsibilities|what you('ll)? do|the role|your role|day[- ]to[- ]day|you will|job description|duties|what you('ll)? work on|projects)"),
    ("benefits", r"(benefits|perks|compensation|salary|pay range|pay transparency|what we offer|why join|job information)"),
    ("eeo", r"(equal (employment )?opportunity|eeo|diversity|accommodation|privacy|disclaimer)"),
    ("about", r"(about (us|the company|the team|[A-Z])|who we are|our mission|company overview|the team)"),
]
INLINE_PREFERRED = re.compile(r"\b(preferred|nice to have|is a plus|are a plus|a plus|bonus|desired|desirable|ideally)\b", re.I)
REQUIREMENT_CUES = re.compile(
    r"\b(experience (with|in|using)|knowledge of|proficien\w+|familiar\w*|degree|pursuing|enrolled|skills? (in|with)|ability to|understanding of|background in|coursework|must|required|strong|expertise|comfortable)\b",
    re.I,
)
BULLET = re.compile(r"^\s*([-*•·▪●‣⁃]|\d+[.)])\s+")
EEO_NOISE = re.compile(
    r"equal (employment )?opportunity|regardless of|without regard|discriminat|protected (veteran|class|characteristic|status)|"
    r"\beeo\b|affirmative action|encourage[ds]? (\w+ )*to apply|all qualified applicants|self-identif\w+ (survey|form)|voluntary|e-verify",
    re.I,
)


def _heading_kind(line: str) -> str | None:
    stripped = line.strip().strip("#*_ ").rstrip(":").strip()
    if not stripped or len(stripped) > 70 or BULLET.match(line) or len(stripped.split()) > 9:
        return None
    looks_heading = line.lstrip().startswith("#") or line.strip().endswith(":") or line.strip().startswith("**") or stripped.istitle() or stripped.isupper() or len(stripped.split()) <= 5
    if not looks_heading:
        return None
    for kind, pattern in HEADING_KINDS:
        if re.search(pattern, stripped, re.I):
            return kind
    return None


def split_sections(text: str) -> dict:
    """{"required": [...], "preferred": [...], "fallback": bool}; fallback means no qualification heading was found."""
    required: list[str] = []
    preferred: list[str] = []
    current = None
    seen_heading = False
    for raw_line in text.split("\n"):
        if not raw_line.strip():
            continue
        kind = _heading_kind(raw_line)
        if kind:
            current = kind
            seen_heading = seen_heading or kind in ("required", "preferred")
            head, _, rest = raw_line.partition(":")
            if not (rest.strip() and _heading_kind(head) == kind):
                continue
            raw_line = rest  # "Skills: React, CSS" is a heading with its first line on the same line
        line = BULLET.sub("", raw_line).strip()
        if len(line) < 4 or EEO_NOISE.search(line):
            continue
        if current == "required":
            (preferred if INLINE_PREFERRED.search(line) else required).append(line)
        elif current == "preferred":
            preferred.append(line)
    if seen_heading and (required or preferred):
        return {"required": _explode(required), "preferred": _explode(preferred), "fallback": False}

    required, preferred = [], []
    current = None
    for raw_line in text.split("\n"):
        kind = _heading_kind(raw_line)
        if kind:
            current = kind
            continue
        if current in ("benefits", "eeo", "about"):
            continue
        line = BULLET.sub("", raw_line).strip()
        if len(line) < 8 or EEO_NOISE.search(line) or not (BULLET.match(raw_line) or REQUIREMENT_CUES.search(line)):
            continue
        if not REQUIREMENT_CUES.search(line) and current != "responsibilities":
            continue
        (preferred if INLINE_PREFERRED.search(line) else required).append(line)
    return {"required": _explode(required), "preferred": _explode(preferred), "fallback": True}


def _explode(lines: list[str]) -> list[str]:
    out = []
    for line in lines:
        if len(line) > 220:
            out.extend(s.strip() for s in re.split(r"(?<=[.;])\s+", line) if len(s.strip()) > 8)
        else:
            out.append(line)
    return list(dict.fromkeys(out))


# ---------------------------------------------------------------------------
# Keyword splitting (copied from find-jobs score_match.py)
# ---------------------------------------------------------------------------

LEAD_IN = re.compile(
    r"^(?:(?:technical |required |preferred )?(?:skills|tools|technologies|languages|tech stack)\s*:|"
    r"(?:(?:hands-on|strong|solid|working|basic|some|prior|demonstrated)\s+)?"
    r"(?:experience|familiarity|proficiency|knowledge|expertise|understanding|skills?|background|exposure|fluency|comfort)"
    r"\s+(?:with|in|of|using|to)|(?:proficient|familiar|fluent|comfortable)\s+(?:with|in))\s+", re.I)
TRAILER = re.compile(r"\s*,?\s*(?:(?:is|are)\s+)?(?:a\s+(?:big\s+)?plus|preferred|required|desired|a bonus|nice to have)\s*\.?$", re.I)
LIST_SPLIT = re.compile(r"\s*(?:,|;|(?<!\b\w)/|/(?!\w\b)|\(|\)|\bsuch as\b|\be\.g\.,?|\bincluding\b|\band\b|\bor\b|&)\s*", re.I)
LIST_INTRO = re.compile(r"\b(following|skills?|languages?|tools?|technolog\w*|frameworks?|such as|including|experience|proficien\w*|knowledge)\b", re.I)
ELIGIBILITY_ONLY = re.compile(
    r"\b(years old|years of age|degree conferral|conferral date|graduat\w*\s+(date|between|in|by)|graduat\w*[^.]{0,40}20\d\d|remaining after|"
    r"authori[sz]ed to work|work authori[sz]ation|sponsor\w*|citizen\w*|permanent resident|reside|live in|itar|security clearance|"
    r"\bgpa\b|equal (employment )?opportunity|discriminat\w*|hours per week|relocat\w*|background check|drug (test|screen)|"
    r"commit to (a|the)|internship (start|end) date|available to start|(start|end) date|pursuing|enrolled|educational requirements|"
    r"(?:19|20)\d\d)\b", re.I)


def split_skills(bullet: str) -> list[str]:
    """Skills a line lists, or [] when it is a sentence rather than a list."""
    text = TRAILER.sub("", bullet.strip().rstrip("."))
    stripped = LEAD_IN.sub("", text)
    if stripped == text and ":" in text:
        head, tail = text.rsplit(":", 1)
        if LIST_INTRO.search(head.split(". ")[-1]):
            stripped = tail
    pieces = [p.strip(" .:-") for p in LIST_SPLIT.split(stripped)]
    pieces = [p for p in pieces if p and p.lower() not in ("etc", "other", "others", "similar")]
    if not pieces or any(len(p.split()) > SKILL_MAX_WORDS for p in pieces):
        return []
    if stripped == text and len(pieces) < 3:
        return []  # with no lead-in, two short pieces are usually a sentence
    return pieces


def word_pattern(keyword: str) -> re.Pattern:
    """Whole-word match; one- and two-letter keywords (C, R, Go) must match case too."""
    body = re.escape(keyword).replace(r"\ ", r"[\s-]?")
    return re.compile(r"(?<![\w+#])" + body + r"(?![\w+#])", 0 if len(keyword) <= 2 else re.I)


def count_in(keyword: str, text: str) -> int:
    return len(word_pattern(keyword).findall(text))


# ---------------------------------------------------------------------------
# Resume
# ---------------------------------------------------------------------------

def open_resume(path: Path = RESUME_PATH):
    import pymupdf

    return pymupdf.open(str(path))


def resume_text(path: Path = RESUME_PATH) -> str:
    with open_resume(path) as doc:
        return normalize_ws("\n".join(page.get_text() for page in doc))


def resume_list_keywords(text: str) -> list[str]:
    """Items from the resume's list lines: "Languages: Python, Java" and "Project | Python, pandas"."""
    out: list[str] = []
    for line in text.split("\n"):
        if "," not in line:
            continue
        tail = re.split(r"[:|]", line, maxsplit=1)[-1]
        for piece in re.split(r"\s*[,;|•·]\s*", tail):
            piece = piece.strip(" .")
            if piece and len(piece.split()) <= SKILL_MAX_WORDS and piece not in out:
                out.append(piece)
    return out


# ---------------------------------------------------------------------------
# Semantic similarity (wordllama, as in find-jobs)
# ---------------------------------------------------------------------------

class Similarity:
    """Cosine similarity of static wordllama embeddings; the model ships inside the wheel, so it runs offline."""

    def __init__(self):
        import wordllama
        from wordllama import WordLlama

        # wordllama 0.4 looks for its bundled tokenizer under tokenizer/ but ships it under tokenizers/.
        try:
            bundled = Path(wordllama.__file__).parent / "tokenizers" / "l2_supercat_tokenizer_config.json"
            target = WordLlama.get_file_path("tokenizer", None) / bundled.name
            if bundled.exists() and not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(bundled, target)
            self.model = WordLlama.load(disable_download=True)
        except Exception:
            self.model = WordLlama.load()

    def matrix(self, rows: list[str], cols: list[str]):
        """Cosine similarity of every row keyword to every column keyword."""
        a = self.model.embed(rows, norm=True)
        b = self.model.embed(cols, norm=True)
        return a @ b.T
