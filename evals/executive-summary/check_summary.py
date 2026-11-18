"""Structural check of an executive summary against its source fixture.

  python check_summary.py fixtures/<id>/source.md results/<id>/summary.md

Prints one PASS/FAIL/WARN line per rule and exits 1 on any FAIL. It checks form only
(format, length, images); whether the content is right is judged by reading.
"""
import html
import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "count_words", ROOT / "skills/general/executive-summary/scripts/count_words.py")
cw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cw)

ABBREV = r"\b(e\.g|i\.e|vs|etc|Dr|Mr|Mrs|Ms|St|U\.S|No|Fig|al|approx)\."
TAKEAWAY = re.compile(r"^(\d+)\. \*\*([^*]+)\*\*: (\S.*)$")
IMG = re.compile(r'^ {3}<p align="center"><img src="([^"]+)" alt="([^"]+)"[^>]*></p>$')
EVIDENCE = re.compile(r'\d|["“”]')  # a number or a quote; qualitative evidence is left to the judge
PREAMBLE = re.compile(r"^(here('s| is)|sure|certainly|of course|executive summary|summary:)", re.I)


def sentences(text):
    text = re.sub(ABBREV, lambda m: m.group(0).replace(".", "\0"), text)
    parts = re.split(r"(?<=[.!?])[\"')\]]*\s+(?=[A-Z0-9\"(])", text.strip())
    return [p for p in parts if p.strip()]


def source_images(src):
    return set(re.findall(r"!\[[^\]]*\]\(([^)\s]+)", src)) | set(re.findall(r'<img[^>]+src="([^"]+)"', src))


def main(src_path, sum_path):
    src = Path(src_path).read_text(encoding="utf-8")
    text = Path(sum_path).read_text(encoding="utf-8").strip()
    out = []

    def rule(ok, msg, level="FAIL"):
        out.append(f"{'PASS' if ok else level} {msg}")

    lines = text.splitlines()
    marks = [i for i, l in enumerate(lines) if l.strip() == "**Key takeaways**"]
    rule(len(marks) == 1, "exactly one '**Key takeaways**' label")
    rule(not any(l.startswith("#") or l.strip() == "---" for l in lines), "no headings or rules")
    if len(marks) != 1:
        return out
    overview = "\n".join(lines[:marks[0]]).strip()
    rule(bool(overview) and "\n\n" not in overview, "overview is one non-empty paragraph")
    rule(not PREAMBLE.match(overview), "no preamble before the overview")
    n = len(sentences(overview))
    rule(3 <= n <= 5, f"overview has {n} sentence(s) (want 3-5)")

    items, imgs, expect = [], [], None
    body = lines[marks[0] + 1:]
    for k, l in enumerate(body):
        if not l.strip():
            continue
        m, im = TAKEAWAY.match(l), IMG.match(l)
        if m:
            items.append(m)
            expect = len(items)
            has_img = False
        elif im and expect and not has_img:
            imgs.append(html.unescape(im.group(1)))  # &amp; in an attribute is the same URL
            has_img = True
            before = body[k - 1].strip() == "" if k else False
            after = k + 1 >= len(body) or body[k + 1].strip() == ""
            rule(before and after, f"image {len(imgs)} has a blank line before and after")
        else:
            rule(False, f"extra text after label: {l[:70]!r}")
    rule(len(items) >= 2, f"{len(items)} takeaways (want 2+)")
    rule([int(m.group(1)) for m in items] == list(range(1, len(items) + 1)), "takeaways numbered 1..n")
    for m in items:
        k, idea = len(sentences(m.group(3))), len(m.group(2).split())
        rule(k <= 3 and idea <= 6, f"takeaway {m.group(1)}: {k} sentence(s), big idea {idea} word(s)")
        if not EVIDENCE.search(m.group(3)):
            rule(False, f"takeaway {m.group(1)} has no number or quote (judge: qualitative evidence?)", "WARN")

    n_src, n_sum = cw.words(src), cw.words(text)
    t = cw.target(n_src)
    lo, hi = max(cw.MIN, t - cw.TOLERANCE), min(cw.MAX, t + cw.TOLERANCE)
    rule(lo <= n_sum <= hi, f"{n_sum} words; source {n_src}, target {t}, allowed {lo}-{hi}")

    have = source_images(src)
    rule("![" not in text, "no markdown image syntax")
    rule(len(imgs) <= 2, f"{len(imgs)} image(s) (max 2)")
    bad = [u for u in imgs if u not in have]
    rule(not bad, f"every image URL appears in the source ({bad[:1] or 'ok'})")
    if have and not imgs:
        rule(False, f"source has {len(have)} image(s) but summary embeds none (judge if intended)", "WARN")
    return out


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    res = main(*sys.argv[1:])
    print("\n".join(res))
    sys.exit(1 if any(r.startswith("FAIL") for r in res) else 0)
