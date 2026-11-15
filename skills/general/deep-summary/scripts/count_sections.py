"""Count characters per Markdown section and check a deep summary against its source.

  python count_sections.py source.md                  # print each section's length and its summary budget
  python count_sections.py source.md --draft draft.md # check the draft; exit 1 on any FAIL line
"""
import argparse
import re
import sys

RATIO = 1 / 3      # summary length relative to the source, per the skill's spec
SHORT = 5000      # below this the document is not the skill's target; summarize anyway with a notice
MAX = 0.53         # cap: one third plus 20 points of the source, room to explain jargon; never under one third
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")


def chars(text):
    """Visible prose characters: link targets, images, markup and repeated whitespace don't count."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[*_`>|]", "", text)
    return len(re.sub(r"\s+", " ", text).strip())


def sections(path):
    """[(heading, chars)] in document order; text before the first heading is '(intro)'."""
    out, name, body = [], "(intro)", []
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = HEADING.match(line)
            if m:
                out.append((name, chars("".join(body))))
                name, body = m.group(2), []
            else:
                body.append(line)
    out.append((name, chars("".join(body))))
    return [s for s in out if not (s[0] == "(intro)" and s[1] == 0)]


def norm(h):
    h = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", h)
    return re.sub(r"\s+", " ", re.sub(r"[*_`]", "", h)).strip().lower()


def check(src, draft):
    """Return report lines; any line starting with FAIL means the draft must be fixed."""
    lines = []
    if [norm(h) for h, _ in src] != [norm(h) for h, _ in draft]:
        lines.append("FAIL headings differ from the source. Source order:")
        lines += [f"  - {h}" for h, _ in src]
        lines.append("Draft order:")
        lines += [f"  - {h}" for h, _ in draft]
        return lines
    total_s = sum(c for _, c in src)
    total_d = sum(c for _, c in draft)
    for (h, s), (_, d) in zip(src, draft):
        lo = round(s * RATIO)
        if lo == 0:
            continue
        hi = round(s * MAX)
        tag = "ok  " if lo <= d <= hi else "FAIL"
        lines.append(f"{tag} {h}: {d} chars, budget {lo}-{hi} ({d / lo:.0%})")
    lo = round(total_s * RATIO)
    hi = round(total_s * MAX)
    tag = "ok  " if lo <= total_d <= hi else "FAIL"
    lines.append(f"{tag} TOTAL: {total_d} chars, budget {lo}-{hi} ({total_d / lo:.0%})")
    return lines


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("source")
    p.add_argument("--draft")
    a = p.parse_args()
    src = sections(a.source)
    if not a.draft:
        total = sum(c for _, c in src)
        for h, c in src:
            print(f"{h}: {c} chars -> budget {round(c * RATIO)}-{round(c * MAX)}")
        print(f"TOTAL: {total} chars -> budget {round(total * RATIO)}-{round(total * MAX)}"
              f" (about {total // 1250} min to read)")  # ~250 words/min at ~5 chars/word
        if total < SHORT:
            print(f"SHORT: under {SHORT:,} characters; write the summary and open the reply with the short-document notice")
        return
    report = check(src, sections(a.draft))
    print("\n".join(report))
    sys.exit(1 if any(l.startswith("FAIL") for l in report) else 0)


if __name__ == "__main__":
    main()
