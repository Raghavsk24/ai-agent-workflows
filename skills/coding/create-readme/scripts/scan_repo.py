"""Inventory a repository for README writing, and render the Repository Layout tree."""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

# Import the sibling scripts without leaving __pycache__ folders inside the skill.
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import badges  # noqa: E402  (sibling script)

# Generated, vendored, or cache directories that never belong in a README.
SKIP_DIRS = {
    "node_modules", "__pycache__", ".git", ".venv", "venv", "env", ".env", "dist", "build", "out",
    ".next", ".nuxt", ".svelte-kit", ".turbo", ".cache", ".parcel-cache", "coverage", ".pytest_cache",
    ".mypy_cache", ".ruff_cache", ".ipynb_checkpoints", "target", ".gradle", ".idea", ".firebase",
    ".vercel", "site-packages", ".expo", ".angular", "bin", "obj", ".tox", ".eggs", ".DS_Store",
}

# Hidden directories still worth showing a reader.
KEEP_HIDDEN = {".github"}

# Format rule: the Repository Layout section appears only for repos with at least this many directories.
LAYOUT_MIN_DIRS = 10

# Files larger than this are not searched for environment variables (bundles, datasets, minified code).
MAX_SCAN_BYTES = 512 * 1024

# How many of the biggest source files to list as "read these first".
TOP_SOURCE_FILES = 12

# Images listed for the user to choose from; more than this is noise.
MAX_IMAGES = 25

# Repository Layout descriptions must be 4-7 words (user rule).
DESC_MIN_WORDS, DESC_MAX_WORDS = 4, 7

# Widest Repository Layout line that still reads well on GitHub without scrolling.
MAX_LAYOUT_WIDTH = 100

# Docs written for coding agents; useful, but they go stale, so claims get checked against code.
AGENT_DOCS = ["CLAUDE.md", "AGENTS.md", "AGENT.md", "GEMINI.md", ".cursorrules",
              ".github/copilot-instructions.md", "CONTRIBUTING.md"]

# Extensions counted as source code when ranking the files to read first and searching for env vars.
SOURCE_EXTS = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".go", ".rs", ".java", ".kt", ".swift", ".c",
               ".h", ".cpp", ".cc", ".hpp", ".ino", ".cs", ".rb", ".php", ".dart", ".r", ".jl", ".vue",
               ".svelte", ".scala", ".lua", ".m", ".sh", ".ps1", ".sql"}
# Extensions listed as candidate project images (used only with the user's permission).
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}

# File extension -> language name as the badge catalog knows it.
LANGUAGE_BY_EXT = {
    ".py": "Python", ".ipynb": "Python", ".ts": "TypeScript", ".tsx": "TypeScript", ".js": "JavaScript",
    ".jsx": "JavaScript", ".mjs": "JavaScript", ".go": "Go", ".rs": "Rust", ".java": "Java", ".kt": "Kotlin",
    ".swift": "Swift", ".c": "C", ".cpp": "C++", ".cc": "C++", ".hpp": "C++", ".ino": "C++", ".cs": "C#",
    ".rb": "Ruby", ".php": "PHP", ".dart": "Dart", ".r": "R", ".jl": "Julia", ".sh": "Bash",
    ".ps1": "PowerShell", ".html": "HTML5", ".css": "CSS3", ".scss": "Sass", ".tex": "LaTeX",
}

# A language counts as part of the stack once it has this many files (one stray script doesn't).
MIN_LANGUAGE_FILES = 2

# Tool config files (next.config.ts, postcss.config.mjs) are not evidence of a language.
CONFIG_FILE = re.compile(r"\.config\.(m?js|cjs|ts|mts)$")

# A directory with more images than this is a dataset or asset folder; it is summarized, not listed.
IMAGE_DIR_LIST_LIMIT = 5

# Hugging Face Spaces serve Docker apps on this port, so a Dockerfile exposing it hints at Spaces.
HF_SPACES_PORT = "7860"

# Dependency name (npm or PyPI, lowercase) -> technology name for badges.py. Prefixes end with '*'.
PACKAGE_TO_TECH = {
    "next": "Next.js", "react": "React", "vue": "Vue.js", "nuxt": "Nuxt.js", "svelte": "Svelte",
    "@angular/core": "Angular", "astro": "Astro", "vite": "Vite", "webpack": "Webpack",
    "typescript": "TypeScript", "tailwindcss": "Tailwind CSS", "@radix-ui/*": "Radix UI",
    "@mui/material": "Material UI", "@chakra-ui/react": "Chakra UI", "bootstrap": "Bootstrap",
    "sass": "Sass", "styled-components": "Styled Components", "three": "Three.js", "d3": "D3",
    "d3-*": "D3", "chart.js": "Chart.js", "plotly.js": "Plotly", "react-plotly.js": "Plotly",
    "@xyflow/react": "React Flow", "reactflow": "React Flow", "zustand": "Zustand", "redux": "Redux",
    "@reduxjs/toolkit": "Redux", "react-router": "React Router", "react-router-dom": "React Router",
    "express": "Express.js", "fastify": "Fastify", "@nestjs/core": "NestJS", "socket.io": "Socket.io",
    "@supabase/supabase-js": "Supabase", "@supabase/ssr": "Supabase", "firebase": "Firebase",
    "firebase-admin": "Firebase", "firebase-functions": "Firebase", "mongoose": "MongoDB",
    "mongodb": "MongoDB", "pg": "PostgreSQL", "postgres": "PostgreSQL", "mysql2": "MySQL",
    "prisma": "Prisma", "@prisma/client": "Prisma", "drizzle-orm": "Drizzle", "sqlite3": "SQLite",
    "better-sqlite3": "SQLite", "redis": "Redis", "ioredis": "Redis", "@anthropic-ai/sdk": "Claude",
    "@ai-sdk/anthropic": "Claude", "openai": "OpenAI", "@ai-sdk/openai": "OpenAI",
    "@google/generative-ai": "Google Gemini", "@google/genai": "Google Gemini",
    "@ai-sdk/google": "Google Gemini", "ai": "Vercel AI SDK", "langchain": "LangChain",
    "@langchain/*": "LangChain", "@huggingface/inference": "HuggingFace", "stripe": "Stripe",
    "twilio": "Twilio", "@sentry/*": "Sentry", "resend": "Resend", "electron": "Electron",
    "@tauri-apps/api": "Tauri", "react-native": "React Native", "expo": "Expo", "jest": "Jest",
    "vitest": "Vitest", "cypress": "Cypress", "@playwright/test": "Playwright", "playwright": "Playwright",
    "eslint": "ESLint", "prettier": "Prettier", "graphql": "GraphQL", "@apollo/client": "Apollo GraphQL",
    "jquery": "jQuery", "@tensorflow/tfjs": "TensorFlow", "leaflet": "Leaflet", "mapbox-gl": "Mapbox",
    "fastapi": "FastAPI", "flask": "Flask", "django": "Django", "djangorestframework": "Django REST",
    "gunicorn": "Gunicorn", "streamlit": "Streamlit", "gradio": "Gradio", "numpy": "NumPy",
    "pandas": "Pandas", "scipy": "SciPy", "matplotlib": "Matplotlib", "seaborn": "Seaborn",
    "plotly": "Plotly", "scikit-learn": "scikit-learn", "sklearn": "scikit-learn",
    "tensorflow": "TensorFlow", "tensorflow-cpu": "TensorFlow", "tf-keras": "Keras", "keras": "Keras",
    "torch": "PyTorch", "torchvision": "PyTorch", "lightning": "Lightning", "pytorch-lightning": "Lightning",
    "transformers": "HuggingFace", "huggingface-hub": "HuggingFace", "huggingface_hub": "HuggingFace",
    "datasets": "HuggingFace", "opencv-python": "OpenCV", "opencv-python-headless": "OpenCV",
    "opencv-contrib-python": "OpenCV", "anthropic": "Claude", "google-generativeai": "Google Gemini",
    "google-genai": "Google Gemini", "ollama": "Ollama", "supabase": "Supabase",
    "google-cloud-*": "Google Cloud", "boto3": "AWS", "sqlalchemy": "SQLAlchemy", "psycopg2": "PostgreSQL",
    "psycopg2-binary": "PostgreSQL", "psycopg": "PostgreSQL", "pymongo": "MongoDB", "celery": "Celery",
    "pytest": "PyTest", "jupyter": "Jupyter", "notebook": "Jupyter", "jupyterlab": "Jupyter",
    "ipykernel": "Jupyter", "kaggle": "Kaggle", "selenium": "Selenium", "scrapy": "Scrapy",
    "beautifulsoup4": "BeautifulSoup", "rpi.gpio": "Raspberry Pi", "gpiozero": "Raspberry Pi",
    "picamera2": "Raspberry Pi", "pyserial": "Arduino", "ultralytics": "Ultralytics", "mediapipe": "MediaPipe",
    "onnx": "ONNX", "onnxruntime": "ONNX", "xgboost": "XGBoost", "wandb": "Weights & Biases",
    "mlflow": "MLflow", "pydantic": "Pydantic", "sentry-sdk": "Sentry", "polars": "Polars",
    "pygame": "Pygame", "discord.py": "Discord", "spotipy": "Spotify", "langgraph": "LangChain",
}

# Files whose presence shows a tool was used. Matched against paths; '*' matches within a path segment.
TOOL_SIGNALS = [
    (r"^\.github/workflows/", "GitHub Actions", "dev"), (r"(^|/)Dockerfile", "Docker", "core"),
    (r"(^|/)docker-compose[^/]*\.ya?ml$", "Docker", "core"), (r"(^|/)vercel\.json$", "Vercel", "core"),
    (r"(^|/)netlify\.toml$", "Netlify", "core"), (r"(^|/)firebase\.json$", "Firebase", "core"),
    (r"(^|/)render\.yaml$", "Render", "core"), (r"(^|/)Procfile$", "Heroku", "core"),
    (r"\.ipynb$", "Jupyter", "core"), (r"\.ino$", "Arduino", "core"), (r"(^|/)platformio\.ini$", "PlatformIO", "core"),
    (r"(^|/)CMakeLists\.txt$", "CMake", "dev"), (r"(^|/)bun\.lockb?$", "Bun", "dev"),
    (r"(^|/)pnpm-lock\.yaml$", "pnpm", "dev"), (r"(^|/)yarn\.lock$", "Yarn", "dev"),
    (r"(^|/)package-lock\.json$", "npm", "dev"), (r"(^|/)uv\.lock$", "uv", "dev"),
    (r"(^|/)poetry\.lock$", "Poetry", "dev"), (r"(^|/)environment\.ya?ml$", "Anaconda", "dev"),
    (r"(^|/)requirements[^/]*\.txt$", "PyPI", "dev"), (r"(^|/)(\.?eslint[^/]*|eslint\.config\.[a-z]+)$", "ESLint", "dev"),
    (r"(^|/)\.prettierrc", "Prettier", "dev"), (r"(^|/)components\.json$", "shadcn/ui", "core"),
    (r"(^|/)tailwind\.config\.", "Tailwind CSS", "core"), (r"(^|/)vite\.config\.", "Vite", "core"),
    (r"(^|/)next\.config\.", "Next.js", "core"), (r"(^|/)tsconfig\.json$", "TypeScript", "core"),
    (r"(^|/)CLAUDE\.md$|^\.claude/", "Claude", "dev"), (r"^\.cursor/|(^|/)\.cursorrules$", "Cursor", "dev"),
    (r"^\.github/copilot-instructions\.md$", "GitHub Copilot", "dev"), (r"^\.vscode/", "Visual Studio Code", "dev"),
    (r"(^|/)supabase/", "Supabase", "core"), (r"(^|/)schema\.prisma$", "Prisma", "core"),
    (r"\.tex$", "LaTeX", "core"), (r"(^|/)pytest\.ini$|(^|/)conftest\.py$", "PyTest", "dev"),
]

# Manifest and config files worth reading during the first pass.
MANIFEST_PATTERNS = [
    r"(^|/)package\.json$", r"(^|/)requirements[^/]*\.txt$", r"(^|/)pyproject\.toml$", r"(^|/)Pipfile$",
    r"(^|/)environment\.ya?ml$", r"(^|/)setup\.(py|cfg)$", r"(^|/)Cargo\.toml$", r"(^|/)go\.mod$",
    r"(^|/)pom\.xml$", r"(^|/)build\.gradle(\.kts)?$", r"(^|/)Gemfile$", r"(^|/)composer\.json$",
    r"(^|/)platformio\.ini$", r"(^|/)CMakeLists\.txt$", r"(^|/)Makefile$", r"(^|/)Dockerfile[^/]*$",
    r"(^|/)docker-compose[^/]*\.ya?ml$", r"(^|/)vercel\.json$", r"(^|/)netlify\.toml$", r"(^|/)firebase\.json$",
    r"(^|/)render\.yaml$", r"(^|/)fly\.toml$", r"(^|/)Procfile$", r"(^|/)app\.yaml$", r"^\.github/workflows/",
    r"(^|/)\.env\.(example|sample|template)$", r"(^|/)[^/]*\.env\.example$",
]

# Environment-variable templates only; real .env files hold secrets and are never opened.
ENV_TEMPLATE = re.compile(r"(^|/)(\.env\.(example|sample|template)|[^/]*\.env\.example)$")
ENV_PATTERNS = [
    re.compile(r"process\.env\.([A-Z][A-Z0-9_]+)"), re.compile(r"process\.env\[['\"]([A-Z0-9_]+)['\"]\]"),
    re.compile(r"import\.meta\.env\.([A-Z][A-Z0-9_]+)"), re.compile(r"os\.environ\[['\"]([A-Z0-9_]+)['\"]\]"),
    re.compile(r"(?:os\.environ\.get|os\.getenv|getenv)\(\s*['\"]([A-Z0-9_]+)['\"]"),
    re.compile(r"Deno\.env\.get\(\s*['\"]([A-Z0-9_]+)['\"]"),
]

# Python files that usually start an app.
ENTRY_NAMES = {"main.py", "app.py", "server.py", "run.py", "manage.py", "wsgi.py", "asgi.py", "cli.py"}

# Keywords that identify a LICENSE file's type.
LICENSE_SIGNATURES = [
    ("MIT", r"Permission is hereby granted, free of charge"), ("Apache-2.0", r"Apache License"),
    ("GPL-3.0", r"GNU GENERAL PUBLIC LICENSE\s+Version 3"), ("GPL-2.0", r"GNU GENERAL PUBLIC LICENSE\s+Version 2"),
    ("LGPL", r"GNU LESSER GENERAL PUBLIC LICENSE"), ("AGPL-3.0", r"GNU AFFERO GENERAL PUBLIC LICENSE"),
    ("MPL-2.0", r"Mozilla Public License"), ("BSD-3-Clause", r"Neither the name of"),
    ("BSD-2-Clause", r"Redistribution and use in source and binary forms"), ("ISC", r"\bISC License\b"),
    ("Unlicense", r"unlicense\.org"), ("CC0-1.0", r"CC0 1\.0"),
]


def run_git(repo, *args):
    try:
        result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=60)
        return result.stdout if result.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def repo_name(repo):
    """Name from the git remote (what GitHub shows), else the folder name."""
    url = (run_git(repo, "remote", "get-url", "origin") or "").strip()
    if url:
        return re.sub(r"\.git$", "", url.rstrip("/").split("/")[-1].split(":")[-1])
    return Path(repo).resolve().name


def norm_name(text):
    """Name key that ignores case, spaces, hyphens, and underscores."""
    return re.sub(r"[^a-z0-9]", "", text.lower())


def skipped(path):
    return any(part in SKIP_DIRS or part.endswith(".egg-info") for part in Path(path).parts)


def list_files(repo):
    """Repository files as forward-slash paths: git's tracked and unignored files, else a filtered walk."""
    out = run_git(repo, "ls-files", "--cached", "--others", "--exclude-standard")
    if out is not None and out.strip():
        files = [f for f in out.splitlines() if f and not skipped(f)]
        return sorted(f for f in files if (Path(repo) / f).is_file())
    files = []
    for root, dirs, names in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.endswith(".egg-info")]
        for name in names:
            rel = os.path.relpath(os.path.join(root, name), repo).replace(os.sep, "/")
            files.append(rel)
    return sorted(files)


def list_dirs(files):
    """Directories that hold files, minus hidden ones a reader doesn't need."""
    dirs = set()
    for f in files:
        parts = f.split("/")[:-1]
        for i in range(1, len(parts) + 1):
            prefix = parts[:i]
            if any(p.startswith(".") and p not in KEEP_HIDDEN for p in prefix):
                break
            dirs.add("/".join(prefix))
    return sorted(dirs)


def read_text(repo, rel, limit=MAX_SCAN_BYTES):
    path = Path(repo) / rel
    try:
        if path.stat().st_size > limit:
            return None
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def match_package(name):
    name = name.lower().strip()
    if name in PACKAGE_TO_TECH:
        return PACKAGE_TO_TECH[name]
    for key, tech in PACKAGE_TO_TECH.items():
        if key.endswith("*") and name.startswith(key[:-1]):
            return tech
    return None


def parse_requirements(text):
    names = []
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        m = re.match(r"([A-Za-z0-9_.\-\[\]]+)", line)
        if m:
            names.append(re.sub(r"\[.*\]", "", m.group(1)))
    return names


def parse_pyproject(text):
    try:
        import tomllib  # Python 3.11+
        data = tomllib.loads(text)
    except Exception:
        return re.findall(r'^\s*"([A-Za-z0-9_.\-]+)', text, re.M)
    deps = list(data.get("project", {}).get("dependencies", []))
    for group in data.get("project", {}).get("optional-dependencies", {}).values():
        deps += group
    deps += list(data.get("tool", {}).get("poetry", {}).get("dependencies", {}).keys())
    return [re.split(r"[<>=!~;\[ ]", d, maxsplit=1)[0] for d in deps if d and d.lower() != "python"]


def collect(repo, files):
    """Everything scan.md reports, gathered in one pass over the file list."""
    info = {"manifests": [], "packages": {}, "scripts": {}, "techs": {}, "env": {}, "entries": [],
            "images": [], "agent_docs": [], "readmes": [], "license": None, "license_field": None}

    def add_tech(name, kind, why):
        entry = info["techs"].setdefault(name, {"kind": kind, "why": []})
        if kind == "core":
            entry["kind"] = "core"
        if why not in entry["why"]:
            entry["why"].append(why)

    # Config files such as eslint.config.mjs don't make JavaScript part of the stack.
    ext_counts = Counter(Path(f).suffix.lower() for f in files
                         if not CONFIG_FILE.search(f) and not Path(f).name.startswith("."))
    for ext, lang in LANGUAGE_BY_EXT.items():
        if ext_counts.get(ext, 0) >= MIN_LANGUAGE_FILES or (ext in (".ino", ".ipynb") and ext_counts.get(ext)):
            add_tech(lang, "core", f"{ext_counts[ext]} {ext} files")

    for f in files:
        name = Path(f).name
        if any(re.search(p, f) for p in MANIFEST_PATTERNS):
            info["manifests"].append(f)
        for pattern, tech, kind in TOOL_SIGNALS:
            if re.search(pattern, f):
                add_tech(tech, kind, f)
        if f in AGENT_DOCS or f.startswith(".cursor/rules/"):
            info["agent_docs"].append(f)
        if name.lower().startswith("readme"):
            info["readmes"].append(f)
        if Path(f).suffix.lower() in IMAGE_EXTS:
            info["images"].append(f)
        if name in ENTRY_NAMES and f.count("/") <= 2:
            info["entries"].append(f)
        if re.match(r"^(LICEN[CS]E|COPYING)(\.md|\.txt)?$", f, re.I):
            text = read_text(repo, f) or ""
            info["license"] = next((lic for lic, sig in LICENSE_SIGNATURES if re.search(sig, text)), "unknown type")

    if run_git(repo, "rev-parse", "--is-inside-work-tree"):
        add_tech("Git", "dev", "git repository")
        if "github.com" in (run_git(repo, "remote", "get-url", "origin") or ""):
            add_tech("GitHub", "dev", "remote is on github.com")

    for f in info["manifests"]:
        text = read_text(repo, f)
        if text is None:
            continue
        names = []
        if f.endswith("package.json"):
            try:
                data = json.loads(text)
            except ValueError:
                data = {}
            names = list(data.get("dependencies", {})) + list(data.get("devDependencies", {}))
            if data.get("scripts"):
                info["scripts"][f] = data["scripts"]
            if data.get("license") and not info["license_field"]:
                info["license_field"] = f"{data['license']} (package.json)"
            if data.get("engines", {}).get("node"):
                add_tech("Node.js", "core", f"{f} engines.node")
        elif re.search(r"requirements[^/]*\.txt$", f):
            names = parse_requirements(text)
        elif f.endswith("pyproject.toml"):
            names = parse_pyproject(text)
        if names:
            info["packages"][f] = names
        for pkg in names:
            tech = match_package(pkg)
            if tech:
                add_tech(tech, "core" if tech not in ("ESLint", "Prettier", "Jest", "Vitest", "PyTest",
                                                      "Cypress", "Playwright") else "dev", f"{pkg} in {f}")
        if ENV_TEMPLATE.search(f):
            for m in re.finditer(r"^\s*([A-Z][A-Z0-9_]+)\s*=", text, re.M):
                info["env"].setdefault(m.group(1), set()).add(f"template {f}")
        if "Dockerfile" in f and HF_SPACES_PORT in text:
            add_tech("HuggingFace", "core", f"{f} serves on port {HF_SPACES_PORT}, the Hugging Face Spaces port")

    for f in files:
        if Path(f).suffix.lower() not in SOURCE_EXTS and not f.endswith((".json", ".toml", ".yaml", ".yml")):
            continue
        text = read_text(repo, f)
        if not text:
            continue
        for pattern in ENV_PATTERNS:
            for m in pattern.finditer(text):
                info["env"].setdefault(m.group(1), set()).add(f)
        if f.endswith(".py") and f.count("/") <= 2 and "__main__" in text and f not in info["entries"]:
            info["entries"].append(f)
    return info


def biggest_sources(repo, files):
    sized = []
    for f in files:
        if Path(f).suffix.lower() in SOURCE_EXTS:
            try:
                sized.append((Path(repo, f).stat().st_size, f))
            except OSError:
                pass
    return [f for _, f in sorted(sized, reverse=True)[:TOP_SOURCE_FILES]]


def tree_lines(dirs, files, root_files):
    """Starter layout.txt: every directory, then root files a reader may care about."""
    lines = [f"{d}/ :: " for d in dirs]
    lines += [f"{f} :: " for f in root_files]
    return lines


def root_files_of_interest(files):
    skip = re.compile(r"^(README|LICEN[CS]E|COPYING)|\.lock$|-lock\.(json|yaml)$|^bun\.lockb$", re.I)
    out = []
    for f in files:
        if "/" in f:
            continue
        if f.startswith(".") and not ENV_TEMPLATE.search(f):
            continue
        if skip.search(f):
            continue
        out.append(f)
    return out


def write_scan(repo, out_dir):
    files = list_files(repo)
    if not files:
        sys.exit(f"No files found in {repo}. Check the path.")
    dirs = list_dirs(files)
    name = repo_name(repo)
    info = collect(repo, files)
    catalog = badges.load_catalog()
    index = badges.build_index(catalog)

    md = [f"# Scan of {name}", "", f"Repo path: `{Path(repo).resolve()}`", f"Repo name (H1 must match): **{name}**",
          f"Files: {len(files)} · Directories: {len(dirs)}", ""]
    folder = Path(repo).resolve().name
    if norm_name(folder) != norm_name(name):
        md += [f"The local folder is `{folder}` but the GitHub repo is `{name}`. The H1 follows GitHub; tell the user "
               "about the mismatch in case one of them should be renamed.", ""]
    verdict = ("include it" if len(dirs) >= LAYOUT_MIN_DIRS
               else f"skip it, fewer than {LAYOUT_MIN_DIRS} directories")
    md += [f"Repository Layout: **{verdict}** ({len(dirs)} directories).", ""]

    md += ["## Read first (pass 1)", ""]
    if info["agent_docs"]:
        md.append("Agent docs (useful but often stale; verify claims in code): "
                  + ", ".join(f"`{d}`" for d in info["agent_docs"]))
    if info["readmes"]:
        md.append("Existing READMEs (mine for links, awards, setup facts): " + ", ".join(f"`{r}`" for r in info["readmes"]))
    md.append("Manifests and configs: " + (", ".join(f"`{m}`" for m in info["manifests"]) or "none found"))
    md.append("Entry points: " + (", ".join(f"`{e}`" for e in info["entries"]) or "none found by name"))
    md.append("Largest source files: " + ", ".join(f"`{f}`" for f in biggest_sources(repo, files)))
    md.append("")

    md += ["## Badge candidates", "",
           "Confirm each in the code before using it; a dependency can be installed but unused.", ""]
    for kind, title in (("core", "Stack (languages, frameworks, services)"), ("dev", "Dev tools (padding toward 16)")):
        md.append(f"**{title}**")
        md.append("")
        rows = [(t, v) for t, v in sorted(info["techs"].items(), key=lambda kv: kv[0].lower()) if v["kind"] == kind]
        for tech, v in rows:
            badge = badges.lookup(tech, index)
            where = ("Badges4" if badge["source"] == "badges4" else "Ileriayo fallback") if badge else "NO BADGE"
            md.append(f"- {tech} [{where}] (from {', '.join(v['why'][:3])})")
        if not rows:
            md.append("- none detected")
        md.append("")
    md += ["Other dev tools to ask about if the stack is short of 16: the editor or IDE (Visual Studio Code, "
           "Cursor), AI coding tools (Claude, GitHub Copilot), the OS it was built on, Postman, Figma.", ""]

    md += ["## Dependencies", ""]
    for f, names in info["packages"].items():
        md.append(f"- `{f}`: {', '.join(names[:60])}" + (" ..." if len(names) > 60 else ""))
    md.append("")

    md += ["## Run commands", ""]
    for f, scripts in info["scripts"].items():
        md.append(f"- `{f}` scripts: " + "; ".join(f"`{k}`: `{v}`" for k, v in scripts.items()))
    for f in info["manifests"]:
        if re.search(r"(Dockerfile|Procfile|Makefile)", f):
            text = read_text(repo, f) or ""
            cmds = re.findall(r"^(?:CMD|ENTRYPOINT|web:|worker:)\s*(.+)$", text, re.M)
            targets = re.findall(r"^([A-Za-z][\w-]*):(?!=)", text, re.M) if f.endswith("Makefile") else []
            if cmds or targets:
                md.append(f"- `{f}`: " + "; ".join(cmds + [f"make {t}" for t in targets[:10]]))
    deploy = [t for t in ("Vercel", "Firebase", "Netlify", "Docker", "Heroku", "Render", "HuggingFace")
              if t in info["techs"]]
    md.append("- Production targets detected: " + (", ".join(deploy) if deploy else
              "none (ask the user how it is deployed, or skip the production commands if it isn't)"))
    md.append("")

    md += ["## Environment variables", "", "Names only. Never copy values from any .env file into the README.", ""]
    for var in sorted(info["env"]):
        where = sorted(info["env"][var])
        md.append(f"- `{var}`: {', '.join(where[:3])}" + (" ..." if len(where) > 3 else ""))
    if not info["env"]:
        md.append("- none found")
    md.append("")

    md += ["## Images in the repo", "",
           "Use one only after the user says yes. Ask about screenshots before taking any.", ""]
    by_dir = {}
    for img in info["images"]:
        by_dir.setdefault(img.rsplit("/", 1)[0] if "/" in img else ".", []).append(img)
    listed = 0
    for folder, imgs in by_dir.items():
        if len(imgs) > IMAGE_DIR_LIST_LIMIT:
            md.append(f"- `{folder}/`: {len(imgs)} images (asset or dataset folder, e.g. `{imgs[0]}`)")
            continue
        for img in imgs:
            if listed >= MAX_IMAGES:
                break
            size = Path(repo, img).stat().st_size // 1024
            md.append(f"- `{img}` ({size} KB)")
            listed += 1
    if not info["images"]:
        md.append("- none")
    md.append("")

    lic = info["license"] or "no LICENSE file"
    md += ["## License", "", f"- LICENSE file: {lic}" + (f"; {info['license_field']}" if info["license_field"] else ""), ""]

    md += ["## Directories", "", "```"] + [f"{d}/" for d in dirs] + ["```", ""]

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "scan.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    layout = tree_lines(dirs, files, root_files_of_interest(files))
    (out_dir / "layout.txt").write_text(
        "# One entry per line: path :: 4-7 word description. Every directory is listed; add key files,\n"
        "# remove root files a reader doesn't need. Render: python scan_repo.py REPO --render layout.txt\n"
        + "\n".join(layout) + "\n", encoding="utf-8")

    core = sum(1 for v in info["techs"].values() if v["kind"] == "core")
    print(f"Repo: {name} · {len(files)} files · {len(dirs)} directories · Repository Layout: {verdict}")
    if norm_name(folder) != norm_name(name):
        print(f"Note: the folder is '{folder}' but the GitHub repo is '{name}'; the H1 follows GitHub.")
    print(f"Badge candidates: {core} stack, {len(info['techs']) - core} dev tools · License: {lic}")
    print(f"Wrote {out_dir / 'scan.md'} and {out_dir / 'layout.txt'}")


def parse_layout(path):
    entries = []
    for n, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "::" not in line:
            entries.append((n, line, None))
            continue
        p, desc = line.split("::", 1)
        entries.append((n, p.strip(), desc.strip()))
    return entries


def render_layout(repo, layout_path):
    files = list_files(repo)
    file_set, dir_set = set(files), set(list_dirs(files))
    all_dirs = {"/".join(f.split("/")[:i]) for f in files for i in range(1, f.count("/") + 1)}
    errors, warnings = [], []
    nodes = {}  # path -> (is_dir, description)

    for n, p, desc in parse_layout(layout_path):
        # Drop only a leading "./" so dotfiles and .github/ keep their names.
        clean = re.sub(r"^\./", "", p.strip()).rstrip("/")
        if desc is None:
            errors.append(f"line {n}: '{p}' has no ' :: description'.")
            continue
        if clean in file_set:
            is_dir = False
        elif clean in all_dirs:
            is_dir = True
        else:
            errors.append(f"line {n}: '{p}' does not exist in the repo.")
            continue
        words = len(desc.split())
        if not DESC_MIN_WORDS <= words <= DESC_MAX_WORDS:
            errors.append(f"line {n}: '{p}' description has {words} words; it needs {DESC_MIN_WORDS}-{DESC_MAX_WORDS}.")
        nodes[clean] = (is_dir, desc)

    for path in list(nodes):
        parts = path.split("/")
        for i in range(1, len(parts)):
            parent = "/".join(parts[:i])
            if parent not in nodes:
                errors.append(f"'{parent}/' is missing but '{path}' is inside it; add a line for it.")
                nodes[parent] = (True, "")

    missing = sorted(d for d in dir_set if d not in nodes)
    if missing:
        warnings.append("Directories not in the layout (the section lists every directory): "
                        + ", ".join(f"{d}/" for d in missing[:20]) + (" ..." if len(missing) > 20 else ""))

    children = {}
    for path, (is_dir, _) in nodes.items():
        parent = path.rsplit("/", 1)[0] if "/" in path else ""
        children.setdefault(parent, []).append(path)

    rows = [(f"{repo_name(repo)}/", None)]

    def walk(parent, prefix):
        kids = sorted(children.get(parent, []), key=lambda p: (not nodes[p][0], p.lower()))
        for i, path in enumerate(kids):
            last = i == len(kids) - 1
            is_dir, desc = nodes[path]
            label = path.rsplit("/", 1)[-1] + ("/" if is_dir else "")
            rows.append((prefix + ("└── " if last else "├── ") + label, desc))
            if is_dir:
                walk(path, prefix + ("    " if last else "│   "))

    walk("", "")
    width = max(len(left) for left, desc in rows if desc is not None) + 2
    lines = [left if desc is None else f"{left.ljust(width)}<- {desc}" for left, desc in rows]
    wide = [l for l in lines if len(l) > MAX_LAYOUT_WIDTH]
    if wide:
        warnings.append(f"{len(wide)} lines are wider than {MAX_LAYOUT_WIDTH} characters; shorten names or descriptions.")

    for e in errors:
        print(f"ERROR {e}")
    for w in warnings:
        print(f"WARNING {w}")
    if errors:
        print("Nothing rendered. Fix layout.txt and run again.")
        return 1
    print("```")
    print("\n".join(lines))
    print("```")
    return 0


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", help="path to the repository root")
    ap.add_argument("--out", help="work directory for scan.md and layout.txt (default: system temp folder)")
    ap.add_argument("--render", help="layout.txt to render as the Repository Layout code block")
    args = ap.parse_args()

    repo = Path(args.repo)
    if not repo.is_dir():
        sys.exit(f"Not a directory: {repo}")
    if args.render:
        sys.exit(render_layout(repo, args.render))
    out_dir = Path(args.out) if args.out else Path(tempfile.gettempdir()) / "readme-work" / repo_name(repo)
    write_scan(repo, out_dir)


if __name__ == "__main__":
    main()
