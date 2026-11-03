"""Build one eval's starting folder from the current workflow and that test's fixture.

Usage:
    python evals/auto-apply/prepare.py <test number> [--run 1] [--root <temp folder>/auto-apply-evals]

Creates <root>/test-<n>-run-<run>/ holding either the workflow folder, for tests that start from scratch, or an
initialized job-applications repository, plus found.json when the test has fixture postings. It prints the folder to
run the agent in, and the mock site command when the test needs one. Nothing outside <root> is touched. Repositories
link their .venv to <root>/shared-venv, which is built on first use, so each test skips the 3-minute install.

fixture.json keys:
    start         "workflow" or "repository"
    base          base resumes to install from shared/resumes. A fixture's own resumes are in <fixture>-resume.zip
    postings      mock site slugs written to found.json
    no_venv       true leaves .venv out of the repository
    earlier_run   {"day": "today" or "yesterday", "rows": [{"slug", "base"}], "tracked": [slug]}: work already in tailored/
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

EVALS = Path(__file__).resolve().parent
WORKFLOW = EVALS.parents[1] / "workflows" / "auto-apply"
FIXTURES = EVALS / "fixtures"
SHARED = FIXTURES / "shared"
FIRST_PORT = 8800   # each test gets its own port so mock sites can run side by side


def fill_tokens(text: str, tokens: dict[str, str]) -> str:
    for key, value in tokens.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def run(cwd: Path, *args: str) -> str:
    done = subprocess.run([sys.executable, *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        raise SystemExit(f"{args} failed:\n{done.stdout}\n{done.stderr}")
    return done.stdout


def shared_venv(path: Path) -> Path:
    python = path / "Scripts" / "python.exe"
    if not python.exists():
        subprocess.run([sys.executable, "-m", "venv", str(path)], check=True)
        subprocess.run([str(python), "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "-r", str(WORKFLOW / "requirements.txt")], check=True)
    return path


def copy_inputs(fixture: Path, target: Path, tokens: dict[str, str]) -> None:
    for path in (fixture / "inputs").iterdir():
        (target / "inputs" / path.name).write_text(fill_tokens(path.read_text(encoding="utf-8"), tokens), encoding="utf-8")


def install_resumes(fixture: Path, repo: Path, config: dict) -> None:
    for old in [*(repo / "master").iterdir(), *(repo / "base").iterdir()]:
        old.unlink()
    shutil.copyfile(SHARED / "resumes" / "master-resume.tex", repo / "master" / "master-resume.tex")
    for name in config.get("base", []):
        shutil.copyfile(SHARED / "resumes" / f"{name}.tex", repo / "base" / f"{name}.tex")
    own_resumes = fixture / f"{fixture.name}-resume.zip"
    if own_resumes.exists():
        zipfile.ZipFile(own_resumes).extractall(repo)   # entries keep their master/ or base/ path
    for tex in [*(repo / "master").glob("*.tex"), *(repo / "base").glob("*.tex")]:
        run(repo, "scripts/workspace.py", "compile", str(tex))


def seed_earlier_run(repo: Path, config: dict, postings: dict, port: int, today: dt.date) -> None:
    """Put an earlier run's work in place, using the workflow's own code so the files match a real run."""
    earlier = config["earlier_run"]
    day = today if earlier["day"] == "today" else today - dt.timedelta(days=1)
    sys.path.insert(0, str(repo / "scripts" / "find_jobs"))
    common = importlib.import_module("common")
    workspace = common.workspace
    workspace.WORKING.mkdir(exist_ok=True)
    workspace.RUN_FILE.write_text(json.dumps({"date": day.isoformat()}), encoding="utf-8")
    log = common.new_log(day)
    rows = []
    for item in earlier["rows"]:
        job = postings[item["slug"]]
        url = f"http://localhost:{port}/jobs/{item['slug']}"
        jid = common.job_id(url)
        log["jobs"][jid] = {"id": jid, "company": job["company"], "role": job["role"], "url": common.clean_url(url),
                            "locations": [job["location"]], "location": job["location"], "posted_date": day.isoformat(),
                            "age_days": 0, "source": "fixture", "category": None, "list_type": None, "list_flags": [], "posting": None}
        common.set_status(log["jobs"][jid], "shown", "table row in the earlier run")
        row = {"company": job["company"], "role": job["role"], "location": job["location"], "url": url, "base": item["base"],
               "folder": workspace.safe_name(f"{job['company']} {job['role']}")}
        workspace.row_paths(row)
        Path(row["pdf"]).parent.mkdir(parents=True)
        shutil.copyfile(row["base_pdf"], row["pdf"])
        shutil.copyfile(row["base_tex"], row["tex"])
        workspace.save_application(row)
        if item["slug"] in earlier.get("tracked", []):
            rows.append(row)
    common.save_log(log)
    workspace.add_to_tracker(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("test", type=int)
    parser.add_argument("--run", type=int, default=1)
    parser.add_argument("--root", default=str(Path(tempfile.gettempdir()) / "auto-apply-evals"))
    args = parser.parse_args()

    fixture = next(FIXTURES.glob(f"test-{args.test}-auto-apply-*"))
    config = json.loads((fixture / "fixture.json").read_text(encoding="utf-8"))
    dest = Path(args.root) / f"test-{args.test}-run-{args.run}"
    if dest.exists():
        raise SystemExit(f"{dest} already exists. Use another --run number.")
    dest.mkdir(parents=True)
    workflow, repo = dest / "workflow", dest / "job-applications"
    port = FIRST_PORT + args.test + 20 * (args.run - 1)
    today = dt.date.today()
    tokens = {"REPO": repo.as_posix(), "PORT": str(port), "TODAY": today.isoformat()}

    shutil.copytree(WORKFLOW, workflow, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    copy_inputs(fixture, workflow, tokens)

    postings = {p["slug"]: p for p in json.loads((SHARED / "mock-site" / "postings.json").read_text(encoding="utf-8"))}
    if config.get("postings"):
        (dest / "found.json").write_text(json.dumps([
            {"company": postings[s]["company"], "role": postings[s]["role"], "location": postings[s]["location"],
             "url": f"http://localhost:{port}/jobs/{s}", "age_days": 1, "source": "fixture", "text": postings[s]["text"]}
            for s in config["postings"]], indent=2, ensure_ascii=False), encoding="utf-8")

    if config["start"] == "repository":
        run(workflow, "scripts/workspace.py", "setup")
        shutil.rmtree(workflow)
        install_resumes(fixture, repo, config)
        if "earlier_run" in config:
            seed_earlier_run(repo, config, postings, port, today)
        if not config.get("no_venv"):
            venv = shared_venv(Path(args.root) / "shared-venv")
            subprocess.run(["cmd", "/c", "mklink", "/J", str(repo / ".venv"), str(venv)], check=True, capture_output=True)

    print(f"Run the agent in: {repo if config['start'] == 'repository' else workflow}")
    if config.get("postings"):
        print(f"Found jobs file: {dest / 'found.json'}")
        print(f"Mock site: python \"{SHARED / 'mock-site' / 'server.py'}\" {port} \"{dest / 'submissions.json'}\"")


if __name__ == "__main__":
    main()
