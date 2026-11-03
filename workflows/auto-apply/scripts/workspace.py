"""Paths, settings and the housekeeping of the auto-apply workflow. The step scripts import this module.

Run every command from the folder that holds WORKFLOW.md:

    python scripts/workspace.py preflight          Inputs, repository state and dependencies as JSON. Changes nothing.
    python scripts/workspace.py setup              Create the repository, or restore what is missing from it.
    python scripts/workspace.py install            Download the Python dependencies into .venv.
    python scripts/workspace.py start              Pin the run date, archive earlier days, clear old working files.
    python scripts/workspace.py check              Candidate profile, settings and resumes as JSON.
    python scripts/workspace.py assign [--base B]  Give each table row a base resume and a tailored folder.
    python scripts/workspace.py status             Where today's applications stand.
    python scripts/workspace.py track --rows 1,3   Add those table rows to application-tracker.md.
    python scripts/workspace.py track --folder F   Add the job in tailored folder F, even after the table is gone.
    python scripts/workspace.py compile <file.tex> Rebuild a resume's PDF from its TEX.
    python scripts/workspace.py finish             Delete this run's working files.

Only the standard library is used here, so preflight and setup run before the dependencies are installed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[1]   # the folder holding WORKFLOW.md
# Kept in a `workflow/` folder of a repository that already holds master/ and base/, the workflow works on that repository.
ROOT = WORKFLOW.parent if (WORKFLOW.parent / "master").is_dir() and (WORKFLOW.parent / "base").is_dir() else WORKFLOW
INPUTS = WORKFLOW / "inputs"
CANDIDATE = INPUTS / "candidate.md"
SETTINGS = INPUTS / "settings.md"
SYSTEM_INSTRUCTIONS = INPUTS / "system-instructions.md"
TEMPLATES = WORKFLOW / "templates"
MASTER = ROOT / "master"
BASE = ROOT / "base"
TAILORED = ROOT / "tailored"
ARCHIVE = ROOT / "archive"
WORKING = WORKFLOW / "working"
LOGS = ROOT / "logs"                 # run logs and per-job records; gitignored, and the only place the workflow keeps them
APPLICATIONS = LOGS / "applications"
TRACKER = ROOT / "application-tracker.md"
TABLE = WORKING / "application-table.md"
RUN_FILE = WORKING / "run.json"

REPO_FOLDERS = ("master", "base", "tailored", "archive", "logs")
WORKFLOW_ITEMS = ("WORKFLOW.md", "INSTRUCTIONS.md", "requirements.txt", "inputs", "references", "scripts", "templates")
PLACEHOLDER_MARKERS = ("you@example.com", "lorem ipsum", "jake@su.edu")   # sample emails and filler text; jake@su.edu is the stock Jake's Resume
REQUIRED_MODULES = ("bs4", "pdfplumber", "pymupdf", "pypdf", "requests", "wordllama")   # what requirements.txt provides
MIN_PAGE_FILL = 0.85   # a one-page master resume must reach this far down its page (a full page measures 0.94); longer ones are not checked
OPTIONAL_YES_NO = ("placeholder-mode", "link-fallback", "auto-check-boxes")   # blank means no
TRACKER_HEADER = "| Date Applied | Company | Role | Location | Base Resume | Resume Folder | Application Link |"
TABLE_HEADER = "| Company | Role | Location | Age | Application Link | Base Resume | Folder |"
ILLEGAL_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')   # every character Windows, macOS or Linux forbids in a name
RESERVED_NAMES = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
MAX_NAME = 80        # two 80-character parts keep repo/archive/date/folder/file under Windows' 260-character path limit
LATEX_TIMEOUT = 180  # seconds; a first MiKTeX run may install packages, a normal compile takes under 5
INSTALL_LATEX = "Install LaTeX so pdflatex is on your PATH: MiKTeX (Windows), MacTeX (Mac) or TeX Live (Linux)."


def workflow_in(root: Path) -> Path:
    """Where the workflow's own files are: <root>/workflow when the repository keeps them in a subfolder, else <root>."""
    return root / "workflow" if (root / "workflow" / "WORKFLOW.md").exists() else root


def setup_stdout() -> None:
    """Force UTF-8 output so accented names print on Windows consoles."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


# ---------------------------------------------------------------------------
# Dates
# ---------------------------------------------------------------------------

def today() -> dt.date:
    """AUTO_APPLY_TODAY=YYYY-MM-DD overrides the date (used by tests)."""
    override = os.environ.get("AUTO_APPLY_TODAY")
    return dt.date.fromisoformat(override) if override else dt.date.today()


def recorded_run() -> dt.date | None:
    """The date `start` pinned for the latest run, or None."""
    try:
        return dt.date.fromisoformat(json.loads(RUN_FILE.read_text(encoding="utf-8"))["date"])
    except (OSError, ValueError, KeyError):
        return None


def run_date() -> dt.date:
    """The day the run started, so a run that crosses midnight stays on one date."""
    return recorded_run() or today()


def folder_date(day: dt.date) -> str:
    return f"{day.month:02d}-{day.day:02d}-{day.year}"


def created_day(path: Path) -> dt.date:
    """The day a file was created. Linux keeps no creation time, so its modified time stands in."""
    st = path.stat()
    stamp = getattr(st, "st_birthtime", None)
    if stamp is None:
        stamp = st.st_ctime if os.name == "nt" else st.st_mtime
    return dt.date.fromtimestamp(stamp)


# ---------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------

def read_fields(path: Path) -> dict[str, str]:
    """`field = value` lines, with HTML comments removed."""
    if not path.exists():
        return {}
    text = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8"), flags=re.S)
    fields = {}
    for line in text.splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, _, value = line.partition("=")
            fields[key.strip()] = value.strip()
    return fields


def setting(name: str) -> str | None:
    """A setting's value, or None while it is blank or still lists its options (`yes | no`)."""
    value = read_fields(SETTINGS).get(name, "")
    return value if value and "|" not in value else None


def base_rules() -> list[tuple[str, list[str]]]:
    """(base resume, role title terms) for each row of the base resume table in settings.md. A term of * covers every role."""
    if not SETTINGS.exists():
        return []
    rules = []
    for line in re.sub(r"<!--.*?-->", "", SETTINGS.read_text(encoding="utf-8"), flags=re.S).splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2 or cells[0].lower() == "base resume" or set(cells[0]) <= set(":- "):
            continue
        rules.append((cells[0], [t.strip().lower() for t in cells[1].split(";") if t.strip()]))
    return rules


def route_base(role: str) -> str | None:
    """The base resume the settings.md table picks for `role`: the first row with a term in the title as a whole word."""
    title = role.lower()
    for resume, terms in base_rules():
        if any(t == "*" or re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", title) for t in terms):
            return resume
    return None


def base_rule_problems(names: list[str]) -> list[str]:
    return [f'settings.md: the base resume table names "{resume}", but base/ has no resume with that name. Base resumes: {", ".join(names) or "none"}.'
            for resume, _ in base_rules() if resume not in names]


def base_names(root: Path = ROOT) -> list[str]:
    """Each base resume's name: the file name, shared by its .tex and .pdf, without the extension."""
    folder = root / "base"
    return sorted({p.stem for p in (*folder.glob("*.tex"), *folder.glob("*.pdf"))})


def settings_problems() -> list[str]:
    problems = []
    for name in ("browser-access", "let-agent-apply"):
        value = setting(name)
        if value is None:
            problems.append(f"settings.md: set {name} to yes or no.")
        elif value not in ("yes", "no"):
            problems.append(f'settings.md: {name} is "{value}". Use yes or no.')
    for name in OPTIONAL_YES_NO:
        value = setting(name)
        if value is not None and value not in ("yes", "no"):
            problems.append(f'settings.md: {name} is "{value}". Use yes or no, or leave it blank for no.')
    for resume, terms in base_rules():
        if not terms:
            problems.append(f'settings.md: the base resume table row for "{resume}" has no role title terms. Write a term, or * for every other role.')
    link, access = setting("spreadsheet-tracker"), setting("spreadsheet-tracker-access")
    if link and not link.startswith(("http://", "https://")):
        problems.append(f'settings.md: spreadsheet-tracker is "{link}". Use a full link starting with https://.')
    if access and access not in ("read", "write"):
        problems.append(f'settings.md: spreadsheet-tracker-access is "{access}". Use read or write.')
    if link and not access:
        problems.append("settings.md: spreadsheet-tracker is set, so set spreadsheet-tracker-access to read or write.")
    return problems


def candidate_report() -> dict:
    """validate() from fill_application, which holds every candidate.md field."""
    sys.path.insert(0, str(WORKFLOW / "scripts" / "fill_application"))
    import validate_inputs

    return validate_inputs.validate(CANDIDATE)


# ---------------------------------------------------------------------------
# Names
# ---------------------------------------------------------------------------

def safe_name(text: str, limit: int = MAX_NAME) -> str:
    """`text` as a file or folder name that is legal on Windows, macOS and Linux."""
    name = re.sub(r"\s+", "_", ILLEGAL_NAME.sub(" ", text).strip())
    name = re.sub(r"_+", "_", name.replace("_-_", "_"))
    name = name[:limit].strip("._- ")
    if name.split(".")[0].upper() in RESERVED_NAMES:
        name += "_"
    return name or "untitled"


def resume_stem(role: str) -> str:
    fields = read_fields(CANDIDATE)
    who = f"{fields.get('first-name', '')} {fields.get('last-name', '')} {role}"
    return safe_name(who, MAX_NAME - len("_Resume")) + "_Resume"


def unique_folder(name: str, taken: set[str]) -> str:
    """`name`, or `name_2`, `name_3`... when that folder exists. Compared without case for Windows and macOS."""
    candidate, n = name, 1
    while candidate.lower() in taken:
        n += 1
        candidate = f"{name}_{n}"
    taken.add(candidate.lower())
    return candidate


# ---------------------------------------------------------------------------
# Application table
# ---------------------------------------------------------------------------

def row_paths(row: dict) -> dict:
    """Fill in where a row's base resume and tailored resume live."""
    stem = resume_stem(row["role"])
    row["base_pdf"] = (BASE / f"{row['base']}.pdf").as_posix()
    row["base_tex"] = (BASE / f"{row['base']}.tex").as_posix()
    row["pdf"] = (TAILORED / row["folder"] / f"{stem}.pdf").as_posix()
    row["tex"] = (TAILORED / row["folder"] / f"{stem}.tex").as_posix()
    return row


def read_table() -> tuple[list[dict], list[str]]:
    """(rows, problems) from working/application-table.md: the find-jobs columns, plus two once `assign` has run."""
    rows, problems = [], []
    if not TABLE.exists():
        return rows, ["working/application-table.md is missing. Run step 3 first."]
    for n, line in enumerate(TABLE.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells[0].lower() == "company" or all(set(c) <= set(":-") for c in cells):
            continue
        if len(cells) not in (5, 7):
            problems.append(f"line {n}: expected 5 or 7 cells, found {len(cells)}")
            continue
        m = re.search(r"\((https?://[^)\s]+)\)", cells[4]) or re.search(r"(https?://\S+)", cells[4])
        if not m:
            problems.append(f"line {n}: no URL in the Application Link cell ({cells[4] or 'empty'})")
            continue
        url = m.group(1)
        row = {"row": len(rows) + 1, "id": hashlib.sha1(url.encode("utf-8")).hexdigest()[:10], "company": cells[0],
               "role": cells[1], "location": cells[2], "age": cells[3], "url": url,
               "base": cells[5] if len(cells) == 7 else "", "folder": cells[6] if len(cells) == 7 else ""}
        rows.append(row_paths(row) if row["folder"] else row)
    return rows, problems


def application_record(folder: str, day: dt.date) -> Path:
    return APPLICATIONS / folder_date(day) / f"{folder}.json"


def save_application(row: dict) -> None:
    """Keep a row's details in logs/applications/<date>/, because `track --folder` needs them after the table is deleted.

    They live outside tailored/ so a job's folder holds only its resume.
    """
    details = {k: row[k] for k in ("company", "role", "location", "url", "base", "folder")}
    record = application_record(row["folder"], run_date())
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text(json.dumps(details, indent=2, ensure_ascii=False), encoding="utf-8")


def write_table(rows: list[dict]) -> None:
    lines = [TABLE_HEADER, "|---|---|---|---|---|---|---|"]
    lines += [f"| {r['company']} | {r['role']} | {r['location']} | {r['age']} | [Apply]({r['url']}) | {r['base']} | {r['folder']} |"
              for r in rows]
    TABLE.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Role titles
# ---------------------------------------------------------------------------

SEASON = r"(?:spring|summer|fall|autumn|winter)"
YEAR = r"20\d\d"
US_STATES = ("al ak az ar ca co ct de fl ga hi id il in ia ks ky la me md ma mi mn ms mo mt ne nv nh nj nm ny nc nd oh ok or pa ri sc sd tn tx ut vt va wa wv wi wy dc").split()
NOISE_WORDS = {"remote", "hybrid", "onsite", "on-site", "in-person", "usa", "us", "united", "states", "america", "canada", "uk", "undergrad", "undergraduate",
               "undergraduates", "graduate", "bs", "ms", "phd", "full-time", "part-time", "fulltime", "parttime", "start", "starting", "and", "or", "the", "of", "a", "for"}
PROGRAM_SEGMENT = re.compile(rf"(?:(?:{SEASON}|{YEAR}|internship|intern|early career|university|campus|student|students)\s+)*programs?", re.I)


def _noise_tokens(text: str, extra: set[str]) -> bool:
    """True when every word of `text` is a season, year, place, work setting or other word that says nothing about the role."""
    tokens = [t for t in re.split(r"[^a-z0-9-]+", text.lower()) if t]
    return bool(tokens) and all(
        t in NOISE_WORDS or t in US_STATES or t in extra or re.fullmatch(SEASON, t) or re.fullmatch(YEAR, t) or re.fullmatch(r"(?:req|jr|r)?\d{4,}", t)
        for t in tokens)


def _city_state(text: str) -> bool:
    """"Philadelphia, PA" or "Redmond, WA, USA": a city and a US state."""
    m = re.fullmatch(r"[A-Za-z .'-]+,\s*([A-Za-z]{2})(?:,\s*[A-Za-z ]+)?", text.strip())
    return bool(m) and m.group(1).lower() in US_STATES


def generic_role(role: str, company: str = "", locations: list[str] | tuple[str, ...] = ()) -> str:
    """The role as a short, generic title: "Summer 2027 - Software Engineering Intern - Philadelphia, PA" becomes
    "Software Engineering Intern". Drops the season and year, the company's name, the location, the work setting,
    requisition numbers and program words ("Program", "Opportunities"). Keeps the original when nothing would be left.

    shortcut: rules, not understanding. A title that still carries words that do not describe the role gets
    fixed by the agent with `report.py table --retitle`.
    """
    original = " ".join(role.split())
    title = original
    place = {t for loc in locations for t in re.split(r"[^a-z0-9]+", loc.lower()) if len(t) > 1}
    org = re.sub(r"[,.]?\s+(?:inc|llc|corp|corporation|ltd|co|plc)\.?$", "", " ".join(company.split()), flags=re.I)
    first_word = org.split()[0] if org.split() else ""

    # 1. Brackets that hold only noise: (Summer 2027), [Remote], (Req 12345).
    title = re.sub(r"[(\[]([^)\]]*)[)\]]", lambda m: " " if _noise_tokens(m.group(1), place) else m.group(0), title)
    # 2. Dashed or piped segments that hold only noise, a place, the company or a program name.
    segments = re.split(r"\s+[-–—|]\s+", title)
    kept = []
    for seg in segments:
        s = re.sub(rf"\b{re.escape(org)}\b", " ", seg, flags=re.I) if org else seg
        if not s.strip(" ,'s") or _noise_tokens(s, place) or PROGRAM_SEGMENT.fullmatch(s.strip()) or _city_state(seg):
            continue
        kept.append(seg)
    title = " - ".join(kept) if kept else title
    # 3. The company's name when the title starts with it, or as a possessive ("Acme's Software Engineer Internships").
    if org:
        title = re.sub(rf"^{re.escape(org)}\b\s*", "", title, flags=re.I)
    if first_word:
        title = re.sub(rf"\b{re.escape(first_word)}'s\s+", "", title, flags=re.I)
    # 4. Season and year, requisition numbers, program words.
    title = re.sub(rf"\b{SEASON}(?:\s*[/&]\s*{SEASON})*\s+{YEAR}\b", " ", title, flags=re.I)
    title = re.sub(rf"\b{YEAR}\s+(?:{SEASON}|start(?:ing)?)\b", " ", title, flags=re.I)
    title = re.sub(rf"\b{SEASON}\s+(?=intern|internship|associate|analyst|co-?op|student)", " ", title, flags=re.I)
    title = re.sub(rf"\b{YEAR}\b", " ", title)
    title = re.sub(r"\b(?:req|jr|r)[-_ ]?\d{4,}\b|#\s?\d{3,}|\b\d{5,}\b", " ", title, flags=re.I)
    title = re.sub(r"\binternship\s+programs?\b", "Internship", title, flags=re.I)
    title = re.sub(r"\b(?:early career|university|campus)\s+programs?\b", " ", title, flags=re.I)
    title = re.sub(r"\b(?:opportunit(?:y|ies)|now hiring|apply now)\b", " ", title, flags=re.I)
    title = re.sub(r"\b(?:first|second|third|fourth)[- ]year(?:\s+students?)?\b|\bundergrad(?:uate)?s?\b", " ", title, flags=re.I)
    # 5. "Internship" as the last word is the role itself: Intern.
    title = re.sub(r"\b(?:internships?|interns)\s*$", "Intern", title, flags=re.I)
    title = re.sub(r"\s+", " ", re.sub(r"\(\s*\)|\[\s*\]", " ", title)).strip(" -–—|,:/&")
    return title if re.search(r"[A-Za-z]{3}", title) else original


# ---------------------------------------------------------------------------
# Tracker
# ---------------------------------------------------------------------------

def tracker_key(company: str, role: str, locations: list[str] | tuple[str, ...] = ()) -> tuple[str, str]:
    """Company and role, ignoring letter case, extra spaces and the words generic_role strips, so a raw
    posting title matches the shorter title the tracker holds."""
    return " ".join(company.split()).casefold(), generic_role(role, company, locations).casefold()


def tracked_jobs() -> set[tuple[str, str]]:
    keys = set()
    if TRACKER.exists():
        for line in TRACKER.read_text(encoding="utf-8").splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if line.strip().startswith("|") and len(cells) >= 3 and not set(cells[1]) <= set(":-") and cells[1].lower() != "company":
                keys.add(tracker_key(cells[1], cells[2]))
    return keys


def add_to_tracker(rows: list[dict], day: dt.date | None = None) -> list[str]:
    """Append rows not already tracked, dated `day` or the run's date. Returns the ones added."""
    seen = tracked_jobs()
    lines, added = [], []
    header = next((l for l in (TRACKER.read_text(encoding="utf-8") if TRACKER.exists() else "").splitlines() if l.startswith("| Date Applied")), TRACKER_HEADER)
    with_folder = "Resume Folder" in header   # a tracker made before that column existed keeps its own columns
    for r in rows:
        key = tracker_key(r["company"], r["role"])
        if key in seen:
            print(f"Already tracked, skipped: {r['company']} - {r['role']}")
            continue
        seen.add(key)
        cells = [folder_date(day or run_date()), r["company"], r["role"], r["location"], r["base"], *([r["folder"]] if with_folder else []), f"[Apply]({r['url']})"]
        lines.append("| " + " | ".join(cells) + " |")
        added.append(f"{r['company']} - {r['role']}")
    if lines:
        text = TRACKER.read_text(encoding="utf-8")
        TRACKER.write_text(text.rstrip("\n") + "\n" + "\n".join(lines) + "\n", encoding="utf-8")
    return added


# ---------------------------------------------------------------------------
# Resumes
# ---------------------------------------------------------------------------

def is_placeholder(text: str) -> bool:
    lowered = text.lower()
    return any(marker in lowered for marker in PLACEHOLDER_MARKERS)


def master_pdf(root: Path = ROOT) -> Path:
    """The master resume PDF. master/ holds only that resume."""
    pdfs = sorted((root / "master").glob("*.pdf"))
    return pdfs[0] if pdfs else root / "master" / "master-resume.pdf"


def compile_tex(tex: Path, root: Path = ROOT) -> tuple[int, str]:
    """(pages, error) after building tex's PDF next to it. Build files stay in working/, and \\input{preamble} resolves from any folder."""
    out = workflow_in(root) / "working" / "latex"
    out.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "TEXINPUTS": f"{root}{os.pathsep}"}
    try:
        done = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", f"-output-directory={out}", tex.name],
                              cwd=tex.parent, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=LATEX_TIMEOUT)
    except FileNotFoundError:
        return 0, INSTALL_LATEX
    except subprocess.TimeoutExpired:
        return 0, f"pdflatex took longer than {LATEX_TIMEOUT} seconds on {tex.name}."
    built = out / f"{tex.stem}.pdf"
    pages = re.search(r"\((\d+) pages?", done.stdout.replace("\r", "").replace("\n", ""))
    if done.returncode or not built.exists() or not pages:
        errors = [line for line in done.stdout.splitlines() if line.startswith("!")]
        return 0, f"{tex.name} did not compile: {errors[0] if errors else 'see the pdflatex output'}"
    shutil.copyfile(built, tex.with_suffix(".pdf"))
    shutil.rmtree(out, ignore_errors=True)
    return int(pages.group(1)), ""


def add_placeholder(template: str, target: Path, root: Path) -> list[str]:
    """Create a placeholder resume and its PDF, keeping any file already there."""
    if not target.exists() and not target.with_suffix(".pdf").exists():
        shutil.copyfile(workflow_in(root) / "templates" / template, target)
    if target.exists() and not target.with_suffix(".pdf").exists():
        _, error = compile_tex(target, root)
        return [error] if error else []
    return []


# ---------------------------------------------------------------------------
# Repository
# ---------------------------------------------------------------------------

def is_repository(root: Path) -> bool:
    return (root / "application-tracker.md").exists() or any((root / f).is_dir() for f in REPO_FOLDERS)


def missing_items(root: Path) -> list[str]:
    """Every part of the repository layout that is not there."""
    wanted = [*WORKFLOW_ITEMS, *REPO_FOLDERS, "preamble.tex", "application-tracker.md", ".gitignore"]
    missing = [item for item in wanted if not ((workflow_in(root) if item in WORKFLOW_ITEMS else root) / item).exists()]
    if not list((root / "master").glob("*.tex")) and "master" not in missing:
        missing.append("master resume")
    if not base_names(root) and "base" not in missing:
        missing.append("base resume")
    return missing


def target_repository() -> Path | None:
    value = setting("repository-path")
    return Path(value).expanduser().resolve() if value else None


def target_problems(target: Path | None) -> list[str]:
    """Why the repository cannot be created at `target`."""
    if target is None:
        return ["settings.md: set repository-path to the folder where job-applications should be created."]
    if not Path(setting("repository-path")).expanduser().is_absolute():
        return [f'settings.md: repository-path is "{setting("repository-path")}". Use a full path, such as C:/Users/you/job-applications.']
    if target.exists() and any(target.iterdir()) and not is_repository(target):
        return [f"{target} already has other files in it. Point repository-path at a new folder."]
    if any((parent / ".git").exists() for parent in (target, *target.parents)) and not is_repository(target):
        return [f"{target} is inside another git repository. Point repository-path somewhere else."]
    return []


def ensure_logs_ignored(root: Path) -> None:
    """Logs hold the user's profile answers and full posting text, so every repository ignores logs/, old ones included."""
    ignore = root / ".gitignore"
    if not ignore.exists():
        return
    text = ignore.read_text(encoding="utf-8")
    if "/logs/" not in text.splitlines():
        gap = "" if not text or text.endswith("\n") else "\n"
        ignore.write_text(text + gap + "\n# Run logs and per-job records\n/logs/\n", encoding="utf-8")


def restore(root: Path) -> list[str]:
    """Create whatever the layout is missing, leaving every existing file alone. Returns errors."""
    for folder in REPO_FOLDERS:
        (root / folder).mkdir(parents=True, exist_ok=True)
    if not (root / "preamble.tex").exists():
        shutil.copyfile(workflow_in(root) / "templates" / "preamble.tex", root / "preamble.tex")
    if not (root / ".gitignore").exists():
        shutil.copyfile(workflow_in(root) / "templates" / "gitignore", root / ".gitignore")
    ensure_logs_ignored(root)
    if not (root / "application-tracker.md").exists():
        (root / "application-tracker.md").write_text(
            f"# Application Tracker\n\n{TRACKER_HEADER}\n|---|---|---|---|---|---|---|\n", encoding="utf-8")
    errors = []
    if not list((root / "master").glob("*.tex")) and not list((root / "master").glob("*.pdf")):
        errors += add_placeholder("master.tex", root / "master" / "master-resume.tex", root)
    if not base_names(root):
        errors += add_placeholder("base.tex", root / "base" / "base-resume.tex", root)
    return errors


def missing_modules(root: Path) -> list[str]:
    """The Python packages .venv does not have yet."""
    python = venv_python(root)
    if not python.exists():
        return list(REQUIRED_MODULES)
    probe = f"import importlib.util as u, json; print(json.dumps([m for m in {REQUIRED_MODULES!r} if not u.find_spec(m)]))"
    done = subprocess.run([str(python), "-c", probe], capture_output=True, text=True)
    return json.loads(done.stdout) if done.returncode == 0 else list(REQUIRED_MODULES)


def install_dependencies(root: Path) -> str:
    """Create .venv and install requirements.txt. Returns an error, or "" when done."""
    python = venv_python(root)
    if not python.exists():
        made = subprocess.run([sys.executable, "-m", "venv", str(workflow_in(root) / ".venv")], capture_output=True, text=True)
        if made.returncode:
            return f"Could not create .venv: {made.stderr.strip()[-300:]}"
    done = subprocess.run([str(python), "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
                           "-r", str(workflow_in(root) / "requirements.txt")], capture_output=True, text=True)
    if not done.returncode:
        return ""
    errors = [line for line in done.stderr.splitlines() if line.startswith("ERROR")] or [done.stderr.strip()[-300:]]
    hint = " Windows limits paths to 260 characters, so use a shorter repository-path." if os.name == "nt" and "No such file" in done.stderr else ""
    return f"Could not install requirements.txt: {errors[-1][:300]}{hint}"


def venv_python(root: Path) -> Path:
    return workflow_in(root) / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def cmd_preflight(_args) -> int:
    in_repository = is_repository(ROOT)
    target = ROOT if in_repository else target_repository()
    candidate = candidate_report()
    problems = [] if in_repository else target_problems(target)
    problems += settings_problems()
    if candidate["status"] != "ok":
        problems.append(f"candidate.md is {candidate['status']}.")
    exists = bool(target and target.exists() and is_repository(target))
    if not shutil.which("pdflatex"):
        problems.append(INSTALL_LATEX)
    missing_packages = missing_modules(ROOT) if in_repository else []
    if problems:
        next_step = "Stop and list every problem for the user."
    elif in_repository and missing_items(ROOT):
        next_step = "Run workspace.py setup to restore the missing parts."
    elif missing_packages:
        next_step = "Ask the user for permission to download the dependencies, then run workspace.py install."
    elif in_repository:
        next_step = "Continue with step 2."
    elif exists:
        next_step = f"The repository already exists. Run WORKFLOW.md from {target}; do not initialize it again."
    else:
        next_step = "Run workspace.py setup to create the repository."
    print(json.dumps({
        "location": "repository" if in_repository else "workflow folder",
        "repository": str(target) if target else None,
        "repository_exists": exists,
        "missing": missing_items(target) if exists else [],
        "dependencies_missing": missing_packages,
        "browser_access": setting("browser-access"),
        "let_agent_apply": setting("let-agent-apply"),
        "placeholder_mode": setting("placeholder-mode") == "yes",
        "link_fallback": setting("link-fallback") == "yes",
        "auto_check_boxes": setting("auto-check-boxes") == "yes",
        "spreadsheet_tracker": setting("spreadsheet-tracker"),
        "spreadsheet_tracker_access": setting("spreadsheet-tracker-access"),
        "python": str(venv_python(ROOT)) if venv_python(ROOT).exists() else sys.executable,
        "candidate": {k: candidate[k] for k in ("status", "unfilled", "errors", "warnings")},
        "problems": problems,
        "next": next_step,
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_setup(_args) -> int:
    if is_repository(ROOT):
        target = ROOT
    else:
        target = target_repository()
        problems = target_problems(target)
        if problems:
            raise SystemExit("\n".join(problems))
        if target.exists() and is_repository(target):
            raise SystemExit(f"The repository already exists. Run WORKFLOW.md from {target}.")
        target.mkdir(parents=True, exist_ok=True)
        for item in WORKFLOW_ITEMS:
            source = WORKFLOW / item
            if source.is_dir():
                shutil.copytree(source, target / item, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            else:
                shutil.copyfile(source, target / item)
        if subprocess.run(["git", "init", "--quiet"], cwd=target, capture_output=True).returncode:
            print("Could not run git init. Install git and run it in the repository yourself.")
    errors = restore(target)
    for error in errors:
        print(f"Problem: {error}")
    print(f"Repository ready at {target}" if not errors else f"Repository at {target} is incomplete.")
    if missing_modules(target):
        print(f"Dependencies are not installed. With the user's permission, run: python \"{workflow_in(target) / 'scripts' / 'workspace.py'}\" install")
    return 1 if errors else 0


def cmd_install(_args) -> int:
    error = install_dependencies(ROOT)
    if error:
        raise SystemExit(error)
    print(f"Dependencies installed. Python for this workflow: {venv_python(ROOT)}")
    return 0


def archive_earlier(day: dt.date) -> list[str]:
    """Move anything from before `day` out of tailored/, so two days' work is never there together."""
    previous = recorded_run()
    moved = []
    for item in sorted(TAILORED.iterdir()):
        # Every run archives first, so while the last run was on an earlier day all of tailored/ is that run's work,
        # including anything it wrote after midnight. Without a run record the file's creation day decides.
        item_day = previous if previous and previous < day else created_day(item)
        if item_day >= day:
            continue
        folder = ARCHIVE / folder_date(item_day)
        folder.mkdir(parents=True, exist_ok=True)
        name = unique_folder(item.name, {p.name.lower() for p in folder.iterdir()})
        shutil.move(str(item), str(folder / name))
        moved.append(f"{folder.name}/{name}")
    return moved


def cmd_start(_args) -> int:
    day = today()
    moved = archive_earlier(day)
    WORKING.mkdir(exist_ok=True)
    LOGS.mkdir(exist_ok=True)
    ensure_logs_ignored(ROOT)
    for item in WORKING.iterdir():
        if dt.date.fromtimestamp(item.stat().st_mtime) < day:
            shutil.rmtree(item) if item.is_dir() else item.unlink()
    RUN_FILE.write_text(json.dumps({"date": day.isoformat()}), encoding="utf-8")
    print(f"Run date {day.isoformat()}. Archived {len(moved)} item(s).")
    for name in moved:
        print(f"  archive/{name}")
    return 0


def cmd_check(_args) -> int:
    candidate = candidate_report()
    import validate_inputs   # candidate_report put it on the path; its PDF checks need pymupdf

    problems = settings_problems()
    problems += [f"Repository is missing {item}. Run workspace.py setup." for item in missing_items(ROOT)]
    resumes = []

    def inspect(pdf: Path) -> None:
        info = {"path": pdf.relative_to(ROOT).as_posix(), **validate_inputs.check_pdf(pdf)} if pdf.exists() else {
            "path": pdf.relative_to(ROOT).as_posix(), "status": "missing", "chars": 0}
        tex = pdf.with_suffix(".tex")
        if info["status"] == "ok" and not tex.exists():
            info["status"] = "missing_tex"
        elif info["status"] == "ok" and is_placeholder(tex.read_text(encoding="utf-8", errors="replace")):
            info["status"] = "placeholder"
        resumes.append(info)

    master = sorted(MASTER.glob("*.pdf"))
    if len(master) != 1:
        problems.append(f"master/ must hold exactly one resume PDF; found {len(master)}.")
    if master:
        inspect(master[0])
        # The last page may stop anywhere, but a master resume is at least one page long.
        if master[0].exists() and resumes[-1]["status"] == "ok" and validate_inputs.page_count(master[0]) == 1:
            fill = validate_inputs.last_page_fill(master[0])
            if fill < MIN_PAGE_FILL:
                resumes[-1].update(status="too_short", pages=round(fill, 1))
    if not base_names():
        problems.append("base/ has no resumes.")
    problems += base_rule_problems(base_names())
    for name in base_names():
        inspect(BASE / f"{name}.pdf")
        if resumes[-1]["status"] == "ok" and validate_inputs.page_count(BASE / f"{name}.pdf") != 1:
            resumes[-1]["status"] = "too_long"
    messages = {
        "placeholder": "is still the placeholder. Replace it with your real resume, in both TEX and PDF",
        "missing": "is missing", "missing_tex": "has no matching .tex file",
        "too_long": "is longer than one page; base resumes must fit on one page",
    }
    for info in resumes:
        if info["status"] == "too_short":
            problems.append(f"{info['path']} is about {info['pages']} of a page. A master resume must be at least one page long.")
        elif info["status"] != "ok":
            problems.append(f"{info['path']} {messages.get(info['status'], info.get('error') or info['status'])}.")
    if candidate["status"] != "ok":
        problems.append(f"candidate.md is {candidate['status']}.")
    print(json.dumps({
        "ready": not problems,
        "problems": problems,
        "candidate": {k: candidate[k] for k in ("status", "unfilled", "errors", "warnings")},
        "resumes": resumes,
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_assign(args) -> int:
    rows, problems = read_table()
    if problems:
        raise SystemExit("\n".join(problems))
    names = base_names()
    chosen = dict(pair.split("=", 1) for pair in re.split(r"[,;]\s*", args.base.strip()) if "=" in pair)
    for row in rows:
        if row["folder"]:
            continue
        # --base wins, then the table in settings.md, then the only base resume there is.
        row["base"] = (chosen.get(str(row["row"])) or route_base(row["role"]) or (names[0] if len(names) == 1 else "")).strip()
    unchosen = [f"{r['row']}. {r['company']} - {r['role']}" for r in rows if not r["folder"] and not r["base"]]
    if unchosen:
        raise SystemExit(f"No base resume rule covers: {'; '.join(unchosen)}. Ask the user which of these to use: {', '.join(names)}. "
                         "Then add a row to the base resume table in inputs/settings.md (a * row covers every other role) so nobody is asked again.")
    unknown = sorted({r["base"] for r in rows if not r["folder"]} - set(names))
    if unknown:
        raise SystemExit(f"No base resume named {', '.join(unknown)}. Base resumes: {', '.join(names)}.")
    taken = {p.name.lower() for p in TAILORED.iterdir() if p.is_dir()}
    for row in rows:
        if row["folder"]:
            continue
        row["folder"] = unique_folder(safe_name(f"{row['company']} {row['role']}"), taken)
        row_paths(row)
        Path(row["pdf"]).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(row["base_pdf"], row["pdf"])
        shutil.copyfile(row["base_tex"], row["tex"])
        save_application(row)
    write_table(rows)
    for row in rows:
        print(f"{row['row']:>2}. {row['company']} - {row['role']}: {row['base']} -> tailored/{row['folder']}/")
    return 0


def cmd_status(_args) -> int:
    rows, problems = read_table()
    print(f"Run date: {run_date().isoformat()}")
    for problem in problems:
        print(problem)
    tracked = tracked_jobs()
    for row in rows:
        ready = "resume ready" if row["folder"] and Path(row["pdf"]).exists() else "no resume yet"
        mark = "tracked" if tracker_key(row["company"], row["role"]) in tracked else "not tracked"
        print(f"{row['row']:>2}. {row['company']} - {row['role']}: {ready}, {mark}")
    return 0


def cmd_track(args) -> int:
    if args.folder:
        parts = Path(args.folder).parts
        try:   # archive/<MM-DD-YYYY>/<name> is dated by its archive folder; tailored/<name> by the run
            day = dt.datetime.strptime(parts[1], "%m-%d-%Y").date() if parts[0] == "archive" else run_date()
        except (IndexError, ValueError):
            day = run_date()
        details = application_record(parts[-1] if parts else "", day)
        if not details.exists():
            details = ROOT / args.folder / "application.json"   # records made before logs/ existed sit in the job's folder
        if not details.exists():
            raise SystemExit(f"No record of {args.folder} in logs/applications/. Pass a folder such as tailored/<name> or archive/<date>/<name>.")
        added = add_to_tracker([json.loads(details.read_text(encoding="utf-8"))], today())
        print(f"Added {len(added)} application(s) to application-tracker.md.")
        return 0
    rows, problems = read_table()
    if problems:
        raise SystemExit("\n".join(problems))
    wanted = {int(n) for n in re.findall(r"\d+", args.rows)}
    unknown = wanted - {r["row"] for r in rows}
    if unknown:
        raise SystemExit(f"No table row numbered {', '.join(map(str, sorted(unknown)))}.")
    added = add_to_tracker([r for r in rows if r["row"] in wanted])
    print(f"Added {len(added)} application(s) to application-tracker.md.")
    for name in added:
        print(f"  {name}")
    return 0


def cmd_compile(args) -> int:
    tex = Path(args.tex).resolve()
    if not tex.exists():
        raise SystemExit(f"{tex} is missing.")
    pages, error = compile_tex(tex)
    if error:
        raise SystemExit(error)
    print(f"Wrote {tex.with_suffix('.pdf').name} ({pages} page{'s' if pages != 1 else ''}).")
    return 0


def cmd_finish(_args) -> int:
    """run.json stays: the next run reads it to date whatever is still in tailored/."""
    moved = archive_earlier(today())   # a run that ended past midnight is already a new day's first chance to archive
    for item in WORKING.iterdir():
        if item != RUN_FILE:
            shutil.rmtree(item) if item.is_dir() else item.unlink()
    print(f"Working files deleted. Archived {len(moved)} item(s).")
    for name in moved:
        print(f"  archive/{name}")
    return 0


def main() -> int:
    setup_stdout()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    commands = {"preflight": cmd_preflight, "setup": cmd_setup, "install": cmd_install, "start": cmd_start, "check": cmd_check,
                "assign": cmd_assign, "status": cmd_status, "track": cmd_track, "compile": cmd_compile, "finish": cmd_finish}
    parsers = {name: sub.add_parser(name) for name in commands}
    parsers["assign"].add_argument("--base", default="", help='each row\'s base resume, for example "1=software-engineering,2=data-analytics"; not needed with one base resume')
    which = parsers["track"].add_mutually_exclusive_group(required=True)
    which.add_argument("--rows", help='table row numbers, for example "1,3,4"')
    which.add_argument("--folder", help="a job's folder, such as tailored/<name> or archive/<date>/<name>")
    parsers["compile"].add_argument("tex")
    args = parser.parse_args()
    return commands[args.cmd](args)


if __name__ == "__main__":
    raise SystemExit(main())
