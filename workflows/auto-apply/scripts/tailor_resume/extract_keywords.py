"""Extract a ranked keyword array (at most 100) from each posting in the application table.

Usage:
    python scripts/tailor_resume/extract_keywords.py [--row <id>]
    python scripts/tailor_resume/extract_keywords.py add --row <id> "PowerPoint; Agile"
    python scripts/tailor_resume/extract_keywords.py drop --row <id> "data sources; Interest"

The script's list is a first draft. The agent reads each posting, `drop`s what is not a skill and `add`s the
tools, languages, methods and domain skills the script missed. Those edits are kept in agent-keywords.json.

For each row: reuse working/tailor-resume/<id>/posting.txt if present, else fetch the URL. Rows that cannot be read are
printed so the agent can save the posting text itself and run the script again.

Keyword array (also documented in references/tailor-resume.md):
  1. Split the posting into required and preferred lines by heading.
  2. A line that lists things becomes one keyword per item; eligibility-only lines are skipped.
  3. Keywords from the resume's own lists that the posting mentions are added, so they are never swapped out.
  4. Rank: required, then the agent's additions, then preferred, then resume-only mentions; within a group, more mentions first.
  5. De-duplicate and cap at 100.
Writes working/tailor-resume/<id>/keywords.json.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from common import (
    ELIGIBILITY_ONLY,
    MAX_KEYWORDS,
    assigned_rows,
    count_in,
    fetch_posting,
    read_json,
    resume_list_keywords,
    resume_text,
    row_dir,
    setup_stdout,
    split_sections,
    split_skills,
    workspace,
    write_json,
)

MIN_POSTING_CHARS = 400   # shorter page text is a login wall, a JS shell or an error page, not a posting
GROUPS = ("required", "preferred", "resume")  # rank order of where a keyword came from


def build_keywords(posting: str, resume_keywords: list[str]) -> tuple[list[dict], bool]:
    """(ranked keyword records, fallback parse flag)."""
    sections = split_sections(posting)
    found: dict[str, dict] = {}
    order = 0
    candidates = [(group, skill) for group in ("required", "preferred") for line in sections[group]
                  if not ELIGIBILITY_ONLY.search(line) for skill in split_skills(line)]
    candidates += [("resume", kw) for kw in resume_keywords if count_in(kw, posting)]
    for group, keyword in candidates:
        key = keyword.lower()
        if key in found:
            continue
        found[key] = {"keyword": keyword, "group": group, "mentions": max(1, count_in(keyword, posting)), "order": order}
        order += 1
    ranked = sorted(found.values(), key=lambda k: (GROUPS.index(k["group"]), -k["mentions"], k["order"]))
    for k in ranked:
        del k["order"]
    return ranked[:MAX_KEYWORDS], sections["fallback"]


def agent_edits(row: dict) -> dict:
    """Keywords the agent added or dropped by hand, kept apart so running the script again does not lose them."""
    path = row_dir(row) / "agent-keywords.json"
    return read_json(path) if path.exists() else {"add": [], "drop": []}


def write_keywords(row: dict, posting: str, resume_keywords: list[str]) -> tuple[list[dict], bool]:
    keywords, fallback = build_keywords(posting, resume_keywords)
    edits = agent_edits(row)
    dropped = {w.lower() for w in edits["drop"]}
    # A keyword from the resume's own lists is never dropped: the posting asks for it, so it must not be swapped out.
    keywords = [k for k in keywords if k["group"] == "resume" or k["keyword"].lower() not in dropped]
    have = {k["keyword"].lower() for k in keywords}
    added = [{"keyword": w, "group": "agent", "mentions": max(1, count_in(w, posting))} for w in edits["add"] if w.lower() not in have]
    required = [k for k in keywords if k["group"] == "required"]
    keywords = (required + added + [k for k in keywords if k["group"] != "required"])[:MAX_KEYWORDS]
    write_json(row_dir(row) / "keywords.json", {**row, "fallback_parse": fallback,
                                                "keywords": [k["keyword"] for k in keywords], "details": keywords})
    return keywords, fallback


def resume_keywords_for(row: dict, cache: dict[str, list[str]]) -> list[str]:
    if row["base"] not in cache:
        text = resume_text(Path(row["base_pdf"]))
        if workspace.is_placeholder(text):
            raise SystemExit(f"base/{row['base']}.pdf is still the placeholder. Ask the user to replace it with their resume.")
        cache[row["base"]] = resume_list_keywords(text)
    return cache[row["base"]]


def edit_keywords(row: dict, action: str, words: list[str], cache: dict[str, list[str]]) -> None:
    posting_file = row_dir(row) / "posting.txt"
    if not posting_file.exists():
        raise SystemExit(f"No posting for row {row['id']}. Run extract_keywords.py first.")
    edits = agent_edits(row)
    other = "drop" if action == "add" else "add"
    lowered = {w.lower() for w in words}
    edits[action] = list(dict.fromkeys([*edits[action], *words]))
    edits[other] = [w for w in edits[other] if w.lower() not in lowered]
    write_json(row_dir(row) / "agent-keywords.json", edits)
    keywords, _ = write_keywords(row, posting_file.read_text(encoding="utf-8"), resume_keywords_for(row, cache))
    print(f"{row['id']}  {row['company']} - {row['role']}: {action} {', '.join(words)}; {len(keywords)} keywords now")


def main() -> None:
    setup_stdout()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--row", help="only this row id")
    sub = parser.add_subparsers(dest="cmd")
    for name in ("add", "drop"):
        s = sub.add_parser(name, help=f"{name} keywords by hand for one row")
        s.add_argument("--row", required=True)
        s.add_argument("words", help='keywords separated by ";"')
    args = parser.parse_args()

    rows = assigned_rows()
    cache: dict[str, list[str]] = {}
    if args.cmd:
        row = next((r for r in rows if r["id"] == args.row), None)
        if row is None:
            raise SystemExit(f"No table row with id {args.row}.")
        edit_keywords(row, args.cmd, [w.strip() for w in args.words.split(";") if w.strip()], cache)
        return
    if args.row:
        rows = [r for r in rows if r["id"] == args.row]

    manual = []
    for row in rows:
        resume_keywords = resume_keywords_for(row, cache)
        folder = row_dir(row)
        posting_file = folder / "posting.txt"
        if not posting_file.exists():
            try:
                posting = fetch_posting(row["url"])
            except Exception as exc:
                manual.append((row, f"{type(exc).__name__}: {str(exc)[:80]}"))
                continue
            if len(posting) < MIN_POSTING_CHARS:
                manual.append((row, f"page text too short ({len(posting)} chars)"))
                continue
            posting_file.write_text(posting, encoding="utf-8")
        posting = posting_file.read_text(encoding="utf-8")
        keywords, fallback = write_keywords(row, posting, resume_keywords)
        flag = " (no qualification headings found; weaker parse)" if fallback else ""
        print(f"{row['id']}  {row['company']} - {row['role']}: {len(keywords)} keywords{flag}")
        print(f"    top: {', '.join(k['keyword'] for k in keywords[:10]) or 'none'}")

    if manual:
        print("\nFetch these postings with your web tool and save the full text, then run this script again:")
        for row, reason in manual:
            print(f"  {row['id']}  {row['company']} - {row['role']}  {row['url']}  ({reason})")
            print(f"      save to: {row_dir(row) / 'posting.txt'}")


if __name__ == "__main__":
    main()
