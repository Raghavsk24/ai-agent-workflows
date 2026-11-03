"""Collect job listings and posting text into today's run log.

Subcommands (run in this order):
    listings  Scrape the job-lists sources from candidate.md (or --sources URL ...).
    add       Add listings the agent found itself (web search, connector, browser) from a JSON file.
    queue     Drop listings seen in earlier runs, apply cheap filters, rank the rest, queue the top N.
    fetch     Download full posting text for queued jobs. Prints the ones the agent must fetch itself.
    ingest    Load posting text the agent saved as <job_id>.txt files (or mark jobs unreadable).
    status    Print where every job in today's log stands.

Examples:
    python scripts/find_jobs/scrape_jobs.py listings
    python scripts/find_jobs/scrape_jobs.py add --file working/found.json
    python scripts/find_jobs/scrape_jobs.py queue --max-age 30 --max-postings 40 --target-roles "software engineer; machine learning"
    python scripts/find_jobs/scrape_jobs.py fetch
    python scripts/find_jobs/scrape_jobs.py ingest --dir <work dir printed by fetch>
    python scripts/find_jobs/scrape_jobs.py ingest --failed 3f2a9c1b7e --reason "page needs login"
"""
from __future__ import annotations

import argparse
import datetime as dt
import html as htmllib
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

from common import (
    CANDIDATE_PATH,
    DEFAULT_MAX_AGE_DAYS,
    DEFAULT_MAX_POSTINGS,
    LOGIN_WALLED,
    SKILL_DIR,
    FetchError,
    add_step,
    clean_url,
    format_locations,
    html_to_text,
    http_get,
    is_remote,
    job_id,
    load_log,
    normalize_ws,
    previous_logs,
    run_date,
    save_log,
    set_status,
    setup_stdout,
    split_location_field,
    split_sections,
    work_dir,
    workspace,
)
from validate_inputs import load_valid

NETWORK_FAILS_BEFORE_GIVING_UP = 3   # three straight network refusals means the shell has no route to job sites
MIN_POSTING_CHARS = 400              # real postings run 2,000+ characters; under 400 is a JS shell or an error page
CLOSED_PAGE = re.compile(r"job is (currently )?(unposted|no longer available|closed)|no longer accepting applications|"
                         r"position has been filled|job (posting )?(was )?not found", re.I)
WORKDAY_MAX_LISTINGS = 200           # Workday pages 20 at a time; 200 covers a large company's open intern roles

FLAG_EMOJI = {"🛂": "no_sponsorship", "🇺🇸": "us_citizenship_required", "🎓": "advanced_degree_required", "🔒": "closed"}
INTERN_TITLE = re.compile(r"\b(intern|interns|internships?|co-?op|apprentice(ship)?|summer (analyst|associate|student)|student (researcher|engineer|developer))\b|\bsummer 20\d\d\b", re.I)
PARTTIME_TITLE = re.compile(r"\bpart[- ]time\b", re.I)
SENIOR_TITLE = re.compile(r"\b(senior|sr\.?|staff|principal|lead|manager|director|head of|vp|new grad|graduate program|ii|iii|iv)\b", re.I)


# ---------------------------------------------------------------------------
# Job records
# ---------------------------------------------------------------------------

def upsert_job(log: dict, *, company: str, role: str, url: str, locations: list[str], source: str,
               age_days: int | None = None, posted_date: str | None = None, flags: list[str] | None = None,
               category: str | None = None, list_type: str | None = None, text: str | None = None,
               fetched_by: str | None = None) -> str:
    jid = job_id(url)
    day = run_date()
    if posted_date is None and age_days is not None:
        posted_date = (day - dt.timedelta(days=int(age_days))).isoformat()
    if posted_date and age_days is None:
        age_days = (day - dt.date.fromisoformat(posted_date[:10])).days
    job = log["jobs"].get(jid)
    if job is None:
        job = {
            "id": jid,
            "company": company.strip(),
            "role": role.strip(),
            "url": clean_url(url),
            "locations": locations,
            "location": format_locations(locations),
            "posted_date": posted_date[:10] if posted_date else None,
            "age_days": age_days,
            "source": source,
            "category": category,
            "list_type": list_type,
            "list_flags": sorted(set(flags or [])),
            "posting": None,
        }
        log["jobs"][jid] = job
        set_status(job, "listed", f"from {source}")
    else:
        job["list_flags"] = sorted(set(job.get("list_flags", [])) | set(flags or []))
    if text and not job.get("posting"):
        job["posting"] = posting_record(text, fetched_by or "script")
    return jid


def posting_record(text: str, fetched_by: str) -> dict:
    return {"text": text, "chars": len(text), "fetched_by": fetched_by, "fetched_at": run_date().isoformat()}


def posting_header(title: str, company: str, locations: list[str]) -> str:
    return f"Title: {title}\nCompany: {company}\nLocation: {'; '.join(locations) or 'N/A'}\n\n"


# Posting text from each board's API record, shared by the listing scrapers and fetch_posting.
def greenhouse_text(job: dict) -> str:
    return html_to_text(htmllib.unescape(job.get("content", "")))


def lever_text(job: dict) -> str:
    parts = [job.get("descriptionPlain", "")]
    for block in job.get("lists", []):
        parts += [block.get("text", ""), html_to_text(block.get("content", ""))]
    parts.append(job.get("additionalPlain", ""))
    return normalize_ws("\n".join(parts))


def ashby_text(job: dict) -> str:
    return job.get("descriptionPlain") or html_to_text(job.get("descriptionHtml", ""))


def jsonld_postings(page: str):
    """JobPosting objects from a page's JSON-LD blocks."""
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', page, re.S | re.I):
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        items = data if isinstance(data, list) else data.get("@graph", [data]) if isinstance(data, dict) else []
        yield from (i for i in items if isinstance(i, dict) and i.get("@type") == "JobPosting")


# ---------------------------------------------------------------------------
# Source parsers
# ---------------------------------------------------------------------------

def parse_age(text: str) -> int | None:
    """'0d', '3d', '2mo', 'Oct 21', 'Oct 21, 2026', '2026-10-21', 'Posted 3 Days Ago', 'Posted Today'."""
    t = (text or "").strip()
    if not t:
        return None
    m = re.fullmatch(r"(\d+)\s*(d|w|mo)", t, re.I)
    if m:
        return int(m.group(1)) * {"d": 1, "w": 7, "mo": 30}[m.group(2).lower()]
    if re.search(r"today|just posted", t, re.I):
        return 0
    if re.search(r"yesterday", t, re.I):
        return 1
    m = re.search(r"(\d+)\+?\s*days?\s*ago", t, re.I)
    if m:
        return int(m.group(1))
    day = run_date()
    for fmt in ("%Y-%m-%d", "%b %d, %Y", "%B %d, %Y", "%b %d %Y", "%m/%d/%Y"):
        try:
            return (day - dt.datetime.strptime(t[:20].strip(), fmt).date()).days
        except ValueError:
            pass
    for fmt in ("%b %d", "%B %d"):
        try:
            parsed = dt.datetime.strptime(t, fmt).date().replace(year=day.year)
            if parsed > day:
                parsed = parsed.replace(year=day.year - 1)
            return (day - parsed).days
        except ValueError:
            pass
    return None


def github_raw_candidates(url: str) -> list[str]:
    parts = urlparse(url)
    segs = [s for s in parts.path.split("/") if s]
    if parts.netloc == "raw.githubusercontent.com":
        return [url]
    if len(segs) < 2:
        return []
    owner, repo = segs[0], segs[1]
    if len(segs) >= 4 and segs[2] in ("blob", "tree"):
        branch = segs[3]
        path = "/".join(segs[4:]) or "README.md"
        if not path.lower().endswith(".md"):
            path = path.rstrip("/") + "/README.md"
        return [f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{path}"]
    return [f"https://raw.githubusercontent.com/{owner}/{repo}/{b}/README.md" for b in ("dev", "main", "master")]


def _cell_flags(text: str) -> list[str]:
    return [flag for emoji, flag in FLAG_EMOJI.items() if emoji in text]


def _strip_emoji(text: str) -> str:
    text = re.sub(r"[\U0001F000-\U0001FAFF☀-➿️‍]", "", text)
    return re.sub(r"\s+", " ", text).strip(" |")


def _pick_link(cell_html: str) -> str | None:
    hrefs = re.findall(r'href="([^"]+)"', cell_html) + re.findall(r"\]\((https?://[^)\s]+)\)", cell_html)
    hrefs = [htmllib.unescape(h) for h in hrefs if h.startswith("http")]
    direct = [h for h in hrefs if "simplify.jobs" not in h]
    return (direct or hrefs or [None])[0]


def _locations_from_cell(cell_html: str) -> list[str]:
    details = re.search(r"</summary>(.*?)</details>", cell_html, re.S | re.I)
    body = details.group(1) if details else cell_html
    body = re.sub(r"<br\s*/?>|</br>", "\n", body, flags=re.I)
    body = re.sub(r"<[^>]+>", "", body)
    body = htmllib.unescape(body)
    return [_strip_emoji(p) for p in body.split("\n") if _strip_emoji(p)]


COLUMN_ALIASES = {
    "company": ("company", "employer", "organization"),
    "role": ("role", "position", "title", "job"),
    "location": ("location", "locations", "office"),
    "link": ("application", "apply", "link", "url", "posting"),
    "age": ("age", "date posted", "posted", "date", "added"),
}


def _map_columns(headers: list[str]) -> dict[str, int]:
    mapping: dict[str, int] = {}
    for idx, header in enumerate(h.lower().strip() for h in headers):
        for key, names in COLUMN_ALIASES.items():
            if key not in mapping and any(header.startswith(n) for n in names):
                mapping[key] = idx
                break
    if "link" not in mapping and "role" in mapping:
        mapping["link"] = mapping["role"]  # some lists (Jobright) link the job title instead of an Apply column
    return mapping


def parse_readme_tables(text: str) -> list[dict]:
    """Rows from HTML tables (SimplifyJobs style) and markdown pipe tables in a GitHub job list."""
    rows: list[dict] = []
    title = re.search(r"^\s*#\s+(.+)$", text, re.M)
    title_text = title.group(1) if title else ""
    list_type = "internship-list" if re.search(r"intern", title_text, re.I) else ("new-grad-list" if re.search(r"new[- ]grad", title_text, re.I) else None)

    # HTML tables
    for tm in re.finditer(r"<table>(.*?)</table>", text, re.S | re.I):
        before = text[: tm.start()]
        heads = re.findall(r"^#{2,3}\s+(.+)$", before, re.M)
        category = _strip_emoji(heads[-1]) if heads else None
        table = tm.group(1)
        headers = [re.sub(r"<[^>]+>", "", h).strip() for h in re.findall(r"<th[^>]*>(.*?)</th>", table, re.S | re.I)]
        cols = _map_columns(headers)
        if not {"company", "role", "link"} <= cols.keys():
            continue
        last_company = ""
        for tr in re.findall(r"<tr>(.*?)</tr>", table, re.S | re.I):
            cells = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S | re.I)
            if len(cells) < len(cols):
                continue
            rows.append(_row_from_cells(cells, cols, category, list_type, last_company))
            last_company = rows[-1]["company"]

    # Markdown pipe tables
    lines = text.split("\n")
    i = 0
    while i < len(lines) - 2:
        line = lines[i].strip()
        if line.startswith("|") and re.match(r"^\|?\s*:?-{3,}", lines[i + 1].strip()):
            headers = [h.strip() for h in line.strip("|").split("|")]
            cols = _map_columns([re.sub(r"[*_]", "", h) for h in headers])
            heads = re.findall(r"^#{2,3}\s+(.+)$", "\n".join(lines[:i]), re.M)
            category = _strip_emoji(heads[-1]) if heads else None
            i += 2
            last_company = ""
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if {"company", "role", "link"} <= cols.keys() and len(cells) >= len(cols):
                    rows.append(_row_from_cells(cells, cols, category, list_type, last_company))
                    last_company = rows[-1]["company"]
                i += 1
            continue
        i += 1
    return [r for r in rows if r.get("url")]


def _row_from_cells(cells: list[str], cols: dict[str, int], category: str | None, list_type: str | None, last_company: str) -> dict:
    def cell(key: str) -> str:
        return cells[cols[key]] if key in cols and cols[key] < len(cells) else ""

    company_raw = cell("company")
    company_text = _strip_emoji(htmllib.unescape(re.sub(r"<[^>]+>|\*\*|\[|\]\([^)]*\)", "", company_raw)))
    if company_text in ("↳", "") or "↳" in company_raw:
        company_text = last_company
    role_raw = cell("role")
    link_raw = cell("link")
    flags = _cell_flags(company_raw + role_raw + link_raw)
    role = _strip_emoji(htmllib.unescape(re.sub(r"<[^>]+>|\*\*|\[|\]\([^)]*\)", "", role_raw)))
    return {
        "company": company_text,
        "role": role,
        "locations": _locations_from_cell(cell("location")),
        "url": _pick_link(link_raw),
        "age_days": parse_age(re.sub(r"<[^>]+>", "", cell("age"))),
        "flags": flags,
        "category": category,
        "list_type": list_type,
    }


def scrape_github(url: str) -> list[dict]:
    last_error: FetchError | None = None
    for raw in github_raw_candidates(url):
        try:
            return parse_readme_tables(http_get(raw))
        except FetchError as exc:
            last_error = exc
            if exc.kind != "not_found":
                break
    raise last_error or FetchError("not_found", f"no README found for {url}")


def scrape_greenhouse(token: str) -> list[dict]:
    data = json.loads(http_get(f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true", accept_json=True))
    try:
        company = json.loads(http_get(f"https://boards-api.greenhouse.io/v1/boards/{token}", accept_json=True)).get("name") or token
    except FetchError:
        company = token.replace("-", " ").title()
    rows = []
    for job in data.get("jobs", []):
        locs = split_location_field((job.get("location") or {}).get("name", ""))
        text = posting_header(job["title"], company, locs) + greenhouse_text(job)
        rows.append({"company": company, "role": job["title"], "locations": locs, "url": job["absolute_url"],
                     "posted_date": (job.get("first_published") or job.get("updated_at") or "")[:10] or None, "text": text})
    return rows


def scrape_lever(company_slug: str) -> list[dict]:
    data = json.loads(http_get(f"https://api.lever.co/v0/postings/{company_slug}?mode=json", accept_json=True))
    rows = []
    for job in data:
        cats = job.get("categories") or {}
        locs = cats.get("allLocations") or ([cats["location"]] if cats.get("location") else [])
        company = company_slug.replace("-", " ").title()
        text = posting_header(job["text"], company, locs) + lever_text(job)
        posted = dt.datetime.fromtimestamp(job["createdAt"] / 1000).date().isoformat() if job.get("createdAt") else None
        rows.append({"company": company, "role": job["text"], "locations": locs, "url": job["hostedUrl"], "posted_date": posted, "text": text})
    return rows


def scrape_ashby(org: str) -> list[dict]:
    data = json.loads(http_get(f"https://api.ashbyhq.com/posting-api/job-board/{org}?includeCompensation=true", accept_json=True))
    rows = []
    for job in data.get("jobs", []):
        locs = [job.get("location", "")] + [s.get("location", "") for s in job.get("secondaryLocations", []) if isinstance(s, dict)]
        if job.get("isRemote") and not any(is_remote(l) for l in locs):
            locs.append("Remote")
        locs = [l for l in locs if l]
        company = org.replace("-", " ").title()
        text = posting_header(job["title"], company, locs) + ashby_text(job)
        rows.append({"company": company, "role": job["title"], "locations": locs, "url": job["jobUrl"],
                     "posted_date": (job.get("publishedAt") or "")[:10] or None, "text": text})
    return rows


def workday_parts(url: str) -> tuple[str, str, str]:
    parts = urlparse(url)
    host = parts.netloc
    tenant = host.split(".")[0]
    segs = [s for s in parts.path.split("/") if s and not re.fullmatch(r"[a-z]{2}-[A-Z]{2}", s)]
    site = segs[0] if segs else ""
    return host, tenant, site


def scrape_workday(url: str, search: str) -> list[dict]:
    host, tenant, site = workday_parts(url)
    rows = []
    offset = 0
    while offset < WORKDAY_MAX_LISTINGS:
        body = {"appliedFacets": {}, "limit": 20, "offset": offset, "searchText": search}
        data = json.loads(http_get(f"https://{host}/wday/cxs/{tenant}/{site}/jobs", method="POST", json_body=body, accept_json=True))
        postings = data.get("jobPostings", [])
        for p in postings:
            locs = split_location_field(p.get("locationsText", ""))  # "3 Locations" when Workday hides the list
            rows.append({"company": tenant.title(), "role": p.get("title", ""), "locations": locs,
                         "url": f"https://{host}/{site}{p.get('externalPath', '')}", "age_days": parse_age(p.get("postedOn", ""))})
        if len(postings) < 20:
            break
        offset += 20
    return rows


def scrape_generic(url: str) -> list[dict]:
    """JSON-LD JobPosting data or job-looking links on an ordinary careers page."""
    page = http_get(url)
    rows = []
    for item in jsonld_postings(page):
        org = item.get("hiringOrganization") or {}
        locs = []
        for loc in (item.get("jobLocation") if isinstance(item.get("jobLocation"), list) else [item.get("jobLocation") or {}]):
            addr = (loc or {}).get("address") or {}
            if isinstance(addr, dict):
                locs.append(", ".join(x for x in (addr.get("addressLocality"), addr.get("addressRegion"), addr.get("addressCountry")) if isinstance(x, str) and x))
        if item.get("jobLocationType") == "TELECOMMUTE":
            locs.append("Remote")
        text = posting_header(item.get("title", ""), org.get("name", ""), locs) + html_to_text(item.get("description", ""))
        rows.append({"company": org.get("name") or urlparse(url).netloc, "role": item.get("title", ""), "locations": [l for l in locs if l],
                     "url": item.get("url") or url, "posted_date": (item.get("datePosted") or "")[:10] or None, "text": text})
    if rows:
        return rows
    company = re.sub(r"^(www|careers|jobs)\.", "", urlparse(url).netloc).split(".")[0].title()
    seen = set()
    for href, label in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', page, re.S | re.I):
        label = normalize_ws(re.sub(r"<[^>]+>", " ", htmllib.unescape(label)))
        if not (4 <= len(label) <= 120):
            continue
        if not re.search(r"greenhouse\.io|lever\.co|ashbyhq\.com|myworkdayjobs\.com|/jobs?/|/careers?/|/positions?/|/openings?/|gh_jid=", href, re.I):
            continue
        if not re.search(r"intern|engineer|developer|analyst|scientist|designer|manager|associate|research|technician|specialist", label, re.I):
            continue
        full = href if href.startswith("http") else f"{urlparse(url).scheme}://{urlparse(url).netloc}/{href.lstrip('/')}"
        if full in seen:
            continue
        seen.add(full)
        rows.append({"company": company, "role": label, "locations": [], "url": full})
    return rows


NEWSLETTER_POSTS = 5   # shortcut: the newest 5 posts, about a week of daily drops; raise it if users want older ones
APPLY_LABEL = re.compile(r"Apply to\s+(.+?)\s*(?:\(([^)]+)\))?\s*→?", re.I)


def scrape_newsletter(url: str) -> list[dict]:
    """A Direct Consideration archive: each newest post's "Apply to <Company> (<place>) →" links, titled by the heading above "Cohort:"."""
    parts = urlparse(url)
    archive = http_get(url)
    rows = []
    for slug in list(dict.fromkeys(re.findall(r'"(/p/[\w-]+)"', archive)))[:NEWSLETTER_POSTS]:   # the archive lists newest first
        page = http_get(f"{parts.scheme}://{parts.netloc}{slug}")
        posted = re.search(r'"datePublished":"(\d{4}-\d{2}-\d{2})', page)
        body = re.sub(r"<(script|style)\b.*?</\1>", "", page, flags=re.S | re.I)
        body = re.sub(r'<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>',
                      lambda m: f"<br>@@{m.group(1)}@@{re.sub(r'<[^>]+>', '', m.group(2))}<br>", body, flags=re.S | re.I)
        lines = [l for l in (normalize_ws(htmllib.unescape(x)) for x in re.split(r"<[^>]+>", body)) if l]
        for i, line in enumerate(lines):
            link = re.fullmatch(r"@@(\S+)@@(.+)", line)
            label = APPLY_LABEL.fullmatch(link.group(2).strip()) if link else None
            if not label:
                continue
            # A section is a heading, an optional "Cohort:" line and a description, then one or more Apply links.
            j, block = i - 1, []
            while j >= 0 and lines[j].startswith("@@"):
                j -= 1
            while j >= 0 and not lines[j].startswith("@@") and len(block) < 3:
                block.insert(0, lines[j])
                j -= 1
            block = [l for l in block if not l.startswith("Cohort:")]
            if not block:
                continue
            heading, desc, name = block[0], block[-1], label.group(1)
            if name.lower() in heading.lower():
                company, role = name, heading
            else:  # the label names a team or role ("Apply to Software Engineer, Audio"); the description names the company
                subject = re.match(r"(.+?)\s+(?:posted|reposted|has|is|opened)\b", desc)
                company, role = (subject.group(1) if subject else name), f"{heading} - {name}"
            rows.append({"company": company, "role": role, "locations": [label.group(2)] if label.group(2) else [],
                         "url": htmllib.unescape(link.group(1)), "posted_date": posted.group(1) if posted else None})
    return rows


def detect_source(url: str) -> tuple[str, str]:
    host = urlparse(url).netloc.lower()
    path = [s for s in urlparse(url).path.split("/") if s]
    if any(d in host for d in LOGIN_WALLED):
        return "login_walled", ""
    if host in ("github.com", "www.github.com", "raw.githubusercontent.com"):
        return "github", ""
    if "greenhouse.io" in host and path:
        return "greenhouse", path[0] if path[0] != "embed" else ""
    if host == "jobs.lever.co" and path:
        return "lever", path[0]
    if host == "jobs.ashbyhq.com" and path:
        return "ashby", path[0]
    if "myworkdayjobs.com" in host:
        return "workday", ""
    if host.removeprefix("www.") == "directconsideration.com":
        return "newsletter", ""
    return "generic", ""


def scrape_source(url: str, job_type: str | None) -> tuple[str, list[dict]]:
    kind, key = detect_source(url)
    if kind == "login_walled":
        raise FetchError("login_walled", f"{urlparse(url).netloc} needs a signed-in browser or a job-search connector")
    if kind == "github":
        return kind, scrape_github(url)
    if kind == "greenhouse":
        return kind, scrape_greenhouse(key)
    if kind == "lever":
        return kind, scrape_lever(key)
    if kind == "ashby":
        return kind, scrape_ashby(key)
    if kind == "workday":
        return kind, scrape_workday(url, "intern" if job_type == "internship" else "")
    if kind == "newsletter":
        return kind, scrape_newsletter(url)
    return kind, scrape_generic(url)


# ---------------------------------------------------------------------------
# Posting text
# ---------------------------------------------------------------------------

def fetch_posting(job: dict) -> str:
    url = job["url"]
    host = urlparse(url).netloc.lower()
    path = [s for s in urlparse(url).path.split("/") if s]
    header = posting_header(job["role"], job["company"], job["locations"])
    if detect_source(url)[0] == "login_walled":
        raise FetchError("login_walled", f"{host} needs a login")

    def greenhouse(board: str, jid: str) -> str:
        return header + greenhouse_text(json.loads(http_get(f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{jid}", accept_json=True)))

    gh = re.search(r"[?&]gh_jid=(\d+)", url)
    if "greenhouse.io" in host and "jobs" in path:
        return greenhouse(path[0], path[path.index("jobs") + 1])
    if gh:
        try:
            return greenhouse(re.sub(r"[^a-z0-9]", "", job["company"].lower()), gh.group(1))
        except FetchError as exc:
            if exc.kind == "network_blocked":
                raise
    if host == "jobs.lever.co" and len(path) >= 2:
        return header + lever_text(json.loads(http_get(f"https://api.lever.co/v0/postings/{path[0]}/{path[1]}", accept_json=True)))
    if host == "jobs.ashbyhq.com" and len(path) >= 2:
        data = json.loads(http_get(f"https://api.ashbyhq.com/posting-api/job-board/{path[0]}", accept_json=True))
        for item in data.get("jobs", []):
            if path[1] in item.get("jobUrl", "") or item.get("id") == path[1]:
                return header + ashby_text(item)
    if "myworkdayjobs.com" in host:
        h, tenant, site = workday_parts(url)
        ext = url.split(f"/{site}", 1)[-1]
        data = json.loads(http_get(f"https://{h}/wday/cxs/{tenant}/{site}{ext}", accept_json=True))
        info = data.get("jobPostingInfo", {})
        return header + html_to_text(info.get("jobDescription", ""))
    page = http_get(url)
    for item in jsonld_postings(page):
        if item.get("description"):
            return header + html_to_text(item["description"])
    text = html_to_text(page)
    if len(text) < MIN_POSTING_CHARS or re.search(r"enable javascript|requires javascript", text[:2000], re.I):
        raise FetchError("bad_content", "page is rendered by JavaScript or nearly empty")
    return header + text


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def cmd_listings(args: argparse.Namespace) -> None:
    log = load_log()
    values = load_valid(CANDIDATE_PATH)
    sources = args.sources or values.get("job-lists") or []
    if not sources:
        add_step(log, "scrape_listings", sources=[], note="job-lists is blank; the agent must run a web search and use `add`.")
        save_log(log)
        print("job-lists is blank in inputs/candidate.md. Run a web search for postings and add them with:")
        print("  python scripts/find_jobs/scrape_jobs.py add --file working/found.json")
        return
    needs_agent = []
    for url in sources:
        entry = {"url": url, "time": run_date().isoformat()}
        try:
            kind, rows = scrape_source(url, values.get("job-type"))
            added = 0
            for row in rows:
                if not row.get("url") or not row.get("role"):
                    continue
                upsert_job(log, company=row.get("company") or "", role=row["role"], url=row["url"], locations=row.get("locations") or [],
                           source=url, age_days=row.get("age_days"), posted_date=row.get("posted_date"), flags=row.get("flags"),
                           category=row.get("category"), list_type=row.get("list_type"), text=row.get("text"))
                added += 1
            entry.update(type=kind, status="ok" if added else "empty", listings=added)
            if not added:
                entry["note"] = "No listings parsed. The page may be rendered by JavaScript; the agent should open it with its own web tool."
                needs_agent.append(url)
        except FetchError as exc:
            entry.update(type=detect_source(url)[0], status="needs_agent", error=str(exc), listings=0)
            needs_agent.append(url)
        log["sources"] = [s for s in log["sources"] if s["url"] != url] + [entry]
        print(f"[{entry['status']}] {url}: {entry.get('listings', 0)} listings" + (f" ({entry.get('error') or entry.get('note')})" if entry["status"] != "ok" else ""))
    add_step(log, "scrape_listings", sources=log["sources"], total_jobs=len(log["jobs"]))
    save_log(log)
    print(f"Jobs in today's log: {len(log['jobs'])}")
    if needs_agent:
        print("\nThe script could not read these sources. Open each with your own web tool, collect the postings")
        print("(company, role, location, url, age_days or posted_date, and text if you have it), save them as a JSON")
        print("list, and run: python scripts/find_jobs/scrape_jobs.py add --file working/found.json")
        for url in needs_agent:
            print(f"  - {url}")


def cmd_add(args: argparse.Namespace) -> None:
    log = load_log()
    items = json.loads(Path(args.file).read_text(encoding="utf-8"))
    if isinstance(items, dict):
        items = items.get("jobs", [])
    added, skipped = 0, []
    for item in items:
        if not item.get("url") or not item.get("role"):
            skipped.append(item.get("role") or item.get("url") or "?")
            continue
        locs = item.get("locations") or item.get("location") or []
        if isinstance(locs, str):
            locs = split_location_field(locs)
        text = item.get("text")
        if text:
            text = posting_header(item["role"], item.get("company", ""), locs) + normalize_ws(text)
        upsert_job(log, company=item.get("company", ""), role=item["role"], url=item["url"], locations=locs,
                   source=item.get("source", "agent"), age_days=item.get("age_days"), posted_date=item.get("posted_date"),
                   flags=item.get("flags"), category=item.get("category"), list_type=item.get("list_type"),
                   text=text, fetched_by="agent" if text else None)
        added += 1
    add_step(log, "add_listings", file=str(args.file), added=added, skipped=skipped)
    save_log(log)
    print(f"Added or updated {added} listings." + (f" Skipped {len(skipped)} without url or role." if skipped else ""))


def _words(text: str) -> set[str]:
    stop = {"intern", "internship", "summer", "fall", "spring", "winter", "2025", "2026", "2027", "2028", "the", "and", "of", "for", "a", "an", "-", "&", "to", "in", "co-op", "coop", "student"}
    return {w.rstrip("s") for w in re.findall(r"[a-z0-9+#]+", text.lower()) if w not in stop}


def industry_terms(industry: str) -> set[str]:
    """The industries the user wrote in candidate.md: 'software, green tech' -> {'software', 'green tech'}."""
    return {p.strip() for p in re.split(r"[,;/&]|\band\b", (industry or "").lower()) if p.strip()}


def keyword_hits(keywords: set[str], text: str) -> int:
    t = text.lower()
    return sum(1 for k in keywords if re.search(r"(?<![a-z0-9])" + re.escape(k) + r"(?![a-z0-9])", t))


def title_matches_type(job: dict, job_type: str) -> tuple[bool, str]:
    title = job["role"]
    intern = bool(INTERN_TITLE.search(title)) or job.get("list_type") == "internship-list"
    parttime = bool(PARTTIME_TITLE.search(title))
    if job_type == "internship":
        if intern:
            return True, ""
        return False, "title does not indicate an internship"
    if job_type == "full-time":
        if intern and job.get("list_type") != "new-grad-list":
            return False, "title indicates an internship"
        if parttime:
            return False, "title indicates a part-time role"
        return True, ""
    if job_type == "part-time":
        if SENIOR_TITLE.search(title) and not parttime:
            return False, "title indicates a senior full-time role"
        return True, ""
    return True, ""


def list_flag_verdict(job: dict, values: dict) -> dict | None:
    """Ineligibility the job list itself declares (SimplifyJobs emoji), so the posting need not be fetched."""
    flags = set(job.get("list_flags", []))
    visa = values.get("US visa status")
    edu = values.get("education")
    if "us_citizenship_required" in flags and visa != "US citizen":
        return {"field": "US visa status", "result": "fail", "evidence": "Job list marks this role 🇺🇸 Requires U.S. Citizenship", "rule": f"candidate is {visa}"}
    if "advanced_degree_required" in flags and edu in ("high school", "bachelors"):
        return {"field": "education", "result": "fail", "evidence": "Job list marks this role 🎓 Advanced degree required", "rule": f"candidate education is {edu}"}
    if "no_sponsorship" in flags and visa == "H1B visa":
        return {"field": "US visa status", "result": "fail", "evidence": "Job list marks this role 🛂 Does NOT offer sponsorship", "rule": "H1B holders need the new employer to sponsor a transfer"}
    return None


def cmd_queue(args: argparse.Namespace) -> None:
    log = load_log()
    values = load_valid(CANDIDATE_PATH)
    day = run_date()
    max_age = args.max_age if args.max_age is not None else log["settings"].get("max_age_days", DEFAULT_MAX_AGE_DAYS)
    max_postings = args.max_postings if args.max_postings is not None else log["settings"].get("max_postings", DEFAULT_MAX_POSTINGS)
    target_roles = [r.strip() for r in re.split(r"[;\n]", args.target_roles or "") if r.strip()]
    target_companies = [c.strip().lower() for c in re.split(r"[;\n]", args.target_companies or "") if c.strip()]
    log["settings"].update(max_age_days=max_age, max_postings=max_postings, target_roles=target_roles,
                           target_companies=target_companies)

    # Earlier runs: what was already shown, rejected, or scored.
    history: dict[str, tuple[str, dict]] = {}
    for prev in previous_logs(day):
        for jid, job in prev.get("jobs", {}).items():
            if jid not in history:
                history[jid] = (prev["_date"].isoformat(), job)

    tracked = workspace.tracked_jobs()
    counts = {"seen_before": 0, "carryover": 0, "filtered_out": 0, "ineligible": 0}
    industry = industry_terms(values.get("industry") or "")
    candidates = []
    for job in log["jobs"].values():
        if job["status"] not in ("listed", "not_queued"):
            continue
        if job.get("posted_date"):
            job["age_days"] = (day - dt.date.fromisoformat(job["posted_date"])).days
        if workspace.tracker_key(job["company"], job["role"], job.get("locations") or []) in tracked:
            set_status(job, "filtered_out", "this company and role are already in application-tracker.md")
            counts["filtered_out"] += 1
            continue
        prior = history.get(job["id"])
        if prior and not args.include_seen:
            when, old = prior
            old_status = old.get("status")
            if old_status == "shown":
                set_status(job, "seen_before", f"shown in the table on {when}")
                counts["seen_before"] += 1
                continue
            if old_status == "ineligible":
                job["eligibility"] = old.get("eligibility")
                set_status(job, "seen_before", f"ineligible on {when}")
                counts["seen_before"] += 1
                continue
            if old_status == "scored" and old.get("match"):
                job["eligibility"] = old.get("eligibility")
                job["match"] = old["match"]
                job["carryover_from"] = when
                set_status(job, "scored", f"eligible and scored on {when} but not shown yet")
                counts["carryover"] += 1
                continue
        if "closed" in job.get("list_flags", []):
            set_status(job, "filtered_out", "job list marks the application closed")
            counts["filtered_out"] += 1
            continue
        if job.get("age_days") is not None and job["age_days"] > max_age:
            set_status(job, "filtered_out", f"posted {job['age_days']} days ago, older than {max_age} days")
            counts["filtered_out"] += 1
            continue
        ok, why = title_matches_type(job, values.get("job-type"))
        if not ok:
            set_status(job, "filtered_out", f"job-type {values.get('job-type')}: {why}")
            counts["filtered_out"] += 1
            continue
        setting = values.get("work-setting")
        remote_listed = any(is_remote(l) for l in job["locations"])
        if setting == "online" and job["locations"] and not remote_listed:
            set_status(job, "filtered_out", "work-setting online: listing shows only on-site locations")
            counts["filtered_out"] += 1
            continue
        if setting == "in-person" and job["locations"] and all(is_remote(l) for l in job["locations"]):
            set_status(job, "filtered_out", "work-setting in-person: listing is remote only")
            counts["filtered_out"] += 1
            continue
        flag_fail = list_flag_verdict(job, values)
        if flag_fail:
            job["eligibility"] = {"verdict": "ineligible", "checks": [flag_fail], "decided_by": "script (job list flag)"}
            set_status(job, "ineligible", flag_fail["evidence"])
            counts["ineligible"] += 1
            continue
        # Ranking: target role match, industry relevance, target company, recency.
        title_words = _words(job["role"])
        role_score = max((len(_words(r) & title_words) / max(len(_words(r)), 1) for r in target_roles), default=0.0)
        hay = f"{job['role']} {job['company']} {job.get('category') or ''}"
        industry_score = 1.0 if keyword_hits(industry, hay) else 0.0
        company_score = 1.0 if any(c in job["company"].lower() for c in target_companies) else 0.0
        age = job.get("age_days")
        recency = 1 - min(age, max_age) / max_age if age is not None and max_age else 0.5
        job["rank_score"] = round(3 * role_score + 2 * industry_score + 1 * company_score + recency, 3)
        candidates.append(job)

    in_progress = ("queued", "fetched", "needs_agent_fetch", "fetch_failed", "needs_review", "eligible")
    analyzed = ("ineligible", "scored", "shown")
    already = sum(1 for j in log["jobs"].values()
                  if j["status"] in in_progress or (j["status"] in analyzed and (j.get("posting") or {}).get("text")))
    slots = max(max_postings - already, 0)
    candidates.sort(key=lambda j: (-j["rank_score"], j.get("age_days") if j.get("age_days") is not None else 999))
    # The same role is often posted twice (two career sites, two terms). Keep the best-ranked copy.
    seen_keys: dict[tuple, str] = {}
    unique = []
    for job in candidates:
        key = (job["company"].lower(), re.sub(r"\W+", " ", job["role"].lower()).strip(), job["location"])
        if key in seen_keys:
            set_status(job, "filtered_out", f"same company, role and location as {seen_keys[key]}")
            counts["filtered_out"] += 1
            continue
        seen_keys[key] = job["id"]
        unique.append(job)
    candidates = unique
    queued = []
    for rank, job in enumerate(candidates, 1):
        job["rank"] = rank
        if rank <= slots:
            if job.get("posting"):
                set_status(job, "fetched", f"rank {rank}; posting text came with the listing")
            else:
                set_status(job, "queued", f"rank {rank} of {len(candidates)}")
            queued.append(job)
        else:
            set_status(job, "not_queued", f"rank {rank} of {len(candidates)}, beyond the per-run cap of {max_postings}")
    add_step(log, "queue", settings=log["settings"], counts=counts, ranked=len(candidates), queued=len(queued),
             not_queued=max(len(candidates) - len(queued), 0))
    save_log(log)
    print(f"Ranked {len(candidates)} listings; queued {len(queued)} (cap {max_postings}, {already} already analyzed today).")
    print("Skipped: " + ", ".join(f"{v} {k.replace('_', ' ')}" for k, v in counts.items()))
    for job in queued:
        age = f"{job['age_days']}d" if job.get("age_days") is not None else "?"
        print(f"  {job['id']}  {age:>4}  {job['company'][:28]:28}  {job['role'][:70]}")


def cmd_fetch(args: argparse.Namespace) -> None:
    log = load_log()
    pending = [j for j in log["jobs"].values() if j["status"] == "queued"]
    if args.limit:
        pending = pending[: args.limit]
    ok, closed, agent = 0, 0, []
    network_fails = 0
    for job in pending:
        if network_fails >= NETWORK_FAILS_BEFORE_GIVING_UP:
            job["posting"] = {"fetch_error": "script has no network route to job sites"}
            set_status(job, "needs_agent_fetch", "script network blocked")
            agent.append(job)
            continue
        try:
            text = normalize_ws(fetch_posting(job))
            if CLOSED_PAGE.search(text):
                job["posting"] = {"fetch_error": "posting is closed"}
                set_status(job, "filtered_out", "posting page says the job is closed")
                closed += 1
                continue
            if len(text) < MIN_POSTING_CHARS:
                raise FetchError("bad_content", f"only {len(text)} characters")
            sections = split_sections(text)
            if not (sections["required"] or sections["preferred"]):
                raise FetchError("bad_content", "no qualifications on the page; it may be a cookie banner or a JavaScript shell")
            job["posting"] = posting_record(text, "script")
            set_status(job, "fetched", "script")
            ok += 1
            network_fails = 0
        except FetchError as exc:
            network_fails = network_fails + 1 if exc.kind == "network_blocked" else 0
            job["posting"] = {"fetch_error": str(exc)}
            set_status(job, "needs_agent_fetch", str(exc))
            agent.append(job)
    folder = work_dir()
    add_step(log, "fetch_postings", fetched_by_script=ok, closed=closed, needs_agent=[j["id"] for j in agent], work_dir=folder.relative_to(SKILL_DIR).as_posix())  # relative, so logs carry no user folder
    save_log(log)
    print(f"Fetched {ok} postings. {closed} were closed. {len(agent)} need the agent's web tool.")
    if agent:
        print(f"\nSave each posting's full text to {folder}/<id>.txt, then run:")
        print(f"  python scripts/find_jobs/scrape_jobs.py ingest --dir \"{folder}\"")
        print("Mark any you cannot open with: python scripts/find_jobs/scrape_jobs.py ingest --failed <id> [<id> ...] --reason \"...\"\n")
        for job in agent:
            print(f"  {job['id']}  {job['company'][:28]:28}  {job['url']}")


def cmd_ingest(args: argparse.Namespace) -> None:
    log = load_log()
    loaded, short = [], []
    if args.failed:
        for jid in args.failed:
            job = log["jobs"].get(jid)
            if job:
                job["posting"] = {"fetch_error": args.reason or "agent could not open the posting"}
                set_status(job, "fetch_failed", args.reason or "agent could not open the posting")
        add_step(log, "ingest_failed", jobs=args.failed, reason=args.reason)
    folder = Path(args.dir) if args.dir else (work_dir() if not args.failed else None)
    if folder and folder.exists():
        for path in sorted(folder.glob("*.txt")):
            job = log["jobs"].get(path.stem)
            if not job or job["status"] not in ("needs_agent_fetch", "queued", "fetch_failed"):
                continue
            text = normalize_ws(path.read_text(encoding="utf-8", errors="replace"))
            if not text.lower().startswith("title:"):
                text = posting_header(job["role"], job["company"], job["locations"]) + text
            job["posting"] = posting_record(text, "agent")
            set_status(job, "fetched", "agent web tool")
            loaded.append(job["id"])
            if len(text) < MIN_POSTING_CHARS:
                short.append(job["id"])
        add_step(log, "ingest_postings", loaded=loaded, very_short=short, folder=str(folder))
    save_log(log)
    remaining = [j["id"] for j in log["jobs"].values() if j["status"] == "needs_agent_fetch"]
    print(f"Loaded {len(loaded)} postings." + (f" Very short (check they are complete): {', '.join(short)}" if short else ""))
    print(f"Still waiting for agent fetch: {len(remaining)}" + (f" -> {', '.join(remaining)}" if remaining else ""))


def cmd_status(_: argparse.Namespace) -> None:
    log = load_log(create=False)
    counts: dict[str, int] = {}
    for job in log["jobs"].values():
        counts[job["status"]] = counts.get(job["status"], 0) + 1
    print(json.dumps({"log": log["log_file"], "jobs": len(log["jobs"]), "by_status": counts}, indent=2))
    for status in ("needs_agent_fetch", "needs_review"):
        ids = [f"{j['id']} {j['company']} | {j['role']}" for j in log["jobs"].values() if j["status"] == status]
        if ids:
            print(f"\n{status}:")
            for line in ids:
                print("  " + line)


def main() -> None:
    setup_stdout()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("listings")
    p.add_argument("--sources", nargs="*", help="override job-lists from candidate.md")
    p = sub.add_parser("add")
    p.add_argument("--file", required=True)
    p = sub.add_parser("queue")
    p.add_argument("--max-age", type=int)
    p.add_argument("--max-postings", type=int)
    p.add_argument("--target-roles", help="semicolon-separated roles from system-instructions.md")
    p.add_argument("--target-companies", help="semicolon-separated companies from system-instructions.md")
    p.add_argument("--include-seen", action="store_true", help="re-analyze jobs handled in earlier runs")
    p = sub.add_parser("fetch")
    p.add_argument("--limit", type=int)
    p = sub.add_parser("ingest")
    p.add_argument("--dir")
    p.add_argument("--failed", nargs="*")
    p.add_argument("--reason")
    sub.add_parser("status")
    args = parser.parse_args()
    {"listings": cmd_listings, "add": cmd_add, "queue": cmd_queue, "fetch": cmd_fetch, "ingest": cmd_ingest, "status": cmd_status}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
