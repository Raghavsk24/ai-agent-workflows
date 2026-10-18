"""Find, render, and refresh Tech Stack badges from the references/badges.json"""

import argparse
import datetime
import difflib
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

# Catalog bundled with the skill, one directory up from scripts/.
CATALOG_PATH = Path(__file__).resolve().parent.parent / "references" / "badges.json"

# Lookup order: the first source that has a badge wins.
SOURCES = {
    "badges4": {
        "repo": "https://github.com/alexandresanlim/Badges4-README.md-Profile",
        "raw": "https://raw.githubusercontent.com/alexandresanlim/Badges4-README.md-Profile/master/README.md",
    },
    "ileriayo": {
        "repo": "https://github.com/Ileriayo/markdown-badges",
        "raw": "https://raw.githubusercontent.com/Ileriayo/markdown-badges/master/README.md",
    },
}

# Layout rule: every Tech Stack has exactly 4 rows of at least 4 badges.
ROW_COUNT = 4
MIN_PER_ROW = 4

# Close matches shown when a name is not in either catalog.
MAX_SUGGESTIONS = 6

# Seconds to wait for GitHub during `update`; the READMEs are about 300 KB.
FETCH_TIMEOUT = 30

# Other names people use for a technology, mapped to the catalog's normalized name.
ALIASES = {
    "js": "javascript", "ts": "typescript", "py": "python", "golang": "go",
    "node": "nodejs", "next": "nextjs", "nextdotjs": "nextjs", "reactjs": "react",
    "vue": "vuejs", "vuedotjs": "vuejs", "tailwind": "tailwindcss", "shadcn": "shadcnui",
    "postgres": "postgresql", "psql": "postgresql", "mongo": "mongodb",
    "sklearn": "scikitlearn", "tf": "tensorflow", "torch": "pytorch", "hf": "huggingface",
    "huggingfacespaces": "huggingface", "vscode": "visualstudiocode", "gcp": "googlecloud",
    "googlecloudplatform": "googlecloud", "ghactions": "githubactions", "rpi": "raspberrypi",
    "raspberry": "raspberrypi", "opencvpython": "opencv", "cplusplus": "c++", "cpp": "c++",
    "csharp": "c#", "html": "html5", "css": "css3", "sqlite3": "sqlite", "anthropic": "claude",
    "claudeapi": "claude", "geminiapi": "googlegemini", "gemini": "googlegemini",
    "firestore": "firebase", "firebasefunctions": "firebase", "firebaseauth": "firebase",
    "firebasehosting": "firebase", "python3": "python", "d3": "d3js", "aws": "amazonwebservices",
    "azure": "microsoftazure", "bash": "gnubash", "shell": "shellscript", "pip": "pypi",
    "esp32": "espressif", "esp8266": "espressif", "jetson": "nvidia", "jetsonnano": "nvidia",
    "macos": "macos", "osx": "macos", "vertexai": "googlecloud",
}

# A trailing version such as ' 16', '_3.11' or ' v4' after a name; the separator keeps 'D3' intact.
VERSION_SUFFIX = re.compile(r"[\s_-]+v?\d+(\.\d+)*$", re.I)


def norm(text):
    """Comparison key: lowercase letters, digits, + and # only."""
    return re.sub(r"[^a-z0-9+#]", "", (text or "").lower())


def clean_url(url):
    """Normalize a badge URL copied from either README so equal badges compare equal."""
    url = (url or "").strip().strip("`").lstrip("!").strip()
    url = url.rstrip("\"')")
    url = url.replace("&amp;", "&").replace(" ", "%20")
    return url


def label_from_url(url):
    """Badge text from a shields-style URL: /badge/<label>-<color> or /badge/<label>-<message>-<color>."""
    m = re.search(r"/badge/([^?#]+)", url)
    if not m:
        return ""
    path = re.sub(r"\.svg$", "", m.group(1))

    # Shields escapes: '--' is a literal dash, '__' a literal underscore, '_' a space.
    path = path.replace("--", "\x00").replace("__", "\x01")
    parts = [p for p in path.split("-")]
    text_parts = parts[:-1] if len(parts) > 1 else parts
    text = " ".join(p for p in text_parts if p)
    text = urllib.parse.unquote(text).replace("_", " ").replace("\x00", "-").replace("\x01", "_")
    return re.sub(r"\s+", " ", text).strip()


def logo_from_url(url):
    m = re.search(r"[?&]logo=([^&#]*)", url)
    return urllib.parse.unquote(m.group(1)) if m else ""


def parse_badges4(text):
    """Rows of the Badges4 README: '| <img src="URL"> | `URL` |' under '## <emoji> Category' headings."""
    badges, category = [], None
    for line in text.splitlines():
        heading = re.match(r"^##\s+(.*?)\s*\[", line)
        if heading:
            category = re.sub(r"^[^\w(]+", "", heading.group(1)).strip()
            continue
        if not line.startswith("|") or category is None:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        img = re.search(r'<img[^>]*?src\s*=\s*"([^"]+)"', cells[0]) or re.search(r"<img[^>]*?src\s*=\s*'([^']+)'", cells[0])
        copy = re.search(r"`\s*!?\s*(https?://[^`]+?)\s*`", cells[1])
        urls = [clean_url(u.group(1)) for u in (img, copy) if u]
        urls = [u for u in dict.fromkeys(urls) if "/badge/" in u]
        if not urls:
            continue
        badges.append({"name": label_from_url(urls[0]), "category": category, "source": "badges4",
                       "url": urls[0], "variants": urls[1:], "logo": logo_from_url(urls[0])})
    return badges


def parse_ileriayo(text):
    """Rows of the Ileriayo README: '| Name | ![Alt](URL) | `![Alt](URL)` |' under '### <emoji> Category' headings."""
    badges, category = [], None
    for line in text.splitlines():
        heading = re.match(r"^###\s+(.*)$", line)
        if heading:
            category = re.sub(r"^[^\w(]+", "", heading.group(1)).strip()
            continue
        if not line.startswith("|") or category is None:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        shown = re.search(r"!\[[^\]]*\]\((https?://[^)\s]+)\)", cells[1])
        copy = re.search(r"!\[[^\]]*\]\((https?://[^)\s]+)\)", cells[2]) if len(cells) > 2 else None
        urls = [clean_url(u.group(1)) for u in (shown, copy) if u]
        urls = [u for u in dict.fromkeys(urls) if "/badge/" in u]
        if not urls or not cells[0] or set(cells[0]) <= set("-: "):
            continue
        badges.append({"name": cells[0], "category": category, "source": "ileriayo",
                       "url": urls[0], "variants": urls[1:], "logo": logo_from_url(urls[0])})
    return badges


def load_catalog():
    if not CATALOG_PATH.is_file():
        sys.exit(f"Badge catalog not found at {CATALOG_PATH}. Run: python badges.py update")
    with open(CATALOG_PATH, encoding="utf-8") as f:
        return json.load(f)


def build_index(catalog):
    """Map each normalized name, and each logo slug as a weaker key, to its badges in lookup order."""
    by_name, by_logo = {}, {}
    order = {s: i for i, s in enumerate(SOURCES)}
    for badge in sorted(catalog["badges"], key=lambda b: order.get(b["source"], 99)):
        logo_key = norm(badge.get("logo"))

        # Names in other scripts (such as Cyrillic) normalize to nothing; fall back to the logo slug.
        name_key = norm(badge["name"]) or logo_key
        if name_key:
            by_name.setdefault(name_key, []).append(badge)
        if logo_key:
            by_logo.setdefault(logo_key, []).append(badge)
    return by_name, by_logo


def known_urls(catalog):
    """Every URL either repository shows or offers to copy, normalized."""
    urls = set()
    for badge in catalog["badges"]:
        urls.add(clean_url(badge["url"]))
        urls.update(clean_url(v) for v in badge.get("variants", []))
    return urls


def lookup(name, index):
    """The badge for a technology name, or None. Badges4 wins over Ileriayo."""
    by_name, _ = index
    key = norm(name)
    candidates = [key, ALIASES.get(key, "")]

    # 'Next.js 16' or 'Python 3.11' should still find the unversioned badge.
    stripped = norm(VERSION_SUFFIX.sub("", name.strip()))
    if stripped and stripped != key:
        candidates += [stripped, ALIASES.get(stripped, "")]
    for k in candidates:
        if k and k in by_name:
            return by_name[k][0]
    return None


def suggest(name, catalog, index):
    """Closest catalog names, including badges whose logo matches the query."""
    by_name, by_logo = index
    key = norm(name)
    names = list(by_name)

    # A badge drawn with the query's logo (ChatGPT for 'openai') is the strongest hint, so it goes first.
    found = list(by_logo.get(key, []))
    picks = difflib.get_close_matches(key, names, n=MAX_SUGGESTIONS, cutoff=0.6)
    picks += [n for n in names if len(key) >= 3 and len(n) >= 3 and (key in n or n in key) and n not in picks]
    found += [by_name[n][0] for n in picks if by_name[n][0] not in found]
    seen, out = set(), []
    for badge in found:
        if badge["name"] not in seen:
            seen.add(badge["name"])
            out.append(badge)
    return out[:MAX_SUGGESTIONS]


def markdown(alt, badge):
    return f"![{alt.strip()}]({badge['url']})"


def describe(badge):
    where = "Badges4" if badge["source"] == "badges4" else "Ileriayo (fallback)"
    return f"{badge['name']} [{where}, {badge['category']}]"


def cmd_find(args):
    catalog = load_catalog()
    index = build_index(catalog)
    missing = 0
    for name in args.names:
        badge = lookup(name, index)
        if badge:
            print(f"FOUND {name}: {describe(badge)}\n  {markdown(name, badge)}")
            continue
        missing += 1
        print(f"NOT FOUND {name}: in neither Badges4 nor Ileriayo/markdown-badges.")
        options = suggest(name, catalog, index)
        if options:
            print("  Closest badges: " + "; ".join(describe(b) for b in options))
        print("  If the user asked for this badge, say it can't be added and ask them to pick one from "
              f"{SOURCES['badges4']['repo']} (or {SOURCES['ileriayo']['repo']}).")
    return 1 if missing else 0


def cmd_render(args):
    catalog = load_catalog()
    index = build_index(catalog)
    rows = [[n.strip() for n in row.split(",") if n.strip()] for row in args.row]
    errors, warnings = [], []
    if len(rows) != ROW_COUNT:
        errors.append(f"{len(rows)} rows given; the Tech Stack always has exactly {ROW_COUNT}. "
                      "If the real stack is short, add dev tools the project genuinely uses (see scan.md).")

    rendered, seen, sources = [], {}, {"badges4": 0, "ileriayo": 0}
    for i, row in enumerate(rows, 1):
        if len(row) < MIN_PER_ROW:
            errors.append(f"Row {i} has {len(row)} badges; every row needs at least {MIN_PER_ROW}.")
        line = []
        for name in row:
            badge = lookup(name, index)
            if not badge:
                options = suggest(name, catalog, index)
                hint = f" Closest: {'; '.join(describe(b) for b in options)}." if options else ""
                errors.append(f"Row {i}: '{name}' is in neither repository.{hint}")
                continue
            if badge["url"] in seen:
                errors.append(f"Row {i}: '{name}' repeats the badge already used for '{seen[badge['url']]}'.")
                continue
            seen[badge["url"]] = name
            sources[badge["source"]] += 1
            line.append(markdown(name, badge))
        rendered.append(line)

    counts = [len(r) for r in rows]
    if len(counts) == ROW_COUNT and max(counts[0], counts[-1]) > min(counts[1:-1]):
        warnings.append(f"Row sizes are {counts}. The usual shape puts the shorter rows first and last "
                        "and the longer rows in the middle.")

    for e in errors:
        print(f"ERROR {e}")
    for w in warnings:
        print(f"WARNING {w}")
    if errors:
        print("Nothing rendered. Fix the errors above and run again.")
        return 1

    print(f"OK {sum(counts)} badges: {sources['badges4']} from Badges4, {sources['ileriayo']} from the Ileriayo fallback.\n")
    print('<div align="center">\n')
    print("\n\n".join(" ".join(line) for line in rendered))
    print("\n</div>")
    return 0


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "create-readme-skill"})
    with urllib.request.urlopen(request, timeout=FETCH_TIMEOUT) as response:
        return response.read().decode("utf-8", errors="replace")


def cmd_update(args):
    texts = {}
    for key, path in (("badges4", args.badges4), ("ileriayo", args.ileriayo)):
        try:
            texts[key] = Path(path).read_text(encoding="utf-8") if path else fetch(SOURCES[key]["raw"])
        except Exception as exc:  # network blocked, file missing, or GitHub down
            print(f"Could not read the {key} README ({exc}). The bundled catalog is unchanged.")
            return 1

    badges = parse_badges4(texts["badges4"]) + parse_ileriayo(texts["ileriayo"])
    counts = {s: sum(1 for b in badges if b["source"] == s) for s in SOURCES}
    if min(counts.values()) < 100:  # both READMEs list several hundred; fewer means the format changed
        print(f"Parsed only {counts}. A README format probably changed; the bundled catalog is unchanged.")
        return 1

    catalog = {
        "generated": datetime.date.today().isoformat(),
        "note": "Generated by scripts/badges.py update. Query it with badges.py; do not edit by hand.",
        "sources": {s: {"repo": SOURCES[s]["repo"], "count": counts[s]} for s in SOURCES},
        "badges": badges,
    }
    CATALOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CATALOG_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write("{\n")
        for key in ("generated", "note", "sources"):
            f.write(f"  {json.dumps(key)}: {json.dumps(catalog[key], ensure_ascii=False)},\n")
        f.write('  "badges": [\n')
        f.write(",\n".join("    " + json.dumps(b, ensure_ascii=False) for b in badges))
        f.write("\n  ]\n}\n")
    print(f"Wrote {CATALOG_PATH}: {counts['badges4']} Badges4 + {counts['ileriayo']} Ileriayo badges.")
    return 0


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)

    p_find = sub.add_parser("find", help="look up badges by technology name")
    p_find.add_argument("names", nargs="+")
    p_find.set_defaults(func=cmd_find)

    p_render = sub.add_parser("render", help="print the centered Tech Stack block")
    p_render.add_argument("--row", action="append", required=True, help="comma-separated technology names")
    p_render.set_defaults(func=cmd_render)

    p_update = sub.add_parser("update", help="rebuild references/badges.json from both repositories")
    p_update.add_argument("--badges4", help="local copy of the Badges4 README instead of downloading")
    p_update.add_argument("--ileriayo", help="local copy of the Ileriayo README instead of downloading")
    p_update.set_defaults(func=cmd_update)

    args = ap.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
