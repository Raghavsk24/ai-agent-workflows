"""Report on today's run: record agent notes in the log, and build the daily briefing table.

Usage:
    python scripts/find_jobs/report.py note --kind contradiction "system-instructions.md asks for 50 rows; the table caps at 20"
    python scripts/find_jobs/report.py table [--retitle "3f2a9c1b7e=Software Engineer Intern; 8d1c0a44b2=Data Analyst Intern"]

note   Adds a setting, contradiction, source, decision or note to the log's agent_notes.
table  Prints the top 20 scored jobs as Company | Role | Location | Age | Application Link, with each role shortened to
       a generic title (workspace.generic_role; --retitle sets one by job id), with a one-line
       summary, marks those jobs as shown so later runs skip them, writes the table and run summary into
       today's log and the table into working/application-table.md, and deletes the agent's scratch folder.
"""
from __future__ import annotations

import argparse
import shutil

from common import TABLE_ROW_CAP, add_step, load_log, log_path, now_iso, save_log, set_status, setup_stdout, work_dir, workspace


def cell(text: str) -> str:
    return (text or "").replace("|", "/").replace("\n", " ").strip()


def cmd_table(retitle: dict[str, str]) -> None:
    log = load_log(create=False)
    jobs = list(log["jobs"].values())
    scored = [j for j in jobs if j["status"] == "scored" and j.get("match")]
    scored.sort(key=lambda j: (-j["match"]["score"], j["age_days"] if j.get("age_days") is not None else 999))
    top = scored[:TABLE_ROW_CAP]

    rows = []
    lines = ["| Company | Role | Location | Age | Application Link |", "|---|---|---|---|---|"]
    for job in top:
        role = retitle.get(job["id"]) or workspace.generic_role(job["role"], job["company"], job.get("locations") or [])
        location = job["location"]  # formatted by scrape_jobs.upsert_job
        age = f"{job['age_days']}d" if job.get("age_days") is not None else "N/A"
        lines.append(f"| {cell(job['company'])} | {cell(role)} | {location} | {age} | [Apply]({job['url']}) |")
        rows.append({"id": job["id"], "company": job["company"], "role": role, "location": location, "age": age,
                     "url": job["url"], "score": job["match"]["score"], "carryover_from": job.get("carryover_from")})
        set_status(job, "shown", f"table row {len(rows)}")

    def count(*statuses: str) -> int:
        return sum(1 for j in jobs if j["status"] in statuses)

    summary = {
        "listings_found": len(jobs),
        "seen_in_earlier_runs": count("seen_before"),
        "filtered_before_reading": count("filtered_out"),
        "beyond_daily_cap": count("not_queued"),
        "postings_read": sum(1 for j in jobs if (j.get("posting") or {}).get("text")),
        "ineligible": count("ineligible"),
        "unreadable": count("fetch_failed", "needs_agent_fetch"),
        "unresolved_reviews": count("needs_review"),
        "eligible_scored": len(scored),
        "carried_over": sum(1 for j in scored if j.get("carryover_from")),
        "shown": len(rows),
    }
    if not rows:
        headline = "No eligible new jobs today."
    elif len(rows) < TABLE_ROW_CAP:
        headline = f"Only {len(rows)} eligible new job{'s' if len(rows) != 1 else ''} today, so the table has fewer than {TABLE_ROW_CAP} rows."
    else:
        headline = f"Top {TABLE_ROW_CAP} of {len(scored)} eligible jobs."
    markdown = "\n".join(lines) if rows else ""

    log["table"] = {"rows": rows, "count": len(rows), "cap": TABLE_ROW_CAP, "markdown": markdown, "headline": headline}
    log["summary"] = summary
    add_step(log, "build_table", **summary)
    save_log(log)
    shutil.rmtree(work_dir().parent.parent, ignore_errors=True)  # all of working/find-jobs
    workspace.TABLE.unlink(missing_ok=True)  # step 4 reads this file, so a day with no rows must leave none
    if rows:
        workspace.TABLE.write_text(markdown + "\n", encoding="utf-8")

    print(headline)
    if markdown:
        print()
        print(markdown)
    print()
    print("Run summary: " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in summary.items()))
    if summary["unresolved_reviews"] or count("needs_agent_fetch"):
        print("Warning: some jobs were still waiting for review or a posting fetch and were left out.")
    print(f"Log: {log_path()}")


def cmd_note(kind: str, text: str) -> None:
    log = load_log()
    log["agent_notes"].append({"time": now_iso(), "kind": kind, "text": text})
    add_step(log, "agent_note", kind=kind, text=text)
    save_log(log)
    print(f"Logged {kind}.")


def main() -> None:
    setup_stdout()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("note")
    p.add_argument("text")
    p.add_argument("--kind", default="note", choices=["contradiction", "setting", "source", "decision", "note"])
    p = sub.add_parser("table")
    p.add_argument("--retitle", default="", help='"id=Title; id=Title": the generic title to use for those jobs instead of the automatic one')
    args = parser.parse_args()
    if args.cmd == "note":
        cmd_note(args.kind, args.text)
    else:
        cmd_table({k.strip(): v.strip() for k, v in (pair.split("=", 1) for pair in args.retitle.split(";") if "=" in pair)})


if __name__ == "__main__":
    main()
