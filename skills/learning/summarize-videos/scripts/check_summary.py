"""Check a video summary against the video's metadata.

  python check_summary.py video-summary/<slug>/summary.md   # reads meta.json next to it; exit 1 on any FAIL line
"""
import json
import re
import sys
from pathlib import Path

from _common import fmt_time, parse_time, setup_stdio

REQUIRED = ["Overview", "Key concepts", "Lesson outline", "On screen", "Review questions"]
MAX_IMAGES = 6            # more screenshots than this turns the summary into a gallery
MIN_CONCEPTS = 4          # a lesson with fewer than four named concepts is not being summarized in enough detail
MIN_QUESTIONS = 3
TS_LINK = re.compile(r"\[(\d+:\d\d(?::\d\d)?)\]\(")


def word_band(minutes):
    """About 12-40 words per minute of video, never under 250 or over 1,500 words.

    The upper rate was 30 until the first eval runs: complete drafts of a 19-minute and a 60-minute
    lecture (concepts, outline, on-screen formulas, review questions) came out near 40 words a minute.
    """
    low = max(250, round(12 * minutes))
    high = min(1500, max(700, round(40 * minutes)))
    return low, high


def section(text, name):
    """Body of the '## name' section, up to the next '## ' heading."""
    m = re.search(rf"^##\s+{re.escape(name)}\s*$(.*?)(?=^##\s|\Z)", text, flags=re.M | re.S)
    return m.group(1) if m else ""


def main():
    setup_stdio()
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    path = Path(sys.argv[1])
    meta = json.loads((path.parent / "meta.json").read_text(encoding="utf-8"))
    text = path.read_text(encoding="utf-8")
    duration = float(meta["duration"])
    fails = []

    heads = re.findall(r"^##\s+(.*?)\s*$", text, flags=re.M)
    for need in REQUIRED:
        if need not in heads:
            fails.append(f"missing section '## {need}'")

    concepts = len(re.findall(r"^\s*[-*]\s+\*\*", section(text, "Key concepts"), flags=re.M))
    if concepts < MIN_CONCEPTS:
        fails.append(f"{concepts} entries in Key concepts, written like '- **Term** ([m:ss](link)): definition'; need at least {MIN_CONCEPTS}")
    questions = len(re.findall(r"^\s*\*\*Q\d*\.?\*\*", section(text, "Review questions"), flags=re.M))
    if questions < MIN_QUESTIONS:
        fails.append(f"{questions} questions in Review questions, written like '**Q1.** ...'; need at least {MIN_QUESTIONS}")

    # Formulas and code are copied from the screen, so they don't count toward the prose length.
    prose = re.sub(r"```.*?```|\$\$.*?\$\$", "", text, flags=re.S)
    words = len(re.findall(r"\b\w[\w'-]*\b", re.sub(r"!\[[^\]]*\]\([^)]*\)|\]\([^)]*\)", "", prose)))
    low, high = word_band(duration / 60)
    if not low <= words <= high:
        fails.append(f"{words} words; expected {low}-{high} for a {fmt_time(duration)} video")

    stamps = TS_LINK.findall(text)
    if len(stamps) < 5:
        fails.append(f"{len(stamps)} timestamp links; need at least 5, written like [12:30](https://youtu.be/{meta['id']}?t=750)")
    for s in stamps:
        if parse_time(s) > duration:
            fails.append(f"timestamp {s} is past the end of the video ({fmt_time(duration)})")
    for s, secs in re.findall(r"\[(\d+:\d\d(?::\d\d)?)\]\([^)]*[?&]t=(\d+)", text):
        if abs(parse_time(s) - int(secs)) > 1:
            fails.append(f"link text {s} does not match its t={secs} target")

    images = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", text)
    if len(images) > MAX_IMAGES:
        fails.append(f"{len(images)} embedded images; at most {MAX_IMAGES}")
    for img in images:
        if not (path.parent / img).exists():
            fails.append(f"embedded image not found: {img}")

    print(f"words: {words} (band {low}-{high}), timestamps: {len(stamps)}, images: {len(images)}")
    for f in fails:
        print(f"FAIL: {f}")
    if not fails:
        print("PASS")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
