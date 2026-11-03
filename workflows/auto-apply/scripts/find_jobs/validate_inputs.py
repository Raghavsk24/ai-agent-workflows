"""Preflight check for candidate.md, the master resume and system-instructions.md, plus the
candidate.md field spec and validator that the other scripts import.

candidate.md format: one `field = value` line per field. Multi-value fields (citizen, location, job-lists)
separate values with semicolons. Enum fields accept one option, case-insensitive.

Usage:
    python scripts/find_jobs/validate_inputs.py

Prints a JSON report and starts (or reopens) today's run log. `ready` is true only when the
candidate profile is valid and the resume is a real resume, not the placeholder.
"""
from __future__ import annotations

import difflib
import json
import re
from pathlib import Path

from common import (
    CANDIDATE_PATH,
    LOGIN_WALLED,
    RESUME_PATH,
    SKILL_DIR,
    SYSTEM_INSTRUCTIONS,
    add_step,
    extract_resume_text,
    is_us,
    load_log,
    log_path,
    save_log,
    setup_stdout,
    workspace,
)

PNTS = "prefer not to say"
PNTS_VARIANTS = {"prefer not to say", "prefer not to answer", "decline to state", "decline to answer", "n/a - prefer not to say", "rather not say"}

FIELDS = [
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
]
FIELD_NAMES = [f["name"] for f in FIELDS]
# candidate.md is shared with step 5, which reads these. fill_application/validate_inputs.py validates them.
APPLICATION_FIELDS = {"first-name", "last-name", "preferred-name", "phone", "address", "school", "degree", "major", "gpa",
                      "graduation-date", "linkedin", "github", "website", "work-authorization-US", "sponsorship-now",
                      "sponsorship-future", "disability", "hispanic-latino", "willing-to-relocate", "known-skills", "email",
                      "how-did-you-hear", "start-date", "salary-expectation", "sms-consent"}
EDUCATION_LEVEL = {"high school": 0, "bachelors": 1, "masters": 2, "PhD": 3}

# Common near-misses mapped to the enum value the user meant.
ENUM_SYNONYMS = {
    "job-type": {"intern": "internship", "internships": "internship", "co-op": "internship", "coop": "internship", "part time": "part-time", "parttime": "part-time", "full time": "full-time", "fulltime": "full-time"},
    "education": {"highschool": "high school", "hs": "high school", "bachelor": "bachelors", "bachelor's": "bachelors", "undergraduate": "bachelors", "bs": "bachelors", "ba": "bachelors", "master": "masters", "master's": "masters", "ms": "masters", "phd": "PhD", "ph.d.": "PhD", "ph.d": "PhD", "doctorate": "PhD"},
    "US visa status": {"citizen": "US citizen", "us citizen": "US citizen", "u.s. citizen": "US citizen", "green card": "US permanent resident", "permanent resident": "US permanent resident", "h1b": "H1B visa", "h-1b": "H1B visa", "h-1b visa": "H1B visa", "f1": "F1 visa", "f-1": "F1 visa", "f-1 visa": "F1 visa"},
    "work-setting": {"remote": "online", "in person": "in-person", "onsite": "in-person", "on-site": "in-person", "hybrid": "both", "either": "both"},
    "veteran": {"y": "yes", "n": "no", "true": "yes", "false": "no"},
}


def read_fields(path: Path) -> dict[str, str]:
    """Raw `field = value` pairs. Unknown keys are kept so validation can name them."""
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" not in line or line.lstrip().startswith(("#", "<!--")):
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

    for key in raw:
        if key not in FIELD_NAMES and key not in APPLICATION_FIELDS:
            close = _closest(key, FIELD_NAMES)
            hint = f' Did you mean "{close}"?' if close else ""
            errors.append({"field": key, "value": raw[key], "problem": "Unknown field name.", "fix": f"Use the field names from candidate.md exactly.{hint}"})

    for field in FIELDS:
        name = field["name"]
        value = raw.get(name, "")
        if name not in raw:
            errors.append({"field": name, "value": "", "problem": "Field line is missing.", "fix": f'Add a line "{name} = ..." (copy it from candidate.md).'})
        if is_template_value(field, value):
            if not field.get("optional"):
                unfilled.append(name)
            values[name] = [] if field["kind"] in ("countries", "locations", "urls") else None
            continue
        kind = field["kind"]
        if kind == "int":
            if not re.fullmatch(r"\d{1,3}", value):
                errors.append({"field": name, "value": value, "problem": "Age must be a whole number.", "fix": "Write digits only, for example: age = 19"})
            elif not field["min"] <= int(value) <= field["max"]:
                errors.append({"field": name, "value": value, "problem": f"Age must be between {field['min']} and {field['max']}.", "fix": "Enter your current age in years."})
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
                if "|" in value:
                    problem = "Pick exactly one option and delete the others."
                else:
                    problem = f'"{value}" is not one of the allowed options.'
                suggestion = _closest(value.split("|")[0], options)
                fix = f"Use one of: {', '.join(options)}." + (f' Did you mean "{suggestion}"?' if suggestion and "|" not in value else "")
                errors.append({"field": name, "value": value, "problem": problem, "fix": fix})
            else:
                values[name] = exact
        elif kind == "text":
            if field.get("allow_pnts") and value.lower() in PNTS_VARIANTS:
                values[name] = PNTS
            elif len(value) > 120:
                errors.append({"field": name, "value": value[:60] + "...", "problem": "Value is too long for a single field.", "fix": "Use a short phrase; put extra detail in system-instructions.md."})
            else:
                values[name] = value
        elif kind == "countries":
            items = split_multi(value, allow_commas=True)
            if len(items) > field["max_items"]:
                errors.append({"field": name, "value": value, "problem": f"At most {field['max_items']} countries are allowed; found {len(items)}.", "fix": "Keep up to three, separated by semicolons: citizen = United States; India"})
            values[name] = items[: field["max_items"]]  # the agent checks the names are real countries
        elif kind == "locations":
            items = split_multi(value, allow_commas=False)
            if len(items) == 1 and items[0].count(",") >= 5:
                errors.append({"field": name, "value": value, "problem": "Several locations seem to be separated by commas.", "fix": "Separate locations with semicolons: location = Chicago, IL, USA; Austin, TX, USA"})
                values[name] = []
                continue
            if len(items) > field["max_items"]:
                errors.append({"field": name, "value": value, "problem": f"At most {field['max_items']} locations are allowed; found {len(items)}.", "fix": "Keep your top three, separated by semicolons."})
            parsed = []
            for item in items[: field["max_items"]]:
                parts = [p.strip() for p in item.split(",")]
                if len(parts) != 3 or not all(parts):
                    errors.append({"field": name, "value": item, "problem": "Each location needs three parts: city, state, country.", "fix": 'Write it as "City, State, Country", for example "Chicago, IL, USA" or "Toronto, Ontario, Canada".'})
                    continue
                # The agent checks that the city, state and country are real places.
                parsed.append({"city": parts[0], "state": parts[1], "country": parts[2]})
            values[name] = parsed
        elif kind == "urls":
            items = [u for u in re.split(r"[;\s,]+", value) if u]
            urls = []
            for item in items:
                if not re.match(r"https?://[^\s]+\.[^\s]+", item):
                    errors.append({"field": name, "value": item, "problem": "Not a full web address.", "fix": "Paste full links starting with https://, separated by semicolons."})
                    continue
                if any(d in item.lower() for d in LOGIN_WALLED):
                    warnings.append(f"job-lists: {item} needs a login. The agent can only read it with a signed-in browser or a job-search connector, so it may be skipped.")
                urls.append(item)
            values[name] = urls

    # Cross-field consistency
    visa = values.get("US visa status")
    citizen = values.get("citizen") or []
    us_citizen = any(is_us(c) for c in citizen)
    if visa == "US citizen" and citizen and not us_citizen:
        errors.append({"field": "citizen", "value": "; ".join(citizen), "problem": 'US visa status says "US citizen" but citizen does not list the United States.', "fix": "Add United States to citizen, or correct US visa status."})
    if us_citizen and visa and visa != "US citizen":
        errors.append({"field": "US visa status", "value": visa, "problem": "citizen lists the United States, so US visa status should be US citizen.", "fix": "Set US visa status = US citizen."})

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


def load_valid(path: Path) -> dict:
    """Values for downstream scripts. Raises SystemExit with a clear message if the file is not valid."""
    result = validate(path)
    if result["status"] != "ok":
        raise SystemExit(f"inputs/candidate.md is {result['status']}. Run scripts/find_jobs/validate_inputs.py and fix it first.")
    return result["values"]


SECTION_NAMES = ["Target Roles", "Additional User Information", "Custom Instructions"]
MIN_RESUME_CHARS = 300   # a one-page resume has 2,000+ characters; under 300 means a scan or an empty file


def check_candidate() -> dict:
    result = validate(CANDIDATE_PATH)
    result["path"] = CANDIDATE_PATH.relative_to(SKILL_DIR).as_posix()  # relative, so logs carry no user folder
    return result


def check_resume() -> dict:
    info = {"path": RESUME_PATH.relative_to(SKILL_DIR).as_posix(), "status": "ok", "chars": 0, "method": None}
    if not RESUME_PATH.exists():
        info["status"] = "missing"
        return info
    try:
        text, method = extract_resume_text(RESUME_PATH)
    except Exception as exc:  # broken PDF or missing library
        info.update(status="unreadable", error=str(exc))
        return info
    info["chars"] = len(text)
    info["method"] = method
    if workspace.is_placeholder(text):
        info["status"] = "placeholder"
    elif len(text) < MIN_RESUME_CHARS:
        info["status"] = "unreadable"
        info["error"] = "Almost no text could be extracted. Export the resume as a text-based PDF, not a scan."
    return info


def check_system_instructions() -> dict:
    if not SYSTEM_INSTRUCTIONS.exists():
        return {"status": "missing", "sections": {}}
    text = SYSTEM_INSTRUCTIONS.read_text(encoding="utf-8")
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    sections: dict[str, str] = {}
    current = None
    for line in text.splitlines():
        heading = re.match(r"^##\s+(.+?)\s*$", line)
        if heading:
            current = heading.group(1).strip()
            sections[current] = ""
            continue
        if current:
            sections[current] += line + "\n"
    sections = {k: v.strip() for k, v in sections.items()}
    filled = {k: v for k, v in sections.items() if v}
    unknown = [k for k in sections if k not in SECTION_NAMES]
    return {
        "status": "filled" if filled else "empty",
        "sections": filled,
        "unknown_sections": unknown,
    }


def main() -> None:
    setup_stdout()
    candidate = check_candidate()
    resume = check_resume()
    system = check_system_instructions()
    ready = candidate["status"] == "ok" and resume["status"] == "ok"

    log = load_log()
    log["inputs"] = {
        "candidate": {"status": candidate["status"], "values": candidate["values"]},
        "resume": resume,
        "system_instructions": system,
    }
    add_step(
        log,
        "validate_inputs",
        ready=ready,
        candidate_status=candidate["status"],
        candidate_errors=candidate["errors"],
        candidate_warnings=candidate["warnings"],
        unfilled_fields=candidate["unfilled"],
        resume_status=resume["status"],
        system_instructions_status=system["status"],
    )
    save_log(log)

    report = {
        "ready": ready,
        "candidate": {k: candidate[k] for k in ("status", "path", "unfilled", "errors", "warnings")},
        "resume": resume,
        "system_instructions": system,
        "log_file": str(log_path()),
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
