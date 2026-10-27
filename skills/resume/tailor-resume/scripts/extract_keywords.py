"""Extract a ranked keyword array (at most 100) from each posting in the application table.

Usage:
    python scripts/extract_keywords.py [--row <id>]

For each row: reuse .work/<id>/posting.txt if present, else fetch the URL. Rows that cannot be read are
printed so the agent can save the posting text itself and run the script again.

Keyword array (also documented in SKILL.md):
  1. Split the posting into required and preferred lines by heading.
  2. A line that lists things becomes one keyword per item; eligibility-only lines are skipped.
  3. Keywords from the resume's own lists that the posting mentions are added, so they are never swapped out.
  4. Rank: required before preferred before resume-only mentions; within each group, more mentions first.
  5. De-duplicate and cap at 100.
Writes .work/<id>/keywords.json.
"""
from __future__ import annotations

import argparse

from common import (
    ELIGIBILITY_ONLY,
    MAX_KEYWORDS,
    PLACEHOLDER_MARKER,
    RESUME_PATH,
    count_in,
    fetch_posting,
    read_table,
    resume_list_keywords,
    resume_text,
    row_dir,
    setup_stdout,
    split_sections,
    split_skills,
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


def main() -> None:
    setup_stdout()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--row", help="only this row id")
    args = parser.parse_args()

    if not RESUME_PATH.exists():
        raise SystemExit(f"{RESUME_PATH} is missing. Ask the user for their master resume as inputs/resume.pdf.")
    text = resume_text()
    if PLACEHOLDER_MARKER in text:
        raise SystemExit("inputs/resume.pdf is still the placeholder template. Ask the user to replace it with their resume.")
    rows, problems = read_table()
    for p in problems:
        print(f"Table problem: {p}")
    if args.row:
        rows = [r for r in rows if r["id"] == args.row]
    if not rows:
        raise SystemExit("No rows to process in inputs/application-table.md.")

    resume_keywords = resume_list_keywords(text)
    manual = []
    for row in rows:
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
        keywords, fallback = build_keywords(posting, resume_keywords)
        write_json(folder / "keywords.json", {**row, "fallback_parse": fallback,
                                              "keywords": [k["keyword"] for k in keywords], "details": keywords})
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
