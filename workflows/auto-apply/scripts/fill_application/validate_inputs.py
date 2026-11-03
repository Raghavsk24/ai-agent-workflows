"""Preflight check for step 5: candidate.md, working/application-table.md, each row's tailored resume
and system-instructions.md.

candidate.md format: one `field = value` line per field. Multi-value fields (citizen, location, job-lists)
separate values with semicolons. Enum fields accept one option, case-insensitive. The first 12 fields are
the find-jobs fields, validated the same way; the rest are the application fields step 5 adds.

Usage:
    python scripts/fill_application/validate_inputs.py

Prints a JSON report. `ready` is true only when the profile is valid, the table has at least one well-formed
row and no malformed ones, and every row has a real tailored resume PDF.
"""
from __future__ import annotations

import difflib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # scripts/, for workspace.py
import workspace

CANDIDATE_PATH = workspace.CANDIDATE

MIN_RESUME_CHARS = 300   # a one-page resume has 2,000+ characters; under 300 means a scan or an empty file
LOGIN_WALLED = ("linkedin.com", "indeed.com", "joinhandshake.com", "glassdoor.com", "wellfound.com", "ziprecruiter.com")
US_NAMES = {"us", "u.s", "u.s.", "usa", "u.s.a", "u.s.a.", "united states", "united states of america", "america"}

PNTS = "prefer not to say"
PNTS_VARIANTS = {"prefer not to say", "prefer not to answer", "decline to state", "decline to answer", "n/a - prefer not to say", "rather not say"}

FIELDS = [
    # find-jobs fields
    {"name": "age", "kind": "int", "min": 14, "max": 100},
    {"name": "job-type", "kind": "enum", "options": ["internship", "part-time", "full-time"]},
    {"name": "education", "kind": "enum", "options": ["high school", "bachelors", "masters", "PhD"]},
    {"name": "industry", "kind": "text"},
    {"name": "gender", "kind": "text", "allow_pnts": True},
    {"name": "race", "kind": "text", "allow_pnts": True},
    {"name": "citizen", "kind": "countries", "max_items": 3},
    {"name": "US visa status", "kind": "enum", "options": ["US citizen", "US permanent resident", "H1B visa", "F1 visa"]},
    {"name": "veteran", "kind": "enum", "options": ["yes", "no"]},
    {"name": "location", "kind": "locations", "max_items": 3},
    {"name": "work-setting", "kind": "enum", "options": ["online", "in-person", "both"]},
    {"name": "job-lists", "kind": "urls", "optional": True},
    # application fields
    {"name": "first-name", "kind": "text"},
    {"name": "last-name", "kind": "text"},
    {"name": "preferred-name", "kind": "text", "optional": True},
    {"name": "email", "kind": "email", "optional": True},  # typed into an application's contact field; never a login
    {"name": "phone", "kind": "phone"},
    {"name": "address", "kind": "text", "optional": True},
    {"name": "school", "kind": "text"},
    {"name": "degree", "kind": "text"},
    {"name": "major", "kind": "text"},
    {"name": "gpa", "kind": "gpa", "optional": True},
    {"name": "graduation-date", "kind": "month"},
    {"name": "linkedin", "kind": "url", "optional": True},
    {"name": "github", "kind": "url", "optional": True},
    {"name": "website", "kind": "url", "optional": True},
    {"name": "work-authorization-US", "kind": "enum", "options": ["yes", "no"]},
    {"name": "sponsorship-now", "kind": "enum", "options": ["yes", "no"]},
    {"name": "sponsorship-future", "kind": "enum", "options": ["yes", "no"]},
    {"name": "disability", "kind": "enum", "options": ["yes", "no", PNTS]},
    {"name": "hispanic-latino", "kind": "enum", "options": ["yes", "no", PNTS]},  # ethnicity, asked apart from race on US self-ID forms
    {"name": "willing-to-relocate", "kind": "enum", "options": ["yes", "no"], "optional": True},
    {"name": "known-skills", "kind": "list", "optional": True},  # no longer used; kept so candidate.md files that still have the line stay valid
    # Answers: the user's own answers to common application questions, so step 5 never has to invent them.
    {"name": "how-did-you-hear", "kind": "text", "optional": True},
    {"name": "start-date", "kind": "text", "optional": True},
    {"name": "salary-expectation", "kind": "text", "optional": True},
    {"name": "sms-consent", "kind": "enum", "options": ["yes", "no"], "optional": True},
]
FIELD_NAMES = [f["name"] for f in FIELDS]
LIST_KINDS = ("countries", "locations", "urls", "list")
YES_NO = {"y": "yes", "n": "no", "true": "yes", "false": "no"}

# Common near-misses mapped to the enum value the user meant.
ENUM_SYNONYMS = {
    "job-type": {"intern": "internship", "internships": "internship", "co-op": "internship", "coop": "internship", "part time": "part-time", "parttime": "part-time", "full time": "full-time", "fulltime": "full-time"},
    "education": {"highschool": "high school", "hs": "high school", "bachelor": "bachelors", "bachelor's": "bachelors", "undergraduate": "bachelors", "bs": "bachelors", "ba": "bachelors", "master": "masters", "master's": "masters", "ms": "masters", "phd": "PhD", "ph.d.": "PhD", "ph.d": "PhD", "doctorate": "PhD"},
    "US visa status": {"citizen": "US citizen", "us citizen": "US citizen", "u.s. citizen": "US citizen", "green card": "US permanent resident", "permanent resident": "US permanent resident", "h1b": "H1B visa", "h-1b": "H1B visa", "h-1b visa": "H1B visa", "f1": "F1 visa", "f-1": "F1 visa", "f-1 visa": "F1 visa"},
    "work-setting": {"remote": "online", "in person": "in-person", "onsite": "in-person", "on-site": "in-person", "hybrid": "both", "either": "both"},
    "veteran": YES_NO,
    "work-authorization-US": YES_NO,
    "sponsorship-now": YES_NO,
    "sponsorship-future": YES_NO,
    "willing-to-relocate": YES_NO,
    "disability": {**YES_NO, **{v: PNTS for v in PNTS_VARIANTS}},
    "hispanic-latino": {**YES_NO, **{v: PNTS for v in PNTS_VARIANTS}},
}


def setup_stdout() -> None:
    """Force UTF-8 output so accented names print on Windows consoles."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def is_us(name: str) -> bool:
    return name.strip().lower() in US_NAMES


def read_fields(path: Path) -> dict[str, str]:
    """Raw `field = value` pairs. Unknown keys are kept so validation can name them."""
    values: dict[str, str] = {}
    if not path.exists():
        return values
    text = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8"), flags=re.S)
    for line in text.splitlines():
        if "=" not in line or line.lstrip().startswith("#"):
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip()
    return values


def is_template_value(field: dict, value: str) -> bool:
    """Blank, or still showing the enum choices exactly as the template lists them."""
    v = value.strip()
    if not v:
        return True
    if field["kind"] == "enum" and "|" in v:
        given = {p.strip().lower() for p in v.split("|")}
        return given == {o.lower() for o in field["options"]}
    return False


def split_multi(value: str, allow_commas: bool) -> list[str]:
    sep = r"[;\n]" if not allow_commas else r"[;,\n]"
    return [p.strip() for p in re.split(sep, value) if p.strip()]


def _closest(value: str, options: list[str]) -> str | None:
    match = difflib.get_close_matches(value.lower(), [o.lower() for o in options], n=1, cutoff=0.5)
    if not match:
        return None
    return next(o for o in options if o.lower() == match[0])


def validate(path: Path) -> dict:
    """Return {status, values, errors, warnings, unfilled}.

    status: ok | unfilled (nothing filled yet) | incomplete (some required fields blank) | invalid (wrong values)
    """
    raw = read_fields(path)
    errors: list[dict] = []
    warnings: list[str] = []
    values: dict[str, object] = {}
    unfilled: list[str] = []

    def err(name, value, problem, fix):
        errors.append({"field": name, "value": value, "problem": problem, "fix": fix})

    for key in raw:
        if key not in FIELD_NAMES:
            close = _closest(key, FIELD_NAMES)
            hint = f' Did you mean "{close}"?' if close else ""
            err(key, raw[key], "Unknown field name.", f"Use the field names from candidate.md exactly.{hint}")

    for field in FIELDS:
        name = field["name"]
        value = raw.get(name, "")
        if name not in raw and not field.get("optional"):  # files written before an optional field existed stay valid
            err(name, "", "Field line is missing.", f'Add a line "{name} = ..." (copy it from candidate.md).')
        if is_template_value(field, value):
            if not field.get("optional"):
                unfilled.append(name)
            values[name] = [] if field["kind"] in LIST_KINDS else None
            continue
        kind = field["kind"]
        if kind == "int":
            if not re.fullmatch(r"\d{1,3}", value):
                err(name, value, "Age must be a whole number.", "Write digits only, for example: age = 19")
            elif not field["min"] <= int(value) <= field["max"]:
                err(name, value, f"Age must be between {field['min']} and {field['max']}.", "Enter your current age in years.")
            else:
                values[name] = int(value)
        elif kind == "enum":
            options = field["options"]
            lowered = value.lower().strip()
            exact = next((o for o in options if o.lower() == lowered), None)
            if exact is None and "|" not in value:
                exact = ENUM_SYNONYMS.get(name, {}).get(lowered)
                if exact:
                    warnings.append(f'{name}: read "{value}" as "{exact}". Write "{exact}" to silence this warning.')
            if exact is None:
                problem = "Pick exactly one option and delete the others." if "|" in value else f'"{value}" is not one of the allowed options.'
                suggestion = _closest(value.split("|")[0], options)
                fix = f"Use one of: {', '.join(options)}." + (f' Did you mean "{suggestion}"?' if suggestion and "|" not in value else "")
                err(name, value, problem, fix)
            else:
                values[name] = exact
        elif kind == "text":
            if field.get("allow_pnts") and value.lower() in PNTS_VARIANTS:
                values[name] = PNTS
            elif len(value) > 120:
                err(name, value[:60] + "...", "Value is too long for a single field.", "Use a short phrase.")
            else:
                values[name] = value
        elif kind == "phone":
            digits = re.sub(r"\D", "", value)
            if not re.fullmatch(r"[\d\s()+.\-]+", value) or not 7 <= len(digits) <= 15:  # E.164 allows at most 15 digits
                err(name, value, "Not a phone number.", "Write digits with optional +, spaces, dashes or parentheses, for example: phone = (217) 555-0134")
            else:
                values[name] = value
        elif kind == "gpa":
            if not re.fullmatch(r"\d{1,2}(\.\d{1,3})?", value) or not 0 < float(value) <= 10:  # 10 covers 4.0, 5.0 and 10-point scales
                err(name, value, "GPA must be a number such as 3.85.", "Write the number only, without the scale: gpa = 3.85")
            else:
                values[name] = value
        elif kind == "month":
            m = re.fullmatch(r"(\d{1,2})/(\d{4})", value)
            if not m or not 1 <= int(m.group(1)) <= 12:
                err(name, value, "Date must be month and year as MM/YYYY.", "For example: graduation-date = 05/2028")
            else:
                values[name] = f"{int(m.group(1)):02d}/{m.group(2)}"
        elif kind == "email":
            if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
                err(name, value, "Not an email address.", "Write the full address, for example: email = you@school.edu")
            else:
                values[name] = value
        elif kind == "url":
            if not re.fullmatch(r"https?://\S+\.\S+", value):
                err(name, value, "Not a full web address.", "Paste the full link starting with https://")
            else:
                values[name] = value
        elif kind == "list":
            values[name] = split_multi(value, allow_commas=False)
        elif kind == "countries":
            items = split_multi(value, allow_commas=True)
            if len(items) > field["max_items"]:
                err(name, value, f"At most {field['max_items']} countries are allowed; found {len(items)}.", "Keep up to three, separated by semicolons: citizen = United States; India")
            values[name] = items[: field["max_items"]]  # the agent checks the names are real countries
        elif kind == "locations":
            items = split_multi(value, allow_commas=False)
            if len(items) == 1 and items[0].count(",") >= 5:
                err(name, value, "Several locations seem to be separated by commas.", "Separate locations with semicolons: location = Chicago, IL, USA; Austin, TX, USA")
                values[name] = []
                continue
            if len(items) > field["max_items"]:
                err(name, value, f"At most {field['max_items']} locations are allowed; found {len(items)}.", "Keep your top three, separated by semicolons.")
            parsed = []
            for item in items[: field["max_items"]]:
                parts = [p.strip() for p in item.split(",")]
                if len(parts) != 3 or not all(parts):
                    err(name, item, "Each location needs three parts: city, state, country.", 'Write it as "City, State, Country", for example "Chicago, IL, USA" or "Toronto, Ontario, Canada".')
                    continue
                parsed.append({"city": parts[0], "state": parts[1], "country": parts[2]})
            values[name] = parsed
        elif kind == "urls":
            urls = []
            for item in (u for u in re.split(r"[;\s,]+", value) if u):
                if not re.match(r"https?://[^\s]+\.[^\s]+", item):
                    err(name, item, "Not a full web address.", "Paste full links starting with https://, separated by semicolons.")
                    continue
                if any(d in item.lower() for d in LOGIN_WALLED):
                    warnings.append(f"job-lists: {item} needs a login, so find-jobs may skip it.")
                urls.append(item)
            values[name] = urls

    # Cross-field consistency
    visa = values.get("US visa status")
    citizen = values.get("citizen") or []
    us_citizen = any(is_us(c) for c in citizen)
    if visa == "US citizen" and citizen and not us_citizen:
        err("citizen", "; ".join(citizen), 'US visa status says "US citizen" but citizen does not list the United States.', "Add United States to citizen, or correct US visa status.")
    if us_citizen and visa and visa != "US citizen":
        err("US visa status", visa, "citizen lists the United States, so US visa status should be US citizen.", "Set US visa status = US citizen.")
    if visa in ("US citizen", "US permanent resident"):
        expected = {"work-authorization-US": "yes", "sponsorship-now": "no", "sponsorship-future": "no"}
        for name, want in expected.items():
            if values.get(name) not in (None, want):
                err(name, values[name], f"A {visa} is authorized to work in the US without sponsorship.", f"Set {name} = {want}, or correct US visa status.")

    filled_required = [f["name"] for f in FIELDS if not f.get("optional") and f["name"] not in unfilled]
    if not filled_required:
        status = "unfilled"
    elif errors:
        status = "invalid"
    elif unfilled:
        status = "incomplete"
    else:
        status = "ok"
    return {"status": status, "values": values, "errors": errors, "warnings": warnings, "unfilled": unfilled}


def check_pdf(path: Path) -> dict:
    """{status, chars[, error]} for one resume PDF: ok, wrong_format, unreadable or placeholder."""
    if path.read_bytes()[:5] != b"%PDF-":  # a .docx renamed to .pdf is not a PDF
        return {"status": "wrong_format", "chars": 0, "error": "The file is named .pdf but is not a PDF."}
    try:
        import pymupdf

        with pymupdf.open(str(path)) as doc:
            text = "\n".join(page.get_text() for page in doc)
    except Exception as exc:  # broken PDF or missing library
        return {"status": "unreadable", "chars": 0, "error": str(exc)}
    info = {"status": "ok", "chars": len(text.strip())}
    if workspace.is_placeholder(text):
        info["status"] = "placeholder"
    elif info["chars"] < MIN_RESUME_CHARS:
        info.update(status="unreadable", error="Almost no text could be extracted. Export the resume as a text-based PDF, not a scan.")
    return info


def page_count(path: Path) -> int:
    import pymupdf

    with pymupdf.open(str(path)) as doc:
        return len(doc)


def last_page_fill(path: Path) -> float:
    """How far down its last page the text reaches, from 0 to 1."""
    import pymupdf

    with pymupdf.open(str(path)) as doc:
        page = doc[-1]
        return max((block[3] for block in page.get_text("blocks")), default=0) / page.rect.height


def check_rows() -> dict:
    """Give each table row its tailored resume to upload. Every assigned row has one, so a missing file is a problem."""
    rows, problems = workspace.read_table()
    for row in rows:
        name = f"{row['company']} - {row['role']}"
        if not row["folder"]:
            problems.append(f"{name}: no tailored resume. Run scripts/workspace.py assign and step 4.")
            continue
        row["resume"] = row["pdf"]
        info = check_pdf(Path(row["pdf"])) if Path(row["pdf"]).exists() else {"status": "missing"}
        if info["status"] != "ok":
            problems.append(f"{name}: {row['pdf']} is {info['status']}" + (f" ({info['error']})" if info.get("error") else ""))
    if not rows and not problems:
        problems.append("the table has no filled rows")
    return {"rows": rows, "problems": problems}


def check_system_instructions() -> dict:
    if not workspace.SYSTEM_INSTRUCTIONS.exists():
        return {"status": "missing", "instructions": ""}
    text = re.sub(r"<!--.*?-->", "", workspace.SYSTEM_INSTRUCTIONS.read_text(encoding="utf-8"), flags=re.S)
    m = re.search(r"^##\s+Custom Instructions\s*$(.*?)(?=^#|\Z)", text, flags=re.S | re.M)
    instructions = m.group(1).strip() if m else ""
    return {"status": "filled" if instructions else "empty", "instructions": instructions}


def main() -> None:
    setup_stdout()
    candidate = validate(CANDIDATE_PATH)
    table = check_rows()
    ready = candidate["status"] == "ok" and table["rows"] and not table["problems"]
    report = {
        "ready": bool(ready),
        "candidate": candidate,
        "table": table,
        "browser_access": workspace.setting("browser-access"),
        "let_agent_apply": workspace.setting("let-agent-apply"),
        "placeholder_mode": workspace.setting("placeholder-mode") == "yes",
        "link_fallback": workspace.setting("link-fallback") == "yes",
        "auto_check_boxes": workspace.setting("auto-check-boxes") == "yes",
        "system_instructions": check_system_instructions(),
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
