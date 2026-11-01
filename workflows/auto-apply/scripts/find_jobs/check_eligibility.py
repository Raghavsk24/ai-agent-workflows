"""Check fetched postings against candidate.md and look for anything that makes the candidate ineligible.

Usage:
    python scripts/find_jobs/check_eligibility.py run
    python scripts/find_jobs/check_eligibility.py decide --job <id> --verdict eligible|ineligible --reason "..."
    python scripts/find_jobs/check_eligibility.py decide --file decisions.json   # [{"job": id, "verdict": ..., "reason": ...}]

Each check returns pass, fail, review or n/a with the sentence that triggered it. Any fail makes the
job ineligible (skipped). Any review without a fail sends the job to the agent, which reads the
evidence, decides, and records the reason with `decide`. Requirements listed only under preferred
qualifications never fail a job.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from common import (
    CANDIDATE_PATH,
    EEO_NOISE,
    add_step,
    format_single_location,
    is_remote,
    is_us,
    load_log,
    save_log,
    sentences,
    set_status,
    setup_stdout,
    split_location_field,
    split_sections,
    workspace,
)
from validate_inputs import EDUCATION_LEVEL, PNTS, load_valid
from scrape_jobs import INTERN_TITLE, industry_terms, keyword_hits
RESTRICT = re.compile(r"\b(only|exclusively|limited to|restricted to|must (self-)?identify|must be|eligib\w+|open to|available to|designed for|reserved for|program for|intended for)\b", re.I)
STRONG_RESTRICT = re.compile(r"\b(only|exclusively|limited to|restricted to|must (self-)?identify|must be|reserved for)\b", re.I)

GENDER_GROUPS = {
    "woman": r"\b(women|woman|female|females|girls?|she/her)\b",
    "man": r"\b(men|man|male|males)\b",
    "nonbinary": r"\b(non-?binary|gender (minorit\w+|expansive|non-?conforming)|genderqueer|trans(gender)?)\b",
}
RACE_GROUPS = {
    "black": r"\b(black(?![- ]?(scholes|box|belt|rock|friday|hat|stone|list))|african[- ]american|african descent)\b",
    "hispanic": r"\b(hispanic|latin[oaxe]s?|latinx|latine)\b",
    "native": r"\b(native american|american indian|alaska(n)? native|indigenous|first nations)\b",
    "pacific": r"\b(native hawaiian|pacific islander)\b",
    "asian": r"\b(asian|asian[- ]american|south asian|east asian)\b",
    "white": r"\b(white(?![- ]?(box|board|paper|glove|space|list|label|hat|collar|noise))|caucasian)\b",
}
URM = r"\b(underrepresented (minorit\w+|racial|ethnic|groups?|students?|communities)|urm|students of color|people of color|bipoc)\b"
URM_GROUPS = {"black", "hispanic", "native", "pacific"}


def _evidence(sentence: str) -> str:
    return sentence if len(sentence) <= 260 else sentence[:257] + "..."


def _check(field: str, result: str, evidence: str = "", rule: str = "") -> dict:
    return {"field": field, "result": result, "evidence": _evidence(evidence), "rule": rule}


def candidate_groups(text: str, groups: dict[str, str]) -> set[str]:
    found = {g for g, pat in groups.items() if re.search(pat, text or "", re.I)}
    if groups is GENDER_GROUPS and re.search(r"\btrans\s*(woman|female)\b", text or "", re.I):
        found |= {"woman", "nonbinary"}
    return found


# ---------------------------------------------------------------------------
# Individual checks. `req` holds sentences that are not preferred-only; `allsent` holds everything.
# ---------------------------------------------------------------------------

def check_age(req: list[str], values: dict) -> dict:
    age = values["age"]
    pats = [
        r"\b(?:at least|minimum(?: age)? of|must be|be)\s+(\d{2})\s*(?:\+|years?\s+(?:of\s+age|old)|or\s+older)",
        r"\b(\d{2})\s+years?\s+(?:of\s+age|old)\s+or\s+older\b",
        r"\b(?:age|aged)\s+(\d{2})\s*(?:\+|or\s+older|and\s+(?:over|up|older))",
        r"\b(\d{2})\+\s+years?\s+(?:of\s+age|old)\b",
    ]
    for s in req:
        for pat in pats:
            m = re.search(pat, s, re.I)
            if m and 14 <= int(m.group(1)) <= 25:
                minimum = int(m.group(1))
                if age < minimum:
                    return _check("age", "fail", s, f"posting requires age {minimum}+, candidate is {age}")
                return _check("age", "pass", s, f"posting requires age {minimum}+")
    return _check("age", "n/a")


def posting_type(job: dict, text: str) -> str:
    title = job["role"]
    if INTERN_TITLE.search(title) or job.get("list_type") == "internship-list":
        return "internship"
    head = text[:2500]
    if re.search(r"\bpart[- ]time\b", title, re.I):
        return "part-time"
    if re.search(r"\b(this|our|the) (\w+ )?(internship|co-?op)\b|\binternship program\b", head, re.I):
        return "internship"
    if re.search(r"\bpart[- ]time\b", head, re.I) and not re.search(r"\bfull[- ]time\b", head, re.I):
        return "part-time"
    return "full-time"


def check_job_type(job: dict, text: str, values: dict) -> dict:
    wanted = values["job-type"]
    kind = posting_type(job, text)
    if wanted == kind:
        return _check("job-type", "pass", job["role"], f"posting is {kind}")
    if wanted == "part-time" and kind == "internship" and re.search(r"\bpart[- ]time\b", text, re.I):
        return _check("job-type", "pass", job["role"], "part-time internship")
    if wanted == "part-time" and kind == "full-time" and not re.search(r"\bfull[- ]time\b", text, re.I):
        return _check("job-type", "review", job["role"], "posting does not say whether it is part-time")
    return _check("job-type", "fail", job["role"], f"posting is a {kind} role, candidate wants {wanted}")


DEGREE_WORDS = {
    3: r"\b(ph\.?\s?d\.?|doctoral|doctorate)\b",
    2: r"\b(master'?s|m\.s\.|\bms\b|m\.eng|mba|graduate (students?|degree|program)|advanced degree)\b",
    1: r"\b(bachelor'?s|b\.s\.|b\.a\.|\bbs\b|\bba\b|undergraduate|undergrad|college students?|university students?|4-year (degree|university))\b",
    0: r"\b(high school|ged|secondary school)\b",
}
DEGREE_CONTEXT = re.compile(r"\b(degree|pursuing|enrolled|students?|candidates?|program|required|currently|completed|holds?|working towards|toward)\b", re.I)


REQ_CUE = re.compile(r"\b(must|required|requirements?|pursuing|currently enrolled|enrolled in|eligib\w+|open to|seeking|looking for|candidates? (should|will)|you (are|have))\b", re.I)


def check_education(req: list[str], job: dict, values: dict) -> dict:
    have = EDUCATION_LEVEL[values["education"]]
    required_levels = []
    for s in req:
        if not DEGREE_CONTEXT.search(s):
            continue
        if not (s in job.get("_required_lines", set()) or REQ_CUE.search(s)):
            continue
        levels = [lvl for lvl, pat in DEGREE_WORDS.items() if re.search(pat, s, re.I)]
        if not levels:
            continue
        if re.search(r"\bor (equivalent|related) (practical |work )?experience\b", s, re.I):
            continue
        required_levels.append((min(levels), s))
    if not required_levels:
        return _check("education", "n/a")
    need, sentence = min(required_levels, key=lambda x: x[0])
    names = {v: k for k, v in EDUCATION_LEVEL.items()}
    if have < need:
        return _check("education", "fail", sentence, f"posting requires {names[need]} level or higher, candidate is {values['education']}")
    return _check("education", "pass", sentence, f"posting requires {names[need]} level")


def check_industry(job: dict, text: str, values: dict) -> dict:
    terms = industry_terms(values["industry"])
    head = f"{job['role']} {job['company']} {job.get('category') or ''}"
    if keyword_hits(terms, head) or keyword_hits(terms, text[:4000]):
        return _check("industry", "pass", head, f"mentions {values['industry']}")
    return _check("industry", "review", head, f"posting never names {values['industry']}; decide whether this role is in or adjacent to that industry")


HARDWARE_GENDER = re.compile(r"\b(male|female)\b[^.]{0,25}\b(connectors?|plugs?|headers?|pins?|threads?|adapters?|ends?|jacks?|sockets?)\b", re.I)


def _restriction_sentences(allsent: list[str], group_pat: str) -> list[tuple[str, bool]]:
    out = []
    for s in allsent:
        if EEO_NOISE.search(s) or HARDWARE_GENDER.search(s) or not re.search(group_pat, s, re.I) or not RESTRICT.search(s):
            continue
        out.append((s, bool(STRONG_RESTRICT.search(s))))
    return out


def check_group(field: str, allsent: list[str], values: dict, groups: dict[str, str], extra: str | None = None) -> dict:
    candidate_value = values[field]
    any_group = "|".join(groups.values()) + (f"|{extra}" if extra else "")
    hits = _restriction_sentences(allsent, any_group)
    if not hits:
        return _check(field, "n/a")
    sentence, strong = hits[0]
    posting_groups = {g for g, pat in groups.items() if re.search(pat, sentence, re.I)}
    if extra and re.search(extra, sentence, re.I):
        posting_groups |= URM_GROUPS
    if candidate_value == PNTS:
        return _check(field, "review", sentence, f"posting may be limited to certain groups; candidate chose {PNTS}")
    mine = candidate_groups(candidate_value, groups)
    if mine & posting_groups:
        return _check(field, "pass", sentence, f"candidate ({candidate_value}) is in the group the posting names")
    if strong:
        return _check(field, "fail", sentence, f"posting is limited to a group the candidate ({candidate_value}) is not in")
    return _check(field, "review", sentence, "posting mentions a group restriction; confirm whether it is a hard requirement")


CLEARANCE = re.compile(r"\b(security clearance|secret clearance|ts/sci|top secret|active clearance|obtain (a |and maintain )?(security )?clearance|clearance (is )?required)\b", re.I)
US_CITIZEN_REQ = re.compile(r"\b(u\.?\s?s\.?|united states|american)\s+citizen(ship)?\b.{0,40}\b(required|only|must|needed)\b|\bmust (be|hold) (a |an )?(u\.?\s?s\.?|united states|american) citizen|\brequires? (u\.?\s?s\.?|united states) citizenship|\bcitizenship (is )?required", re.I)
US_PERSON = re.compile(r"\b(u\.?\s?s\.? persons?|itar|export administration regulations|export[- ]control(led)?|deemed export)\b", re.I)
PR_OK = re.compile(r"\b(u\.?\s?s\.? citizens?|citizenship)\b[^.]{0,30}\bpermanent residen\w+|green card", re.I)
NO_CLEARANCE = re.compile(r"\b(no|not|without)\b[^.]{0,25}\bclearance", re.I)
NO_SPONSOR = re.compile(r"\b(not|no|unable to|cannot|can't|won't|will not|does not|do not|without)\b[^.]{0,60}\bsponsor", re.I)
FUTURE = re.compile(r"(now|currently) (or|and|and/or) (in the future|at any point)|at any time|future sponsorship", re.I)
SPONSOR_YES = re.compile(r"\b(will|can|able to|happy to|do) sponsor\b|\bsponsorship (is )?(available|provided|offered)\b|\bvisa sponsorship: yes\b", re.I)
# Job sites (Jobright) add the company's H1B history to every page; it is not the employer's sponsorship rule.
H1B_NOTE = re.compile(r"track record of offering H-?1B|does not guarantee sponsorship", re.I)


def check_citizen(allsent: list[str], job: dict, values: dict) -> dict:
    mine = set(values["citizen"])
    us_citizen = any(is_us(c) for c in mine)
    for s in allsent:
        if EEO_NOISE.search(s):
            continue
        if PR_OK.search(s) or US_PERSON.search(s):
            continue  # citizens OR permanent residents: the visa check handles these
        if US_CITIZEN_REQ.search(s) or (CLEARANCE.search(s) and not NO_CLEARANCE.search(s)):
            if us_citizen:
                return _check("citizen", "pass", s, "posting requires US citizenship")
            return _check("citizen", "fail", s, "posting requires US citizenship (security clearances require it too)")
        m = re.search(r"\bmust be (?:a |an )?([A-Z][a-z]+(?: [A-Z][a-z]+)?) citizen|\bcitizens? of ([A-Z][a-zA-Z ]+?)(?: only| are eligible| is required|[.,;])", s)
        if m and RESTRICT.search(s):
            name = (m.group(1) or m.group(2) or "").strip()
            # "Canadian" and "Canada" share their first four letters; any other wording is the agent's call.
            if any(name[:4].lower() == c[:4].lower() for c in mine):
                return _check("citizen", "pass", s, f"posting requires {name} citizenship")
            return _check("citizen", "review", s, f"posting requires {name} citizenship; candidate holds {', '.join(sorted(mine))}. Decide whether that is one of them")
    return _check("citizen", "n/a")


def check_visa(allsent: list[str], job: dict, values: dict) -> dict:
    visa = values["US visa status"]
    for s in allsent:
        if (EEO_NOISE.search(s) and not re.search(r"sponsor", s, re.I)) or H1B_NOTE.search(s):
            continue
        if US_PERSON.search(s) or PR_OK.search(s):
            if visa in ("US citizen", "US permanent resident"):
                return _check("US visa status", "pass", s, "US citizens and permanent residents qualify")
            return _check("US visa status", "fail", s, f"posting is limited to US citizens or permanent residents (US persons), candidate is {visa}")
        if US_CITIZEN_REQ.search(s) or (CLEARANCE.search(s) and not NO_CLEARANCE.search(s)):
            if visa == "US citizen":
                return _check("US visa status", "pass", s, "US citizens qualify")
            return _check("US visa status", "fail", s, f"posting requires US citizenship, candidate is {visa}")
        if SPONSOR_YES.search(s):
            return _check("US visa status", "pass", s, "employer sponsors visas")
        if NO_SPONSOR.search(s):
            if visa in ("US citizen", "US permanent resident"):
                return _check("US visa status", "pass", s, "no sponsorship needed")
            if visa == "H1B visa":
                return _check("US visa status", "fail", s, "H1B holders need the new employer to sponsor a transfer")
            if FUTURE.search(s):
                return _check("US visa status", "fail", s, "F1 students need sponsorship after OPT, and the posting rules out future sponsorship")
            return _check("US visa status", "review", s, "F1 students may work through CPT/OPT without sponsorship; confirm the posting allows it")
    # Job-list flag fails (🇺🇸, 🎓, and 🛂 for H1B) are applied earlier by scrape_jobs.list_flag_verdict in `queue`.
    if "no_sponsorship" in job.get("list_flags", []) and visa == "F1 visa":
        return _check("US visa status", "review", "Job list marks this role 🛂 Does NOT offer sponsorship", "F1 students may still qualify through CPT/OPT")
    return _check("US visa status", "n/a")


def check_veteran(allsent: list[str], values: dict) -> dict:
    pat = r"\b(open|available|limited|restricted) (only )?to (military )?veterans|\bmust be a (military )?veteran|\bveterans? only\b|\btransitioning service members?\b|\bskillbridge\b"
    for s in allsent:
        if EEO_NOISE.search(s):
            continue
        if re.search(pat, s, re.I):
            if values["veteran"] == "yes":
                return _check("veteran", "pass", s, "candidate is a veteran")
            return _check("veteran", "fail", s, "posting is limited to veterans")
    return _check("veteran", "n/a")


LOCATION_RESTRICT = [
    r"\b(?:must|need to|required to|should)\s+(?:currently\s+)?(?:reside|live|be located|be based|be a resident|be physically located)\s+(?:in|within)\s+([^.;:]+)",
    r"\b(?:open|available)\s+(?:only\s+)?to\s+(?:candidates|applicants|residents|students|individuals)\s+(?:who\s+(?:live|reside)\s+|located\s+|based\s+|residing\s+)?(?:in|of|within)\s+([^.;:]+)",
    r"\bremote\s+(?:position\s+|role\s+|work\s+)?(?:within|in)\s+(?:the\s+)?([^.;:(]+?)\s+only\b",
    r"\b(?:residents|students)\s+of\s+([^.;:]+?)\s+only\b",
]


# shortcut: common countries only, and a bare city ("London") is not recognized; the agent catches those in review.
COUNTRY_ALIASES = {"uk": "united kingdom", "u.k.": "united kingdom", "england": "united kingdom", "scotland": "united kingdom",
                   "wales": "united kingdom", "great britain": "united kingdom", "korea": "south korea", "uae": "united arab emirates"}
FOREIGN_COUNTRIES = ("united kingdom", "canada", "ireland", "germany", "france", "netherlands", "switzerland", "spain", "italy", "portugal",
                     "belgium", "austria", "poland", "sweden", "denmark", "norway", "finland", "israel", "india", "china", "japan",
                     "south korea", "singapore", "hong kong", "taiwan", "australia", "new zealand", "mexico", "brazil", "united arab emirates")
FOREIGN_PLACE = re.compile(r"(?<![\w.])(?<!new )(" + "|".join(re.escape(c) for c in (*FOREIGN_COUNTRIES, *COUNTRY_ALIASES)) + r")(?![\w])", re.I)


def check_work_country(job: dict, values: dict) -> dict:
    """Fail a job listed only in countries the candidate is not a citizen of. Places with no recognized country pass."""
    allowed = {COUNTRY_ALIASES.get(c.strip().lower(), c.strip().lower()) for c in values["citizen"]}
    foreign = []
    for place in job["locations"]:
        m = FOREIGN_PLACE.search(place.rsplit(",", 1)[-1])   # the last part only: Poland, OH and Mexico, MO are in the US
        name = COUNTRY_ALIASES.get(m.group(1).lower(), m.group(1).lower()) if m else None
        if name is None or name in allowed:
            return _check("work-country", "pass")
        foreign.append(place)
    if not foreign:
        return _check("work-country", "n/a")
    return _check("work-country", "fail", "; ".join(foreign), f"candidate is a citizen of {', '.join(values['citizen'])}, and no location is in a country they can work in")


def check_location(allsent: list[str], values: dict) -> dict:
    mine = values["location"]
    my_names = set()   # matched case-insensitively
    my_codes = set()   # short codes matched case-sensitively ("IN", "OR" and "us" are also words)
    for loc in mine:
        my_names |= {loc["city"].lower(), loc["country"].lower()}
        if len(loc["state"]) <= 3:
            my_codes.add(loc["state"].upper())
        else:
            my_names.add(loc["state"].lower())
        if is_us(loc["country"]):
            my_names |= {"united states", "u.s.", "u.s.a.", "america"}
            my_codes |= {"US", "USA"}
    for s in allsent:
        if EEO_NOISE.search(s):
            continue
        if re.search(r"commut\w+ distance|within \d+ miles", s, re.I):
            return _check("location", "review", s, "posting asks for candidates near an office; compare with the candidate's locations")
        for pat in LOCATION_RESTRICT:
            m = re.search(pat, s, re.I)
            if not m:
                continue
            place_orig = m.group(1)
            place = place_orig.lower()
            if any(re.search(r"(?<![a-z])" + re.escape(n) + r"(?![a-z])", place) for n in my_names if n) or \
                    any(re.search(r"(?<![A-Za-z])" + re.escape(c) + r"(?![A-Za-z])", place_orig) for c in my_codes):
                return _check("location", "pass", s, "candidate lives in the required area")
            return _check("location", "review", s, f"posting limits where candidates may live; candidate locations: {'; '.join(', '.join(l.values()) for l in mine)}")
    return _check("location", "n/a")


def check_work_setting(job: dict, text: str, values: dict) -> dict:
    wanted = values["work-setting"]
    if wanted == "both":
        return _check("work-setting", "pass", "", "candidate is open to online and in-person work")
    locs = job["locations"]
    remote_listed = any(is_remote(l) for l in locs)
    onsite_listed = any(not is_remote(p) for l in locs for p in split_location_field(l) if format_single_location(p))
    head = text[:5000]
    says_remote = re.search(r"\b(fully remote|100% remote|remote position|remote role|remote-first|work (from home|remotely)|this (role|position|internship) is remote|remote (eligible|friendly|option))\b", head, re.I)
    says_not_remote = re.search(r"\b(not (a )?remote|no remote|non-remote|remote work is not|in[- ]office|on[- ]?site|in[- ]person)\b", head, re.I)
    says_hybrid = re.search(r"\bhybrid\b", head, re.I)
    if wanted == "online":
        if remote_listed or (says_remote and not says_not_remote):
            return _check("work-setting", "pass", (says_remote.group(0) if says_remote else "Remote listed"), "remote work available")
        evidence = says_not_remote.group(0) if says_not_remote else (says_hybrid.group(0) if says_hybrid else f"Location: {job['location']}")
        return _check("work-setting", "fail", evidence, "role is on-site or hybrid; candidate wants online only")
    # in-person
    if remote_listed and not onsite_listed and not says_hybrid:
        return _check("work-setting", "fail", "Remote", "role is remote only; candidate wants in-person")
    return _check("work-setting", "pass", f"Location: {job['location']}", "on-site or hybrid role")


GRADUATION = [
    r"\b(?:graduat\w+|grad date|class of|degree completion|degree conferral|conferral date)\b[^.]{0,80}?\b(20\d\d)\b",
    r"\b(?:rising|current)\s+(freshm[ae]n|sophomores?|juniors?|seniors?|second[- ]years?|third[- ]years?|final[- ]years?)\b",
    r"\b(freshm[ae]n|sophomores?|juniors?|seniors?|first[- ]year|second[- ]year|penultimate[- ]year|final[- ]year)\s+(?:students?|only|standing|or above|or higher|undergraduates?|year)\b",
    r"\b(junior|senior|sophomore|freshman)s?\s+(?:or|and)\s+(junior|senior|sophomore)s?\b",
    r"\bat least one (?:quarter|semester|term|trimester|year)\b[^.]{0,60}\bremaining\b",
    r"\breturn(?:ing)? to (?:school|university|your studies)\b",
]
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"], 1)}
MONTH_YEAR = re.compile(r"\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|spring|summer|fall|autumn|winter)\.?\s+(20\d\d)\b", re.I)
SEASON_MONTH = {"spring": 5, "summer": 8, "fall": 12, "autumn": 12, "winter": 12}


def _month_index(word: str) -> int:
    w = word.lower().rstrip(".")
    if w in SEASON_MONTH:
        return SEASON_MONTH[w]
    return next(i for name, i in MONTHS.items() if name.startswith(w[:3]))


def candidate_graduation(extra_info: str) -> tuple[int, int] | None:
    """(year, month) of graduation from Additional User Information, e.g. 'graduating May 2029' or 'Class of 2028'."""
    if not extra_info:
        return None
    m = re.search(r"\bgraduat\w*[^.]{0,30}?" + MONTH_YEAR.pattern, extra_info, re.I)
    if m:
        my = MONTH_YEAR.search(m.group(0))
        return int(my.group(2)), _month_index(my.group(1))
    m = re.search(r"\b(?:class of|graduat\w*(?: in)?)\s+(20\d\d)\b", extra_info, re.I)
    if m:
        return int(m.group(1)), 5  # no month given: assume a spring (May) graduation
    return None


def check_graduation(req: list[str], grad: tuple[int, int] | None) -> dict:
    for s in req:
        for pat in GRADUATION:
            if not re.search(pat, s, re.I):
                continue
            dates = [(int(y), _month_index(mo)) for mo, y in MONTH_YEAR.findall(s)]
            if grad and len(dates) == 2 and re.search(r"\b(between|from|through|to|and)\b|-", s, re.I):
                lo, hi = sorted(dates)
                if lo <= grad <= hi:
                    return _check("graduation", "pass", s, f"candidate graduates {grad[1]}/{grad[0]}, inside the window")
                return _check("graduation", "fail", s, f"candidate graduates {grad[1]}/{grad[0]}, outside {lo[1]}/{lo[0]} to {hi[1]}/{hi[0]}")
            where = "compare with graduation-date in candidate.md" if grad else "candidate.md has no graduation date, so treat as eligible unless the posting clearly excludes the candidate"
            return _check("graduation", "review", s, f"posting limits graduation date or class standing; {where}")
    return _check("graduation", "n/a")


def evaluate(job: dict, values: dict, grad: tuple[int, int] | None = None) -> dict:
    text = job["posting"]["text"]
    sections = split_sections(text)
    preferred_lower = {p.lower() for p in sections["preferred"]}
    allsent = sentences(text)
    req = [s for s in allsent if s.lower() not in preferred_lower and not any(s.lower() in p for p in preferred_lower)]
    job["_required_lines"] = set() if sections["fallback"] else {s for line in sections["required"] for s in sentences(line)}
    checks = [
        check_age(req, values),
        check_job_type(job, text, values),
        check_education(req, job, values),
        check_industry(job, text, values),
        check_group("gender", allsent, values, GENDER_GROUPS),
        check_group("race", allsent, values, RACE_GROUPS, extra=URM),
        check_citizen(allsent, job, values),
        check_visa(allsent, job, values),
        check_veteran(allsent, values),
        check_location(allsent, values),
        check_work_country(job, values),
        check_work_setting(job, text, values),
        check_graduation(req, grad),
    ]
    job.pop("_required_lines", None)
    if any(c["result"] == "fail" for c in checks):
        verdict = "ineligible"
    elif any(c["result"] == "review" for c in checks):
        verdict = "needs_review"
    else:
        verdict = "eligible"
    return {"verdict": verdict, "checks": checks, "decided_by": "script"}


def cmd_run(_: argparse.Namespace) -> None:
    log = load_log()
    values = load_valid(CANDIDATE_PATH)
    extra = ((log.get("inputs", {}).get("system_instructions") or {}).get("sections") or {}).get("Additional User Information", "")
    month, _, year = workspace.read_fields(CANDIDATE_PATH).get("graduation-date", "").partition("/")
    grad = candidate_graduation(extra) or ((int(year), int(month)) if year.isdigit() and month.isdigit() else None)
    tally = {"eligible": 0, "ineligible": 0, "needs_review": 0}
    reviews = []
    for job in log["jobs"].values():
        if job["status"] != "fetched" or not (job.get("posting") or {}).get("text"):
            continue
        result = evaluate(job, values, grad)
        job["eligibility"] = result
        tally[result["verdict"]] += 1
        fails = [c for c in result["checks"] if c["result"] == "fail"]
        note = "; ".join(f"{c['field']}: {c['rule']}" for c in fails) if fails else ""
        set_status(job, result["verdict"], note)
        if result["verdict"] == "needs_review":
            reviews.append(job)
    add_step(log, "check_eligibility", **tally, candidate_graduation=grad, needs_review_ids=[j["id"] for j in reviews])
    save_log(log)
    print(f"Eligible: {tally['eligible']}  Ineligible: {tally['ineligible']}  Needs review: {tally['needs_review']}")
    if reviews:
        print("\nReview each job below, then record a verdict with `decide` (use --file for many):")
        for job in reviews:
            print(f"\n{job['id']}  {job['company']} | {job['role']} | {job['location']}")
            for c in job["eligibility"]["checks"]:
                if c["result"] == "review":
                    print(f"  [{c['field']}] {c['rule']}")
                    if c["evidence"]:
                        print(f"     evidence: \"{c['evidence']}\"")


def cmd_decide(args: argparse.Namespace) -> None:
    log = load_log()
    if args.file:
        decisions = json.loads(Path(args.file).read_text(encoding="utf-8"))
    else:
        decisions = [{"job": args.job, "verdict": args.verdict, "reason": args.reason}]
    done, missing = [], []
    for d in decisions:
        job = log["jobs"].get(d.get("job"))
        verdict = d.get("verdict")
        if not job or verdict not in ("eligible", "ineligible"):
            missing.append(d.get("job"))
            continue
        elig = job.setdefault("eligibility", {"checks": []})
        elig.update(verdict=verdict, decided_by="agent", agent_reason=d.get("reason", ""))
        set_status(job, verdict, f"agent: {d.get('reason', '')}")
        done.append({"job": job["id"], "verdict": verdict, "reason": d.get("reason", "")})
    add_step(log, "agent_eligibility_decisions", decisions=done, unknown=missing)
    save_log(log)
    print(f"Recorded {len(done)} decisions." + (f" Unknown job ids or verdicts: {missing}" if missing else ""))
    left = [j["id"] for j in log["jobs"].values() if j["status"] == "needs_review"]
    print(f"Still needs review: {len(left)}" + (f" -> {', '.join(left)}" if left else ""))


def main() -> None:
    setup_stdout()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run")
    p = sub.add_parser("decide")
    p.add_argument("--job")
    p.add_argument("--verdict", choices=["eligible", "ineligible"])
    p.add_argument("--reason", default="")
    p.add_argument("--file")
    args = parser.parse_args()
    if args.cmd == "decide" and not args.file and not (args.job and args.verdict):
        parser.error("decide needs --job and --verdict, or --file")
    {"run": cmd_run, "decide": cmd_decide}[args.cmd](args)


if __name__ == "__main__":
    main()
