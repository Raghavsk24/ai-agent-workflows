"""Word-count target for an executive summary, and a check of the draft against it.

  python count_words.py source.md                  # print source words and target summary words
  python count_words.py source.md --draft draft.md # check the draft; exit 1 on FAIL
"""
import argparse
import re
import sys

MIN, MAX = 150, 250   # hard bounds from the skill's spec
SHORT, LONG = 500, 5000  # source words at which the target reaches MIN and MAX
TOLERANCE = 15           # a draft may miss its target by this many words


def words(text):
    """Visible words: images, HTML tags, link targets, markup and list numbers don't count."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)|<[^>]+>", "", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"^\s*(\d+[.)]|[-*])\s+", "", text, flags=re.M)
    return len(re.sub(r"[*_`>#]", "", text).split())


def target(n):
    """Linear from MIN at SHORT words to MAX at LONG words, clamped."""
    t = MIN + (MAX - MIN) * (n - SHORT) / (LONG - SHORT)
    return round(max(MIN, min(MAX, t)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("--draft")
    a = ap.parse_args()
    try:
        n = words(open(a.source, encoding="utf-8").read())
    except OSError as e:
        sys.exit(f"FAIL cannot read source: {e}")
    t = target(n)
    print(f"source: {n} words; target summary: {t} words (limits {MIN}-{MAX})")
    if not a.draft:
        return
    try:
        d = words(open(a.draft, encoding="utf-8").read())
    except OSError as e:
        sys.exit(f"FAIL cannot read draft: {e}")
    lo, hi = max(MIN, t - TOLERANCE), min(MAX, t + TOLERANCE)
    if lo <= d <= hi:
        print(f"ok   draft is {d} words (allowed {lo}-{hi})")
    else:
        print(f"FAIL draft is {d} words; allowed {lo}-{hi}. "
              f"{'Add' if d < lo else 'Cut'} about {abs(d - (lo if d < lo else hi))} words.")
        sys.exit(1)


if __name__ == "__main__":
    main()
