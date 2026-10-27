"""Shared helpers for the find-jobs scripts: paths, the daily run log, HTTP, text, locations,
posting sections and resume text extraction.

Every script imports this module. It uses only the standard library plus `requests` and
`beautifulsoup4` (imported lazily so `validate_inputs.py` still runs without them).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

SKILL_DIR = Path(__file__).resolve().parent.parent
LOGS_DIR = SKILL_DIR / "logs"
INPUTS_DIR = SKILL_DIR / "inputs"   # the files the user fills in
CANDIDATE_PATH = INPUTS_DIR / "candidate.md"
RESUME_PATH = INPUTS_DIR / "candidate-resume.pdf"
SYSTEM_INSTRUCTIONS = INPUTS_DIR / "system-instructions.md"

PLACEHOLDER_MARKER = "you@example.com"  # the template resume's sample email; no real resume has it

# Defaults the agent can override from system-instructions.md (Custom Instructions).
DEFAULT_MAX_AGE_DAYS = 30      # internship postings stay open for weeks; 30 days catches the backlog on a first run
DEFAULT_MAX_POSTINGS = 40      # each posting may need one agent web fetch; 40 keeps a daily run to roughly 15 minutes
TABLE_ROW_CAP = 20             # fixed by the skill spec: the table shows at most 20 rows
HISTORY_DAYS = 60              # previous run logs older than this are ignored for "already seen" checks
# Job sites that need a signed-in browser, so scripts cannot read them.
LOGIN_WALLED = ("linkedin.com", "indeed.com", "joinhandshake.com", "glassdoor.com", "wellfound.com", "ziprecruiter.com")


def setup_stdout() -> None:
    """Force UTF-8 output so emoji and accented names print on Windows consoles."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def now_iso() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def run_date() -> dt.date:
    """The run's date. FIND_JOBS_RUN_DATE=YYYY-MM-DD overrides it (used by tests)."""
    override = os.environ.get("FIND_JOBS_RUN_DATE")
    if override:
        return dt.date.fromisoformat(override)
    return dt.date.today()


def log_filename(day: dt.date) -> str:
    return f"find-jobs-skill-run-{day.month:02d}-{day.day:02d}-{day.year}.json"


def log_path(day: dt.date | None = None) -> Path:
    return LOGS_DIR / log_filename(day or run_date())


def work_dir(day: dt.date | None = None) -> Path:
    """Scratch folder for posting text the agent saves, inside the skill folder so sandboxed agents can write it.

    It is gitignored, kept out of logs/ (which holds only the JSON), and deleted by report.py table.
    """
    day = day or run_date()
    path = SKILL_DIR / ".work" / day.isoformat() / "postings"
    path.mkdir(parents=True, exist_ok=True)
    return path


# ---------------------------------------------------------------------------
# Run log: one JSON file per day holds every script's output and every agent decision.
# ---------------------------------------------------------------------------

def new_log(day: dt.date) -> dict:
    return {
        "skill": "find-jobs",
        "run_date": day.isoformat(),
        "log_file": log_filename(day),
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "inputs": {},
        "settings": {},
        "sources": [],
        "steps": [],
        "agent_notes": [],
        "jobs": {},
        "table": None,
        "summary": {},
    }


def load_log(day: dt.date | None = None, create: bool = True) -> dict:
    path = log_path(day)
    if path.exists():
        with path.open(encoding="utf-8") as fh:
            return json.load(fh)
    if not create:
        raise FileNotFoundError(f"No run log at {path}. Run validate_inputs.py first.")
    return new_log(day or run_date())


def save_log(log: dict) -> Path:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    path = LOGS_DIR / log["log_file"]
    log["updated_at"] = now_iso()
    tmp = path.with_suffix(".json.tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        json.dump(log, fh, indent=2, ensure_ascii=False)
    os.replace(tmp, path)
    return path


def add_step(log: dict, step: str, **data) -> None:
    """Append one script invocation or agent action to the chronological step list."""
    log["steps"].append({"time": now_iso(), "step": step, **data})


def set_status(job: dict, status: str, note: str = "") -> None:
    job["status"] = status
    job.setdefault("status_history", []).append([now_iso(), status, note])


def previous_logs(day: dt.date | None = None) -> list[dict]:
    """Logs from earlier days within HISTORY_DAYS, newest first."""
    day = day or run_date()
    out = []
    if not LOGS_DIR.exists():
        return out
    for path in LOGS_DIR.glob("find-jobs-skill-run-*.json"):
        m = re.match(r"find-jobs-skill-run-(\d{2})-(\d{2})-(\d{4})\.json$", path.name)
        if not m:
            continue
        logged = dt.date(int(m.group(3)), int(m.group(1)), int(m.group(2)))
        if logged >= day or (day - logged).days > HISTORY_DAYS:
            continue
        try:
            with path.open(encoding="utf-8") as fh:
                data = json.load(fh)
            data["_date"] = logged
            out.append(data)
        except (OSError, json.JSONDecodeError):
            continue
    out.sort(key=lambda d: d["_date"], reverse=True)
    return out


# ---------------------------------------------------------------------------
# URLs and job ids
# ---------------------------------------------------------------------------

TRACKING_PARAMS = re.compile(r"^(utm_.*|ref|source|src|gh_src|lever-source.*|trk|refId|trackingId|ss)$", re.I)


def clean_url(url: str) -> str:
    """Drop tracking parameters and fragments so the same posting gets the same id from every list."""
    url = url.strip()
    parts = urlparse(url)
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if not TRACKING_PARAMS.match(k)]
    path = parts.path.rstrip("/") or "/"
    return urlunparse((parts.scheme.lower(), parts.netloc.lower(), path, "", urlencode(query), ""))


def job_id(url: str) -> str:
    return hashlib.sha1(clean_url(url).encode("utf-8")).hexdigest()[:10]


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------

REQUEST_TIMEOUT = 20       # seconds; job boards answer in well under this, slower means blocked or down
PER_HOST_DELAY = 1.0       # seconds between requests to one host, to stay polite with public job APIs
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 find-jobs-skill"
)
_last_hit: dict[str, float] = {}


class FetchError(Exception):
    def __init__(self, kind: str, detail: str):
        super().__init__(f"{kind}: {detail}")
        self.kind = kind      # network_blocked | http_error | not_found | rate_limited | bad_content
        self.detail = detail


def http_get(url: str, *, method: str = "GET", json_body: dict | None = None, accept_json: bool = False) -> str:
    try:
        import requests
    except ImportError as exc:  # pragma: no cover
        raise FetchError("missing_dependency", "pip install requests") from exc
    host = urlparse(url).netloc
    wait = PER_HOST_DELAY - (time.time() - _last_hit.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    headers = {"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9"}
    if accept_json:
        headers["Accept"] = "application/json"
    try:
        resp = requests.request(method, url, headers=headers, json=json_body, timeout=REQUEST_TIMEOUT)
    except requests.exceptions.ProxyError as exc:
        raise FetchError("network_blocked", f"proxy refused {host}") from exc
    except requests.exceptions.SSLError as exc:
        raise FetchError("network_blocked", f"TLS failure for {host}") from exc
    except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as exc:
        raise FetchError("network_blocked", f"could not reach {host}") from exc
    finally:
        _last_hit[host] = time.time()
    if resp.status_code in (403, 407) and "proxy" in resp.text[:500].lower():
        raise FetchError("network_blocked", f"proxy refused {host}")
    if resp.status_code == 404:
        raise FetchError("not_found", f"404 for {url}")
    if resp.status_code == 429:
        raise FetchError("rate_limited", f"429 from {host}")
    if resp.status_code >= 400:
        raise FetchError("http_error", f"HTTP {resp.status_code} from {host}")
    resp.encoding = resp.encoding or "utf-8"
    return resp.text


# ---------------------------------------------------------------------------
# Text
# ---------------------------------------------------------------------------

def normalize_ws(text: str) -> str:
    text = text.replace(" ", " ").replace("’", "'").replace("‘", "'")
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
    for tag in soup.find_all(["p", "div", "section", "article", "ul", "ol", "tr", "table"]):
        tag.insert_before("\n")
        tag.insert_after("\n")
    for tag in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6", "strong", "b"]):
        if tag.name.startswith("h") or (tag.get_text(strip=True) and len(tag.get_text(strip=True)) < 80 and tag.parent and tag.parent.name in ("p", "div", "section")):
            tag.insert_before("\n")
            tag.insert_after("\n")
    text = soup.get_text()
    return normalize_ws(text)


def sentences(text: str) -> list[str]:
    """Split into lines, then sentences, keeping bullets intact."""
    out = []
    for line in text.split("\n"):
        line = line.strip(" -*•·▪\t")
        if not line:
            continue
        parts = re.split(r"(?<=[.!?])\s+(?=[A-Z(])", line)
        out.extend(p.strip() for p in parts if p.strip())
    return out


# ---------------------------------------------------------------------------
# Locations: kept as the posting writes them. The agent judges anything unusual.
# ---------------------------------------------------------------------------

US_NAMES = {"us", "u.s", "u.s.", "usa", "u.s.a", "u.s.a.", "united states", "united states of america", "america"}


def is_us(name: str) -> bool:
    return name.strip().lower() in US_NAMES


def is_remote(text: str) -> bool:
    return bool(re.search(r"\b(remote|anywhere|work from home|wfh|distributed)\b", text, re.I))


def split_location_field(raw: str) -> list[str]:
    """One location cell can hold several places: 'SF; NYC', 'Austin, TX or Remote', 'Toronto | Waterloo'."""
    raw = re.sub(r"<[^>]+>", "\n", raw or "")
    parts = re.split(r"\n|;|\s\|\s|\s+or\s+|\s/\s", raw)
    return [p.strip(" ,") for p in parts if p and p.strip(" ,")]


def format_single_location(raw: str) -> str:
    """One place for the table: work-mode prefixes dropped, remote -> 'Remote', the US written as 'USA'."""
    s = re.sub(r"^\s*(hybrid|on-?site|in-?office|in person)\s*[-:(]?\s*", "", raw.strip(), flags=re.I).strip(" )")
    if not s:
        return ""
    if is_remote(s):
        return "Remote"
    return ", ".join("USA" if is_us(p) else p.strip() for p in s.split(",") if p.strip())


def format_locations(raw_locations: list[str]) -> str:
    """Table rule: none -> N/A, several -> Multiple Locations, remote -> Remote, else one formatted place."""
    pieces: list[str] = []
    for raw in raw_locations or []:
        count = re.match(r"^\s*(\d+)\s+locations?\s*$", raw or "", re.I)
        if count and int(count.group(1)) > 1:
            return "Multiple Locations"
        for part in split_location_field(raw):
            formatted = format_single_location(part)
            if formatted and formatted not in pieces:
                pieces.append(formatted)
    if not pieces:
        return "N/A"
    if len(pieces) > 1:
        return "Multiple Locations"
    return pieces[0]


# ---------------------------------------------------------------------------
# Qualification sections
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
# Equal-opportunity boilerplate: never a qualification, and never an eligibility rule.
EEO_NOISE = re.compile(
    r"equal (employment )?opportunity|regardless of|without regard|discriminat|protected (veteran|class|characteristic|status)|"
    r"\beeo\b|affirmative action|encourage[ds]? (\w+ )*to apply|all qualified applicants|self-identif\w+ (survey|form)|voluntary|e-verify",
    re.I,
)


def _heading_kind(line: str) -> str | None:
    """Short lines that look like section headings (markdown #, bold, trailing colon, or just short)."""
    stripped = line.strip().strip("#*_ ").rstrip(":").strip()
    if not stripped or len(stripped) > 70 or BULLET.match(line):
        return None
    if len(stripped.split()) > 9:
        return None
    looks_heading = line.lstrip().startswith("#") or line.strip().endswith(":") or line.strip().startswith("**") or stripped.istitle() or stripped.isupper() or len(stripped.split()) <= 5
    if not looks_heading:
        return None
    for kind, pattern in HEADING_KINDS:
        if re.search(pattern, stripped, re.I):
            return kind
    return None


def split_sections(text: str) -> dict:
    """Group posting lines into required / preferred / other qualification lists.

    Returns {"required": [...], "preferred": [...], "fallback": bool}. When no qualification
    heading exists, requirement-like lines from the whole posting become "required" and
    fallback is True so the log shows the score rests on a weaker parse.
    """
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

    # Fallback: requirement-like lines anywhere outside benefits/EEO/about sections.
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
    """Split long paragraph lines into sentences so each qualification is scored on its own."""
    out = []
    for line in lines:
        if len(line) > 220:
            out.extend(s.strip() for s in re.split(r"(?<=[.;])\s+", line) if len(s.strip()) > 8)
        else:
            out.append(line)
    unique: dict[str, str] = {}
    for item in out:
        unique.setdefault(item.lower(), item)
    return list(unique.values())


# ---------------------------------------------------------------------------
# Resume
# ---------------------------------------------------------------------------

def extract_resume_text(path: Path) -> tuple[str, str]:
    """(text, method). pdfplumber keeps word spacing best; pypdf layout mode is the light default."""
    try:
        import pdfplumber  # optional

        with pdfplumber.open(str(path)) as pdf:
            text = "\n".join((page.extract_text() or "") for page in pdf.pages)
        if len(text.strip()) > 50:
            return normalize_ws(text), "pdfplumber"
    except Exception:
        pass
    try:
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        pages = []
        for page in reader.pages:
            try:
                pages.append(page.extract_text(extraction_mode="layout") or "")
            except TypeError:  # pypdf < 3.17 has no layout mode
                pages.append(page.extract_text() or "")
        text = "\n".join(pages)
        if len(text.strip()) > 50:
            return normalize_ws(text), "pypdf"
    except Exception:
        pass
    if shutil.which("pdftotext"):
        try:
            out = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, timeout=60)
            if len(out.stdout.strip()) > 50:
                return normalize_ws(out.stdout), "pdftotext"
        except Exception:
            pass
    return "", "none"


def resume_chunks(text: str) -> list[str]:
    """Resume lines as matchable chunks, with wrapped bullet lines merged back together."""
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    merged: list[str] = []
    for line in lines:
        starts_bullet = bool(re.match(r"^[-*•·▪●]", line))
        if merged and not starts_bullet and line[:1].islower() and not merged[-1].endswith((".", ":")):
            merged[-1] = merged[-1] + " " + line
        else:
            merged.append(line)
    chunks = []
    for line in merged:
        clean = re.sub(r"^[-*•·▪●]\s*", "", line)
        clean = re.sub(r"\s{2,}", " ", clean)
        if len(clean.split()) >= 3:
            chunks.append(clean)
    return chunks
