"""Shared helpers for the tailor-resume scripts: paths, the application table, web fetches,
posting sections, keyword splitting, resume text and semantic similarity.

The posting-section and keyword-splitting code is copied from find_jobs so both steps build keyword
arrays the same way.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # scripts/, for workspace.py
import workspace

SKILL_DIR = workspace.ROOT
WORK_DIR = workspace.WORKING / "tailor-resume"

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

def assigned_rows() -> list[dict]:
    """Table rows that have a base resume, which workspace.py assign gives every row."""
    rows, problems = workspace.read_table()
    for p in problems:
        print(f"Table problem: {p}")
    rows = [r for r in rows if r["folder"]]
    if not rows:
        raise SystemExit("No assigned rows in working/application-table.md. Run scripts/workspace.py assign first.")
    return rows


def row_dir(row: dict) -> Path:
    path = WORK_DIR / row["id"]
    path.mkdir(parents=True, exist_ok=True)
    return path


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
    ("benefits", r"(benefits|perks|compensation|salary|pay range|pay transparency|what we offer|why join|job information|total rewards|starting rate|regulatory information|additional information|leadership expectations|travel (benefits|privileges))"),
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
    r"(?:(?:hands-on|strong|solid|working|basic|some|prior|demonstrated|foundational|fundamental|general|practical|proven)\s+)?"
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


# Pieces of a requirement line that are not skills: sentence fragments and soft skills.
FRAGMENT_START = re.compile(
    r"^(?:a|an|the|our|your|their|with|or|and|to|of|in|on|at|by|for|from|as|that|which|who|be|is|are|have|has|can|will|at least|"
    r"ability|willingness|interest|desire|eagerness|ready|able|comparable|similar|equivalent|related|other|any|all|some|one|more|"
    r"new|prior|previous|relevant|basic|general)\b", re.I)
SOFT_SKILL = re.compile(
    r"\b(communicat\w*|collaborat\w*|curio\w*|attention to detail|reliab\w*|adaptab\w*|critical thinking|problem[- ]solving|"
    r"leadership|teamwork|team player|self[- ]motivat\w*|motivat\w*|passion\w*|willing\w*|eager\w*|initiative|organi[sz]\w*|"
    r"multitask\w*|time management|interpersonal|analytical|ownership|mindset|feedback|ambiguity|tenacity|rigor|"
    r"fast[- ]paced|detail[- ]oriented|positive attitude|work ethic|professional\w*|independent\w*|written|verbal|oral|listening)\b", re.I)
NOT_A_SKILL = re.compile(r"\b(you|we|our|your|us|they|it|its|please|must|should|would|may|ask|hour|hours)\b|[$%@]|\d{3}|^\d", re.I)
VERB_START = re.compile(
    r"^(?:develop|seek|follow|create|work|build|writ|learn|ensure|manag|support|provid|help|tak|mak|us|gain|grow|driv|deliver|tackle|"
    r"demonstrat|troubleshoot|solv|identif|apply|understand|collaborat|communicat|comfort|experience)(?:e|es|ed|ing|s)?\b", re.I)
NOT_A_SKILL_WORDS = {"etc", "other", "others", "similar", "education", "experience", "college", "international", "seniors", "juniors",
                     "junior", "senior", "graduate", "undergraduate", "student", "students", "intern", "interns", "internship",
                     "additional", "information", "qualifications", "requirements"}


def _skill_piece(piece: str) -> bool:
    words = piece.split()
    if not words or len(words) > SKILL_MAX_WORDS or not re.search(r"[A-Za-z]", piece):
        return False
    if (FRAGMENT_START.match(piece) or VERB_START.match(piece) or SOFT_SKILL.search(piece) or NOT_A_SKILL.search(piece)
            or piece.lower() in NOT_A_SKILL_WORDS):
        return False
    return len(words) > 1 or bool(re.search(r"[A-Z0-9+#./-]", piece))   # a lone lowercase word is a verb or a noun, not a named skill


def split_skills(bullet: str) -> list[str]:
    """The skills a line names: its listed items, or the ones after a lead-in such as "Experience with" or "such as".

    Pieces that are sentence fragments or soft skills are dropped one by one, so a long clause no longer costs the line
    its skills.
    """
    text = TRAILER.sub("", bullet.strip().rstrip("."))
    stripped = LEAD_IN.sub("", text)
    named = re.fullmatch(r"(\S[^,;]{0,30}?)\s+(?:experience|proficiency|skills?|knowledge|expertise)", stripped, re.I)
    if named:   # "SQL Experience", "Tableau experience"
        stripped = named.group(1)
    if stripped == text and ":" in text:
        head, tail = text.rsplit(":", 1)
        if LIST_INTRO.search(head.split(". ")[-1]):
            stripped = tail
    pieces = [p for p in (p.strip(" .:-") for p in LIST_SPLIT.split(stripped)) if p]
    if stripped == text and (len(pieces) < 3 or any(len(p.split()) > SKILL_MAX_WORDS for p in pieces)):
        return []  # with no lead-in, only a short list counts: anything else is a sentence
    return [p for p in pieces if _skill_piece(p)]


def word_pattern(keyword: str) -> re.Pattern:
    """Whole-word match; one- and two-letter keywords (C, R, Go) must match case too."""
    body = re.escape(keyword).replace(r"\ ", r"[\s-]?")
    return re.compile(r"(?<![\w+#])" + body + r"(?![\w+#])", 0 if len(keyword) <= 2 else re.I)


def count_in(keyword: str, text: str) -> int:
    return len(word_pattern(keyword).findall(text))


# ---------------------------------------------------------------------------
# Resume
# ---------------------------------------------------------------------------

def open_resume(path: Path):
    import pymupdf

    return pymupdf.open(str(path))


def resume_text(path: Path) -> str:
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
