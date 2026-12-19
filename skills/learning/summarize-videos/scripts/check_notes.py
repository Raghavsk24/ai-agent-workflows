"""Plan and check study notes for a video.

  python check_notes.py video-summary/<slug> --budget     # word range and per-section budget, before writing
  python check_notes.py video-summary/<slug>/notes.md     # check the notes; exit 1 on any FAIL line

Reads meta.json and transcript.txt from the video folder.
"""
import json
import math
import re
import sys
from pathlib import Path

from _common import fmt_time, parse_time, setup_stdio

LOW, HIGH = 1 / 4, 1 / 3     # notes length relative to the transcript, per the skill's spec
AIM = 0.29                   # where to land inside the band
FALLBACK = (250, 600)        # for videos with almost no speech, where a ratio of the transcript means nothing
MIN_SPEECH = 800             # transcript words below which the fallback applies
MIN_QUESTIONS = 3
MAX_SECTIONS = 15            # only for videos without chapters; chaptered videos get one section per chapter

WORD = re.compile(r"\b\w[\w'-]*\b")
STAMP = r"\d+:\d\d(?::\d\d)?"
SECTION = re.compile(rf"^##\s+(.+?)\s+·\s+\[({STAMP})\]\((https?://[^)\s]+)\)\s*$", re.M)
TS_LINK = re.compile(rf"\[({STAMP})\]\([^)]*[?&]t=(\d+)")
UNICODE_SUPER = re.compile("[\u00b2\u00b3\u00b9\u2070\u2074-\u2079\u207a-\u207e\u2080-\u2089]")
ASCII_MATH = [
    (re.compile(r"\b\d+(?:\.\d+)?[eE][+-]?\d+\b"), "scientific notation written as {m}; write it as $a\\times10^{n}$"),
    (re.compile(r"\w\^[\w({]"), "caret exponent '{m}' outside math; typeset it in $...$"),
    (re.compile(r"\bsqrt\s*\("), "'sqrt(' outside math; use $\\sqrt{x}$"),
    (re.compile(r"[<>]=|!="), "comparison '{m}' outside math; use $\\leq$, $\\geq$ or $\\neq$"),
]


def words(text):
    return len(WORD.findall(text))


def strip_for_count(text):
    """Everything counts toward length except images: img tags, markdown images and link targets."""
    text = re.sub(r"<img\b[^>]*>", " ", text)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\]\([^)]*\)", "]", text)
    text = re.sub(r"https?://\S+", " ", text)
    return re.sub(r"<[^>]+>", " ", text)


def read_transcript(folder):
    """[(start_seconds, word_count)] per transcript block, without the [m:ss] markers."""
    path = folder / "transcript.txt"
    if not path.exists():
        return []
    blocks = []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(rf"\[({STAMP})\]\s*(.*)", line)
        if m:
            blocks.append((parse_time(m[1]), words(m[2])))
    return blocks


def band(transcript_words):
    if transcript_words < MIN_SPEECH:
        return FALLBACK
    return math.ceil(LOW * transcript_words), math.floor(HIGH * transcript_words)


def image_cap(minutes):
    """One screenshot per ~4 minutes, at least 3 and at most 12."""
    return min(12, max(3, math.ceil(minutes / 4)))


def min_sections(minutes):
    return min(4, max(2, round(minutes / 3)))


def budget(folder, meta, blocks):
    total = sum(w for _, w in blocks)
    low, high = band(total)
    print(f"transcript: {total:,} words" if blocks else "transcript: none")
    print(f"notes must be {low:,}-{high:,} words, headings and titles included, images excluded"
          + (f"; aim for about {round(AIM * total):,}" if total >= MIN_SPEECH else " (little speech, fixed range)"))
    chapters = meta.get("chapters") or []
    if chapters and total >= MIN_SPEECH:
        starts = [c["start"] for c in chapters] + [float("inf")]
        print("per section (transcript words -> notes words):")
        for c, end in zip(chapters, starts[1:]):
            w = sum(n for t, n in blocks if c["start"] <= t < end)
            print(f"  [{fmt_time(c['start'])}] {c['title']}: {w:,} -> about {round(AIM * w):,}")
    elif not chapters:
        print("no chapters: split the notes at topic shifts, one section per few minutes, "
              f"at least {min_sections(meta['duration'] / 60)} and at most {MAX_SECTIONS}")
    print(f"screenshots: at most {image_cap(meta['duration'] / 60)}, at most one per section")


def check(path):
    folder = path.parent
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    text = path.read_text(encoding="utf-8")
    duration = float(meta["duration"])
    fails = []

    heads = re.findall(r"^##\s+(.*?)\s*$", text, flags=re.M)
    for need in ("Overview", "Review questions", "Answers"):
        if need not in heads:
            fails.append(f"missing section '## {need}'")

    # sections: one per chapter, in order, headed '## Title · [m:ss](link)'
    sections = SECTION.findall(text)
    stamps = [parse_time(s[1]) for s in sections]
    chapters = [c["start"] for c in meta.get("chapters") or []]
    if chapters:
        missing = [fmt_time(c) for c in chapters if not any(abs(c - s) <= 1 for s in stamps)]
        if missing:
            fails.append(f"no section for the chapters starting at {', '.join(missing)}; one '## Title · [m:ss](link)' per chapter")
        elif len(sections) != len(chapters):
            fails.append(f"{len(sections)} sections for {len(chapters)} chapters; keep one section per chapter, no extras")
    else:
        lo, hi = min_sections(duration / 60), MAX_SECTIONS
        if not lo <= len(sections) <= hi:
            fails.append(f"{len(sections)} timestamped sections; this video has no chapters, so write {lo}-{hi} at topic shifts, each '## Title · [m:ss](link)'")
    if stamps != sorted(stamps):
        fails.append("sections are out of order")
    for s, secs in TS_LINK.findall(text):
        if parse_time(s) > duration:
            fails.append(f"timestamp {s} is past the end of the video ({fmt_time(duration)})")
        if abs(parse_time(s) - int(secs)) > 1:
            fails.append(f"link text {s} does not match its t={secs} target")

    # length
    transcript_words = sum(w for _, w in read_transcript(folder))
    low, high = band(transcript_words)
    count = words(strip_for_count(text))
    if not low <= count <= high:
        fails.append(f"{count:,} words; expected {low:,}-{high:,} (a quarter to a third of the {transcript_words:,}-word transcript)"
                     if transcript_words >= MIN_SPEECH else f"{count:,} words; expected {low}-{high} for a video with little speech")

    # images: few, in centered figure blocks, at most one per section
    imgs = re.findall(r"<img\b[^>]*>", text)
    bare = re.findall(r"!\[[^\]]*\]\([^)]*\)", text)
    cap = image_cap(duration / 60)
    if bare:
        fails.append("markdown images found; use the centered <p align=\"center\"><img ...><br><em>caption</em></p> block")
    if len(imgs) > cap:
        fails.append(f"{len(imgs)} screenshots; at most {cap} for a {fmt_time(duration)} video, only the ones that carry information")
    for tag in imgs:
        m = re.search(r'src="([^"]+)"', tag)
        if not m or not (folder / m[1]).exists():
            fails.append(f"screenshot file not found: {m[1] if m else tag[:40]}")
    for part in re.split(r"^##\s", text, flags=re.M)[1:]:
        if part.count("<img") > 1:
            fails.append(f"more than one screenshot under '## {part.splitlines()[0][:50]}'")
    for fig in re.findall(r"<p\b[^>]*>(?:(?!</p>).)*<img\b(?:(?!</p>).)*</p>", text, flags=re.S):
        if 'align="center"' not in fig:
            fails.append("a screenshot is not in a centered <p align=\"center\"> block")

    # math: typeset, with balanced delimiters
    prose = re.sub(r"```.*?```", " ", text, flags=re.S)
    prose = re.sub(r"`[^`\n]*`", " ", prose)
    prose = re.sub(r"<[^>]+>|https?://\S+|\]\([^)]*\)", " ", prose)
    prose = prose.replace("\\$", " ")
    if len(re.findall(r"\$\$", prose)) % 2:
        fails.append("unbalanced $$ display-math delimiters")
    prose = re.sub(r"\$\$.*?\$\$", " ", prose, flags=re.S)
    if prose.count("$") % 2:
        fails.append("unbalanced $ in the notes; escape currency as \\$ (for example \\$2M)")
    prose = re.sub(r"\$[^$\n]*\$", " ", prose)
    for pat, msg in ASCII_MATH:
        for m in pat.finditer(prose):
            fails.append(msg.replace("{m}", m[0]))
            break
    if UNICODE_SUPER.search(prose):
        fails.append("Unicode superscripts or subscripts outside math; typeset them in $...$")

    parts = {s.splitlines()[0].strip(): s for s in re.split(r"^##\s", text, flags=re.M)[1:]}
    qs = len(re.findall(r"^\s*\*\*Q\d*\.?\*\*", parts.get("Review questions", ""), flags=re.M))
    ans = len(re.findall(r"^\s*\*\*A\d*\.?\*\*", parts.get("Answers", ""), flags=re.M))
    if qs < MIN_QUESTIONS:
        fails.append(f"{qs} questions under '## Review questions'; write at least {MIN_QUESTIONS} as '**Q1.** ...'")
    if ans != qs:
        fails.append(f"{qs} questions but {ans} answers under '## Answers'; give each '**A1.** ...' in the separate Answers section")

    print(f"words: {count:,} (band {low:,}-{high:,}), sections: {len(sections)}, screenshots: {len(imgs)}/{cap}")
    for f in dict.fromkeys(fails):
        print(f"FAIL: {f}")
    if not fails:
        print("PASS")
    sys.exit(1 if fails else 0)


def main():
    setup_stdio()
    args = [a for a in sys.argv[1:] if a != "--budget"]
    if len(args) != 1:
        sys.exit(__doc__)
    target = Path(args[0])
    if "--budget" in sys.argv:
        meta = json.loads((target / "meta.json").read_text(encoding="utf-8"))
        budget(target, meta, read_transcript(target))
    else:
        check(target)


if __name__ == "__main__":
    main()
